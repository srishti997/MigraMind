/** Start an isolated Chrome process so client-auth choices never survive a restart. */
import {chromium} from '@playwright/test'
import {execFile} from 'node:child_process'
import {promisify} from 'node:util'
import {tmpdir} from 'node:os'
import {basename,join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {copyFileSync,mkdirSync,mkdtempSync,rmSync} from 'node:fs'

const origin='https://stage.localhost'
const picker=fileURLToPath(new URL('../../scripts/Select-StageClient.ps1',import.meta.url))
export async function openPrivate(probe=false){
  const dir=mkdtempSync(join(tmpdir(),'mm-check-'))
  let browser
  async function close(){
    try {await browser?.close()} finally {rmSync(dir,{recursive:true,force:true,maxRetries:5})}
  }
  try {
    mkdirSync(join(dir,'Default'))
    copyFileSync(join(process.env.LOCALAPPDATA,'MigraMind','ChromeStage','Default','ServerCertificate'),join(dir,'Default','ServerCertificate'))
    browser=await chromium.launchPersistentContext(dir,{channel:'chrome',headless:false,
      serviceWorkers:'block',args:['--disable-background-networking','--disable-sync','--no-first-run','--force-renderer-accessibility']})
    await browser.route('**/*',route=>{
      const url=new URL(route.request().url())
      if(url.origin!==origin || (probe && url.href!==origin+'/')) return route.abort()
      return route.continue()
    })
    const page=await browser.newPage()
    page.setDefaultTimeout(20000)
    const [response,selection]=await Promise.all([
      page.goto(origin,{timeout:25000}),
      promisify(execFile)('powershell.exe',['-NoProfile','-NonInteractive','-File',picker,'-Session',basename(dir)],
        {timeout:18000,windowsHide:true})
    ])
    if(selection.stdout.trim()!=='Verified staging selection'||response.status()!==200||
        !await page.locator('meta[content="personal-stage-v1"]').count())throw Error('Unverified response')
    return {page,close}
  }catch(err){
    await close()
    const reason=err.stderr?.match(/No verified staging dialog|No matching certificate row|Client selection not confirmed|Expected isolated Chrome process|Issuer check failed|Expected one current staging identity/)?.[0]
    throw Error(reason??err.message.match(/net::[A-Z_]+/)?.[0]??'Private Chrome check failed')
  }
}

if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  try{
    const probe=process.argv[2]==='--probe'
    const {page,close}=await openPrivate(probe)
    console.log('PASS active client selected, verified HTTPS, HTTP 200, staging HTML')
    if(!probe)await new Promise(done=>page.once('close',done))
    await close()
  }catch(e){console.error(e.message);process.exitCode=1}
}
