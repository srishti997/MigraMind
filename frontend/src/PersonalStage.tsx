import {useEffect, useState, type FormEvent} from 'react'
import {createRoot} from 'react-dom/client'
import {api,clearAuthentication} from './api'
import {IdleSessionWarning,readIdleSession,type IdleSession} from './IdleSession'
import {announceSessionChange,observeSessionChange} from './sessionEvents'
import {Sidebar,OverviewHero,CalendarFrame,ThemeControl} from './WorkspaceChrome'
import {localDate,monthCells} from './utils'
import {HostedAttack} from './HostedViews'
import './style.css'

type Account={id:number;display_name:string}
type Item={id:number;kind:'episode'|'wellness'|'early';variant:'A'|'B';date:string}
const sections={'Migraine diary':'episode','Wellness':'wellness','Early symptoms':'early'} as const
const pages=['Overview',...Object.keys(sections),'Calendar','Insights','Account']
const notice=<p className="notice">Private staging · Fictional accounts and presets only. Use a unique test password.
  No personal health information, communication, location sharing or predictions.</p>

function Stage() {
  const [user,setUser]=useState<Account>()
  const [idle,setIdle]=useState<IdleSession>()
  const [mode,setMode]=useState<'login'|'verify'|'reset'>('login')
  const [pending,setPending]=useState('')
  const [busy,setBusy]=useState(true)
  const [message,setMessage]=useState('')
  const [rows,setRows]=useState<Item[]>([])
  const [page,setPage]=useState('Overview')
  const [theme,setTheme]=useState<'warm'|'dark'>('warm')
  const [attack,setAttack]=useState(false)
  const [month,setMonth]=useState(new Date())
  const [day,setDay]=useState(new Date().toISOString().slice(0,10))
  useEffect(()=>{document.documentElement.dataset.theme=attack?'attack':theme},[theme,attack])

  function close() {
    clearAuthentication()
    // Tear down private views and pending work before a new session bootstrap.
    window.location.replace('/')
  }
  function changed() {announceSessionChange();close()}
  async function action(fn:()=>Promise<void>) {
    setBusy(true); setMessage('')
    try {await fn()} catch {setMessage('Request failed. Check your credentials, code, connection or request limit.')}
    finally {setBusy(false)}
  }
  async function refresh(){setRows(await api('records'))}
  async function receive(result:any,started:number) {
    if (!result.user) return
    const timing=readIdleSession(result,started)
    if(!timing || timing.deadline<=performance.now())throw new Error()
    setUser(result.user);setIdle(timing)
    await refresh()
  }
  useEffect(()=>{
    const stop=observeSessionChange(close)
    window.addEventListener('migramind-session-ended',close)
    const restored=(e:PageTransitionEvent)=>{if(e.persisted)close()}
    window.addEventListener('pageshow',restored)
    void action(async()=>{const start=performance.now();await receive(await api('auth/session'),start)})
    return ()=>{stop();window.removeEventListener('pageshow',restored);window.removeEventListener('migramind-session-ended',close)}
  },[])

  function authenticate(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    const form=e.currentTarget
    const values=Object.fromEntries(new FormData(form))
    void action(async()=>{
      if(mode==='login'){
        const started=performance.now()
        const result=await api('auth/login','POST',values)
        announceSessionChange()
        await receive(result,started)
      }else if(!pending){
        await api('auth/request','POST',{email:values.email,purpose:mode})
        setPending(String(values.email))
        setMessage('If eligible, ask the test operator for your code. It expires in 15 minutes.')
      }else{
        await api('auth/confirm','POST',{...values,email:pending,purpose:mode})
        form.reset()
        setMode('login');setPending('');setMessage('Confirmed. Sign in with your test password.')
      }
    })
  }
  const status=<p role="status">{busy?'Please wait…':message}</p>
  if(!user || !idle)return <main className="auth-shell"><section className="panel auth-panel">
    <p className="eyebrow">MIGRAMIND · YOUR PERSONAL SPACE</p>
    <h1>{mode==='login'?'Welcome back.':mode==='verify'?'Create a test account':'Reset test password'}</h1>
    {notice}{status}
    <form key={mode+pending} onSubmit={authenticate}>
      {pending?<label>Verification code<input type="password" name="code" required autoComplete="one-time-code" maxLength={43}/></label>:
        <label>Test email<input name="email" type="email" placeholder="tester-01@example.test" required pattern="tester-[0-9]{2}@example[.]test"/></label>}
      {(mode==='login'||pending)&&<label>Password<input type="password" name="password" required
        autoComplete={pending?'new-password':'current-password'} minLength={pending?15:1} maxLength={128}/></label>}
      {pending&&<p className="helper">Use at least 15 characters. Never reuse a real password.</p>}
      <button className="primary full" disabled={busy}>{mode==='login'?'Sign in':pending?'Confirm code':'Request test code'}</button>
    </form>
    {mode==='login'?<>
      <button className="secondary full" disabled={busy} onClick={()=>setMode('verify')}>Create a new account</button>
      <button className="text-button" disabled={busy} onClick={()=>setMode('reset')}>Forgot password?</button>
    </>:<button className="secondary" disabled={busy} onClick={()=>{setMode('login');setPending('');setMessage('')}}>Back to sign in</button>}
  </section></main>

  async function logout(){await api('auth/logout','POST',{});changed()}
  function mutation(method:string,row:Partial<Item>){
    void action(async()=>{
      const path=row.id?'records/'+row.kind+'/'+row.id:'records'
      await api(path,method,method==='DELETE'?undefined:{kind:row.kind,variant:row.variant})
      await refresh()
    })
  }
  const kind=sections[page as keyof typeof sections]
  const list=rows.filter(r=>page==='Calendar'?r.date===day:!kind||r.kind===kind)
  return <>
    <IdleSessionWarning session={idle} accountId={user.id} onUpdate={setIdle} onExpired={close} onSignOut={logout}/>
    {attack?<HostedAttack exit={()=>setAttack(false)}/>:<div className="app">
      <Sidebar name={user.display_name} fictional demo page={page} pages={pages} navigate={setPage}/>
      <div className="main-shell"><header><span>Private rehearsal</span><div className="header-actions">
        <ThemeControl theme={theme} setTheme={setTheme}/>
        <button className="mode-button" onClick={()=>setAttack(true)}>Enter Attack Mode</button>
        <button disabled={busy} className="secondary" onClick={()=>action(logout)}>Sign out</button>
      </div></header>
      <main id="page-content" tabIndex={-1}>{notice}
        <h1>{page==='Overview'?'A gentler day, '+user.display_name+'.':page}</h1>{status}
        {page==='Overview'&&<OverviewHero demoMode onCheckin={()=>setPage('Wellness')}/>}
        {(page==='Insights'||page==='Overview')&&<div className="stats">
          {Object.entries(sections).map(([label,k])=><article key={k}><span>{label}</span>
            <div><b>{rows.filter(r=>r.kind===k).length}</b></div><p>Fictional entries</p></article>)}
        </div>}
        {page==='Calendar'&&<section className="panel"><CalendarFrame month={month} setMonth={setMonth}>
          {monthCells(month).map((d,i)=>{
            const date=d?localDate(new Date(month.getFullYear(),month.getMonth(),d)):''
            return <button key={i} disabled={!d} className={rows.some(r=>r.date===date)?'recorded':''}
              aria-pressed={day===date} onClick={()=>setDay(date)}>{d}</button>
          })}
        </CalendarFrame><p>Fixture dates in UTC · {day}</p></section>}
        {page==='Account'?<section className="panel"><h2>{user.display_name}</h2>
          <form onSubmit={e=>{
            e.preventDefault()
            const data=Object.fromEntries(new FormData(e.currentTarget))
            void action(async()=>{await api('account','DELETE',data);changed()})
          }}>
            <label>Current password<input name="password" type="password" required autoComplete="current-password"/></label>
            <label>Type DELETE to confirm<input name="confirmation" pattern="DELETE" required/></label>
            <button className="secondary" disabled={busy}>Delete test account</button>
          </form>
        </section>:<section className="panel">
          <h2>Fictional records</h2>
          {kind&&<div className="actions">{(['A','B'] as const).map(variant=>
            <button key={variant} className="primary" disabled={busy} onClick={()=>mutation('POST',{kind,variant})}>Add preset {variant}</button>)}</div>}
          {kind==='wellness'&&<p>One wellness example per UTC day.</p>}
          {!list.length&&<p className="empty">No entries here yet.</p>}
          {list.map(r=><article className="tracking-entry" key={r.kind+r.id}>
            <h3>{r.kind} · {r.variant} · {r.date}</h3>
            <div className="actions"><button className="secondary" disabled={busy}
              onClick={()=>mutation('PUT',{...r,variant:r.variant==='A'?'B':'A'})}>Switch preset</button>
              <button className="secondary" disabled={busy} onClick={()=>mutation('DELETE',r)}>Delete entry</button></div>
          </article>)}
        </section>}
      </main></div>
    </div>}
  </>
}
createRoot(document.getElementById('root')!).render(<Stage/>)
