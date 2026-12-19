import {openPrivate} from './private-chrome.mjs'
import {expect} from '@playwright/test'
import {randomBytes} from 'node:crypto'
import {createInterface} from 'node:readline'
const ids=process.argv.slice(2)
if(ids.length!==2 || ids[0]===ids[1] || !ids.every(id=>/^[2-9][0-9]$/.test(id))) throw Error('Invalid test IDs')
const origin='https://stage.localhost'
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]()
const created=new Map()
let browser,p,step='private-browser'
const button=name=>p.getByRole('button',{name,exact:true})
const click=name=>button(name).click()
const email=id=>'tester-'+id+'@example.test'
const random=()=>randomBytes(24).toString('hex')
async function change(name,path,method='POST'){
  const [r]=await Promise.all([p.waitForResponse(r=>r.url()===origin+'/api/'+path && r.request().method()===method),click(name)])
  if(!r.ok()){console.log('INFO',path,r.status());throw Error('request rejected')}
}
async function session(){
  return p.evaluate(async()=>{const r=await fetch('/api/auth/session');if(!r.ok)throw Error();return r.json()})
}
async function records(token){
  return p.evaluate(async csrf=>{
    const r=await fetch('/api/records',{headers:{'X-CSRF-Token':csrf},cache:'no-store'})
    return r.ok?(await r.json()).length:-r.status
  },token)
}
async function stats(values){
  await expect(p.locator('.stats article b')).toHaveText(values,{timeout:20000})
}
async function identity(){
  return p.evaluate(async()=>{const r=await fetch('/api/auth/session');if(!r.ok)throw Error();return (await r.json()).user?.display_name??null})
}
async function confirm(id,purpose){
  step=purpose+'-'+id
  if(purpose==='reset'&&!created.has(id))throw Error()
  await click(purpose==='verify'?'Create a new account':'Forgot password?')
  await p.getByLabel('Test email').fill(email(id))
  await change('Request test code','auth/request')
  await p.getByLabel('Verification code').waitFor()
  console.log('MAIL',id,purpose)
  const code=(await input.next()).value
  if(!/^[\w-]{43}$/.test(code))throw Error()
  const password=random()
  await p.getByLabel('Verification code').fill(code)
  await p.getByLabel('Password',{exact:true}).fill(password)
  await change('Confirm code','auth/confirm')
  created.set(id,password)
  await p.getByText('Confirmed.',{exact:false}).waitFor()
  console.log('PASS',step)
}
async function login(id){
  step='login-'+id
  await p.getByLabel('Test email').fill(email(id))
  await p.getByLabel('Password',{exact:true}).fill(created.get(id))
  const loaded=p.waitForResponse(r=>r.url()===origin+'/api/records' && r.request().method()==='GET').catch(()=>null)
  await change('Sign in','auth/login')
  if(!(await loaded)?.ok())throw Error()
  const auth=await session()
  if(auth.user.display_name!=='Tester '+id || !Number.isSafeInteger(auth.user.id))throw Error()
  console.log('OWNED',id,auth.user.id)
  await expect(p.locator('h1')).toContainText('Tester '+id)
  console.log('PASS',step)
}
async function logout(){
  step='logout'
  const {csrf_token}=await session()
  const old=await p.context().cookies(origin)
  await change('Sign out','auth/logout')
  await p.getByLabel('Test email').waitFor()
  await expect(button('Sign in')).toBeEnabled({timeout:20000})
  if(await identity()!==null)throw Error()
  const guest=await p.context().cookies(origin)
  await p.context().clearCookies()
  await p.context().addCookies(old)
  if(await records(csrf_token)!==-401)throw Error()
  await p.context().clearCookies()
  await p.context().addCookies(guest)
  await p.reload()
  await p.getByLabel('Test email').waitFor()
  console.log('PASS logout and unauthorized rejection')
}
async function remove(id){
  step='delete-account-'+id
  if(!created.has(id)||await identity()!=='Tester '+id)throw Error()
  await click('Account')
  await p.getByLabel('Current password').fill(created.get(id))
  await p.getByLabel('Type DELETE to confirm').fill('DELETE')
  await change('Delete test account','account','DELETE')
  created.delete(id)
  await p.getByLabel('Test email').waitFor()
  console.log('PASS',step)
}
try{
  step='mutual-TLS'
  browser=await openPrivate()
  p=browser.page
  await p.getByLabel('Test email').waitFor()
  console.log('PASS Chrome HTTPS')
  const [a,b]=ids
  await confirm(a,'verify')
  await login(a)
  await stats(['0','0','0'])
  if(await records((await session()).csrf_token)!==0)throw Error()
  step='create-update'
  await click('Migraine diary')
  await click('Add preset A')
  await p.locator('h3').filter({hasText:'episode \u00b7 A'}).waitFor()
  await click('Switch preset')
  await p.locator('h3').filter({hasText:'episode \u00b7 B'}).waitFor()
  console.log('PASS create-update')
  for(const [label,kind] of [['Wellness','wellness'],['Early symptoms','early']]){
    step=kind
    await click(label)
    await click('Add preset A')
    await p.locator('h3').filter({hasText:kind+' \u00b7 A'}).waitFor()
    console.log('PASS',kind)
  }
  step='calendar-insights-refresh'
  await click('Calendar')
  await expect(p.locator('button.recorded').first()).toBeVisible()
  await expect(p.locator('.tracking-entry')).toHaveCount(3)
  await click('Insights')
  await stats(['1','1','1'])
  await p.reload()
  await stats(['1','1','1'])
  console.log('PASS calendar insights refresh')
  await logout()
  await confirm(b,'verify')
  await login(b)
  step='isolation'
  await p.getByText('No entries here yet.').waitFor()
  await stats(['0','0','0'])
  if(await records((await session()).csrf_token)!==0)throw Error()
  console.log('PASS isolation')
  await remove(b)
  await login(a)
  step='restart'
  console.log('RESTART')
  if((await input.next()).value!=='resume')throw Error()
  await p.reload({timeout:90000})
  await p.locator('h3').filter({hasText:'episode \u00b7 B'}).waitFor()
  console.log('PASS restart persistence')
  await stats(['1','1','1'])
  step='previous-session'
  const previous=await p.context().cookies(origin)
  const {csrf_token}=await session()
  if(await records(csrf_token)!==3)throw Error()
  await p.context().clearCookies()
  await p.reload()
  await confirm(a,'reset')
  step='revocation'
  await p.context().clearCookies()
  await p.context().addCookies(previous)
  if(await records(csrf_token)!==-401)throw Error()
  await p.reload()
  console.log('PASS previous session revoked')
  await login(a)
  step='delete-entry'
  await click('Migraine diary')
  await click('Delete entry')
  await p.getByText('No entries here yet.').waitFor()
  console.log('PASS delete-entry')
  await remove(a)
  console.log('PASS private staging')
}catch{
  const failure=step
  for(const id of [...created.keys()].reverse()){
    try{
      await p.goto(origin)
      if(await identity()===null)await login(id)
      if(await identity()==='Tester '+id)await remove(id)
    }catch{}
  }
  console.log('FAIL',failure,'unremoved new tester IDs:',[...created.keys()].join(',')||'none')
  process.exitCode=1
}finally{
  if(browser)await browser.close()
  process.stdin.destroy()
}
