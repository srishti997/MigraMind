// Offline browser integration. Intercept both fictional HTTPS hosts. Only loopback reaches a socket.
import assert from 'node:assert/strict'
import {spawn, execFileSync} from 'node:child_process'
import {createHash, createPublicKey} from 'node:crypto'
import https from 'node:https'
import {once} from 'node:events'
import {readFile} from 'node:fs/promises'
import http from 'node:http'
import {chromium, expect} from '@playwright/test'
import relay from '../api/sandbox.mjs'

const origin = 'https://fiction.vercel.app'
const target = 'https://fiction.onrender.com'
Object.assign(process.env, {DEMO_ORIGIN: origin, DEMO_PROXY_KEY: '1'.repeat(64), DEMO_RENDER_ORIGIN: target})
const server = spawn(process.env.PYTHON || 'python', ['-m','uvicorn','app.render_sqlite:create_app',
  '--factory','--host','127.0.0.1','--port','0','--no-proxy-headers','--no-access-log'], {
  cwd: new URL('../../backend/', import.meta.url),
  env: {...process.env, RENDER_EXTERNAL_HOSTNAME: new URL(target).host,
    DEMO_SQLITE_ENABLED: 'fictional-only', DATABASE_URL: ''},
})
let browser, site
try {
  const port = await new Promise((resolve,reject) => {
    const timer = setTimeout(() => reject(Error('Startup timeout')), 30000)
    server.once('exit', () => {clearTimeout(timer); reject(Error('Local server exited'))})
    server.stderr.on('data', chunk => {
      const match = chunk.toString().match(/127\.0\.0\.1:(\d+)/)
      if (match) {clearTimeout(timer); resolve(Number(match[1]))}
    })
  })
  globalThis.fetch = async (url, options) => {
    assert.equal(new URL(url).origin, target)
    assert.equal(options.redirect, 'error')
    const req = http.request({hostname:'127.0.0.1', port, path:new URL(url).pathname,
      method:options.method, headers:{...options.headers, Host:new URL(target).host}})
    if (options.body) req.setHeader('Content-Length', options.body.length)
    req.end(options.body)
    const [res] = await once(req, 'response')
    const headers = new Headers()
    for (let i=0; i<res.rawHeaders.length; i+=2) headers.append(res.rawHeaders[i],res.rawHeaders[i+1])
    const chunks = []
    for await (const chunk of res) chunks.push(chunk)
    return new Response(Buffer.concat(chunks), {status:res.statusCode, headers})
  }
  const headers = {origin, host:new URL(origin).host, 'sec-fetch-site':'same-origin',
    'x-demo-request':'1', 'content-type':'application/json'}
  const probe = (extra, body='{}', op='session') => relay.fetch(new Request(origin+'/api/sandbox?op='+op,
    {method:'POST', headers:{...headers,...extra}, body}))
  for (const extra of [{origin:'https://other.invalid'}, {host:'other.invalid'},
    {'sec-fetch-site':'cross-site'}, {'x-demo-request':''}]) assert.equal((await probe(extra)).status,403)
  assert.equal((await probe({},'x'.repeat(257))).status,413)
  assert.equal((await probe({},'{}','profile')).status,400)
  assert.equal((await probe({},'{}','read')).status,401)
  const config = JSON.parse(await readFile(new URL('../vercel.json',import.meta.url)))
  const policy = Object.fromEntries(config.headers[0].headers.map(({key,value})=>[key,value]))
  const pem = execFileSync('openssl', ['req','-x509','-newkey','rsa:2048','-nodes',
    '-config','-', '-subj','/CN=fiction.vercel.app','-days','1','-keyout','-','-out','-'],
    {input:'[req]\ndistinguished_name=dn\n[dn]\n', stdio:['pipe','pipe','pipe']})
  const pin = createHash('sha256').update(createPublicKey(pem).export({type:'spki',format:'der'})).digest('base64')
  site = https.createServer({key:pem,cert:pem}, async (req,res) => {
    const url = new URL(req.url, origin)
    if (url.pathname === '/api/sandbox') {
      const chunks = []
      for await (const chunk of req) chunks.push(chunk)
      const result = await relay.fetch(new Request(url, {
        method:req.method, headers:req.headers, body:Buffer.concat(chunks)}))
      assert.equal(result.headers.get('cache-control'),'private, no-store')
      assert(!result.headers.has('access-control-allow-origin'))
      const outgoing = Object.fromEntries(result.headers)
      const cookies = result.headers.getSetCookie()
      if (cookies.length) outgoing['set-cookie'] = cookies
      res.writeHead(result.status,outgoing)
      return res.end(await result.text())
    }
    if (url.pathname !== '/' && !/^\/assets\/[\w-]+\.(css|js)$/.test(url.pathname)) {
      res.writeHead(404)
      return res.end()
    }
    const file = new URL('./dist'+(url.pathname==='/'?'/index.html':url.pathname),import.meta.url)
    const mime = file.pathname.endsWith('.js')?'text/javascript':file.pathname.endsWith('.css')?'text/css':'text/html'
    res.writeHead(200,{...policy,'Content-Type':mime})
    res.end(await readFile(file))
  })
  site.listen(0,'127.0.0.1')
  await once(site,'listening')
  browser = await chromium.launch({channel:process.env.CHROME_CHANNEL || 'chrome',headless:true,
    args:['--no-proxy-server','--ignore-certificate-errors-spki-list='+pin,
      '--host-resolver-rules=MAP fiction.vercel.app 127.0.0.1:'+site.address().port+', MAP * ~NOTFOUND']})
  async function visitor(width) {
    const page = await browser.newPage({viewport:{width,height:850}, serviceWorkers:'block'})
    page.setDefaultTimeout(8000)
    page.on('response', res => {if (res.status() >= 403) console.log(res.url(),res.status())})
    await page.goto(origin)
    await page.getByText('Start a fictional diary').click()
    await expect(page.getByText('Diary · 0 of 6')).toBeVisible()
    const cookies = await page.context().cookies()
    assert.equal(cookies.length,2)
    assert(cookies.every(c => c.secure && c.httpOnly && c.sameSite==='Strict'))
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth))
    return page
  }
  const a = await visitor(1100)
  await a.getByRole('button',{name:/Episode/}).click()
  await expect(a.getByText('1. Fictional episode example')).toBeVisible()
  await a.reload()
  await expect(a.getByText('1. Fictional episode example')).toBeVisible()
  const b = await visitor(375)
  await a.getByLabel('Change entry 1').selectOption('wellness_example')
  await expect(a.getByText('1. Fictional wellness example')).toBeVisible()
  await a.getByLabel('Delete entry 1').click()
  await expect(a.getByText('Diary · 0 of 6')).toBeVisible()
  await b.getByRole('button',{name:/Check-in/}).click()
  await b.getByText('Clear diary').click()
  await expect(b.getByText('22 actions left')).toBeVisible()
  await a.getByText('End session').click()
  await expect(a.getByText('Start a fictional diary')).toBeVisible()
  assert.equal((await a.context().cookies()).length,0)
  console.log('Passed relay guards, cookie flags, isolation, CRUD, reload, reset, mobile width and revocation')
} finally {
  await browser?.close()
  site?.close()
  server.kill()
}
