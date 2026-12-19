import {chromium,expect} from '@playwright/test'
import {randomBytes} from 'node:crypto'
import {createInterface} from 'node:readline'

const origin=process.argv[2]
if(!/^https:\/\/127\.0\.0\.1:\d+$/.test(origin))throw Error('Loopback required')
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]()
const browser=await chromium.launch({channel:'chrome',args:['--disable-background-networking']})
let step='open'
try {
  const key=(await input.next()).value
  async function open(){
    const c=await browser.newContext({ignoreHTTPSErrors:true,serviceWorkers:'block',
      extraHTTPHeaders:{'X-Stage-Key':key,'X-Stage-Client':'127.0.0.2'}})
    await c.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort())
    const p=await c.newPage()
    p.setDefaultTimeout(6000)
    await p.goto(origin)
    return p
  }
  const click=(p,name)=>p.getByRole('button',{name,exact:true}).click()
  async function confirm(p,id,password,purpose){
    step=purpose+id
    await click(p,purpose==='verify'?'Create a new account':'Forgot password?')
    await p.getByLabel('Test email').fill('tester-'+id+'@example.test')
    await click(p,'Request test code')
    const field=p.getByLabel('Verification code')
    await field.waitFor()
    console.log('mail',id,purpose)
    await field.fill((await input.next()).value)
    await p.getByLabel('Password',{exact:true}).fill(password)
    await click(p,'Confirm code')
    await p.getByText('Confirmed.',{exact:false}).waitFor()
  }
  async function login(p,id,password){
    step='login'+id
    await p.getByLabel('Test email').fill('tester-'+id+'@example.test')
    await p.getByLabel('Password',{exact:true}).fill(password)
    await click(p,'Sign in')
    await expect(p.locator('h1')).toContainText('Tester '+id)
  }
  const a=await open(),b=await open()
  const password=()=>randomBytes(20).toString('hex')
  const first=password(),second=password(),next=password()
  await confirm(a,'11',first,'verify')
  await login(a,'11',first)
  step='create'
  await click(a,'Migraine diary')
  await click(a,'Add preset A')
  await a.locator('h3').filter({hasText:'episode · A'}).waitFor()
  await a.reload()
  step='update'
  await click(a,'Switch preset')
  await a.locator('h3').filter({hasText:'episode · B'}).waitFor()
  await confirm(b,'12',second,'verify')
  await login(b,'12',second)
  await b.getByText('No entries here yet.').waitFor()
  await click(b,'Sign out')
  await confirm(b,'11',next,'reset')
  step='revocation'
  await a.reload()
  await a.getByLabel('Test email').waitFor()
  await login(b,'11',next)
  step='delete'
  await click(b,'Delete entry')
  await b.getByText('No entries here yet.').waitFor()
  await click(b,'Account')
  await b.getByLabel('Current password').fill(next)
  await b.getByLabel('Type DELETE to confirm').fill('DELETE')
  await click(b,'Delete test account')
  await b.getByLabel('Test email').waitFor()
} catch {
  console.log('Failed at',step)
  process.exitCode=1
} finally {
  await browser.close()
  process.stdin.destroy()
}
