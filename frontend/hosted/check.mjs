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
  const button = (page,name) => page.getByRole('button',{name,exact:true})
  async function navigate(page,name) {
    if (await button(page,'Menu').isVisible()) await button(page,'Menu').click()
    await page.getByRole('navigation').getByRole('button',{name,exact:true}).click()
    await expect(page.locator('h1')).toHaveText(name==='Overview'?'A gentler day, Alex.':name)
    await checkLayout(page)
  }
  async function checkLayout(page) {
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth), 'Horizontal overflow')
    await expect(page.locator('textarea, input, a[href^="tel:"], a[href^="sms:"]')).toHaveCount(0)
  }
  async function compare(page,width) {
    if (!process.env.PORTFOLIO_DIST) return
    const original = await browser.newPage({viewport:{width,height:850}})
    await original.route('**/*', async route=>{
      const url = new URL(route.request().url())
      if (url.origin !== origin || (url.pathname!=='/' && !/^\/assets\/[\w-]+\.(css|js)$/.test(url.pathname))) return route.abort()
      await route.fulfill({path:process.env.PORTFOLIO_DIST+(url.pathname==='/'?'/index.html':url.pathname)})
    })
    await original.goto(origin)
    await button(original,'Explore Demo').click()
    await expect(original.locator('.hero')).toBeVisible()
    const styles = p=>p.evaluate(()=>['aside','.brand','.main-navigation','.hero','h1','.mode-button','.calendar'].map(sel=>{
      const style = getComputedStyle(document.querySelector(sel))
      return [sel,style.display,style.fontFamily,style.fontSize,style.color,style.backgroundColor,style.borderRadius]
    }))
    assert.deepEqual(await styles(page),await styles(original))
    assert.deepEqual(await page.locator('nav button').allTextContents(),await original.locator('nav button').allTextContents())
    for (const sel of ['aside','.hero','.main-shell']) {
      assert.equal((await page.locator(sel).boundingBox()).width,(await original.locator(sel).boundingBox()).width)
    }
    if (process.env.CAPTURE_DIR) {
      for (const [label,view] of [['original',original],['hosted',page]]) {
        await view.evaluate(()=>scrollTo(0,0))
        await view.screenshot({path:process.env.CAPTURE_DIR+'/'+label+width+'.png'})
      }
    }
    await original.close()
    console.log('Matched original portfolio styles, widths and navigation at',width)
  }
  const failures = []
  async function visitor(width) {
    const page = await browser.newPage({viewport:{width,height:850}, serviceWorkers:'block'})
    page.setDefaultTimeout(10000)
    page.on('pageerror',e=>failures.push(e.name))
    page.on('request',r=>{
      const url=new URL(r.url())
      if (url.origin!==origin || (url.pathname.startsWith('/api/') && url.pathname!=='/api/sandbox')) failures.push(url.pathname)
    })
    await page.goto(origin)
    await button(page,'Explore Demo').click()
    await expect(page.getByText('Live diary · 0 of 6')).toBeVisible()
    const cookies = await page.context().cookies()
    assert.equal(cookies.length,2)
    assert(cookies.every(c => c.secure && c.httpOnly && c.sameSite==='Strict'))
    await checkLayout(page)
    await compare(page,width)
    return page
  }
  const a = await visitor(1280)
  await button(a,'Add episode example').click()
  await expect(a.getByText('Fictional episode example')).toBeVisible()
  await a.reload()
  await expect(a.getByText('Fictional episode example')).toBeVisible()
  const b = await visitor(375)
  await navigate(a,'Calendar')
  await expect(a.locator('.calendar-marker')).toHaveText('1')
  await expect(a.getByText('Fictional episode example')).toBeVisible()
  await navigate(a,'Migraine diary')
  await a.getByLabel('Change entry 1').selectOption('wellness_example')
  await expect(a.getByText('Fictional wellness example')).toBeVisible()
  await navigate(a,'Wellness')
  await expect(a.getByText('Fictional wellness example')).toBeVisible()
  await a.getByLabel('Delete entry 1').click()
  await expect(a.getByText('Live diary · 0 of 6')).toBeVisible()
  await navigate(b,'Daily status')
  await button(b,'Add check-in example').click()
  await expect(b.getByText('Fictional check-in example')).toBeVisible()
  await navigate(b,'Wellness')
  await button(b,'Add wellness example').click()
  await expect(b.getByText('Live diary · 2 of 6')).toBeVisible()
  await checkLayout(b)
  await navigate(b,'Insights')
  const liveCounts = b.getByLabel('Live session statistics').locator('.stats b')
  await expect(liveCounts).toHaveText(['0','1','1'])
  await b.getByText('Explore illustrative charts and pattern insights').click()
  await b.getByLabel('Example window').selectOption('7')
  await expect(b.locator('.pattern-chart > div')).toHaveCount(7)
  await expect(liveCounts).toHaveText(['0','1','1'])
  await checkLayout(b)
  await b.getByLabel('Color theme').selectOption('dark')
  await button(b,'Enter Attack Mode').click()
  await expect(b.locator('html')).toHaveAttribute('data-theme','attack')
  await button(b,'Show support card').click()
  await expect(b.getByText('Quiet company')).toBeVisible()
  await checkLayout(b)
  await button(b,'Exit Attack Mode').click()
  await expect(b.locator('html')).toHaveAttribute('data-theme','dark')
  for (const name of ['Early symptoms','Caregiver profile','Trusted contacts','Support feedback','Settings','Account','Calendar','Migraine diary']) await navigate(b,name)
  for (let i=3;i<=6;i++) {
    await button(b,'Add episode example').click()
    await expect(b.getByText('Live diary · '+i+' of 6')).toBeVisible()
  }
  await expect(button(b,'Add episode example')).toBeDisabled()
  await button(b,'Clear diary').click()
  await expect(b.getByText('17 actions left')).toBeVisible()
  await expect(b.getByText('Live diary · 0 of 6')).toBeVisible()
  for (const page of [a,b]) {
    await button(page,'End session').click()
    await expect(button(page,'Explore Demo')).toBeVisible()
    assert.equal((await page.context().cookies()).length,0)
  }
  assert.deepEqual(failures,[])
  console.log('Passed relay guards, cookie flags, isolation, CRUD, recovery, calendar, analytics, safe Attack Mode, capacity, reset and revocation')
} finally {
  await browser?.close()
  site?.close()
  server.kill()
}
