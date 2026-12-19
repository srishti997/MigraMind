import {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowUpRight, Heart, Leaf, Moon, Plus, Settings, Trash2} from 'lucide-react'
import {CalendarFrame, OverviewHero, Sidebar, ThemeControl} from './WorkspaceChrome'
import {ExampleCard, ExampleEntries, ExampleInsights, HostedAttack, SessionStats, presets, type Entry} from './HostedViews'
import {localDate, monthCells} from './utils'
import './style.css'
import './hosted.css'

const dateKey = 'migramind-demo-add-dates'
type Dates = Record<string,string>
// Only retain this tab's confirmed addition dates, never cookies, CSRF or record content.
function readDates(): Dates {
  try {
    const saved = JSON.parse(sessionStorage.getItem(dateKey) || '{}')
    return Object.fromEntries(Object.entries(saved).filter(([,v])=>typeof v==='string' && /^\d{4}-\d{2}-\d{2}$/.test(v))) as Dates
  } catch { return {} }
}

type Diary = {records: Entry[]; actions_used: number}
type Operation = 'session' | 'resume' | 'read' | 'add' | 'edit' | 'remove' | 'reset' | 'revoke'

async function api(op: Operation, csrf: string, body: Record<string,string> = {}) {
  const response = await fetch('/api/sandbox?op=' + op, {
    method: 'POST', mode: 'same-origin', credentials: 'same-origin', cache: 'no-store',
    headers: {'Content-Type': 'application/json', 'X-Demo-Request': '1',
      ...(csrf ? {'X-Sandbox-CSRF': csrf} : {})},
    body: JSON.stringify(body), redirect: 'error', signal: AbortSignal.timeout(85000),
  })
  if (!response.ok) throw response.status
  return response.json()
}

function HostedSandbox() {
  const [diary, setDiary] = useState<Diary>()
  const [csrf, setCsrf] = useState('')
  const [busy, setBusy] = useState(true)
  const [message, setMessage] = useState('')
  const [retry, setRetry] = useState(false)

  const [dates,setDates] = useState<Dates>(readDates)
  const [page,setPage] = useState('Overview')
  const [theme,setTheme] = useState<'warm'|'dark'>('warm')
  const [attack,setAttack] = useState(false)
  const [month,setMonth] = useState(()=>new Date())
  const [selected,setSelected] = useState(()=>localDate(new Date()))
  const heading = useRef<HTMLHeadingElement>(null)
  const attackEntry = useRef<HTMLButtonElement>(null)
  useEffect(()=>{document.documentElement.dataset.theme=attack?'attack':theme},[attack,theme])
  useEffect(()=>{heading.current?.focus()},[page,!!diary])
  useEffect(()=>{
    try {
      if (Object.keys(dates).length) sessionStorage.setItem(dateKey,JSON.stringify(dates))
      else sessionStorage.removeItem(dateKey)
    } catch { /* Calendar metadata can stay in memory. */ }
  },[dates])

  function leave() {
    setDiary(undefined)
    setDates({})
    setCsrf('')
    setPage('Overview')
    setAttack(false)
    setTheme('warm')
  }

  async function run(op: Operation, body?: Record<string,string>) {
    setBusy(true)
    setMessage('')
    setRetry(false)
    try {
      const result = await api(op, csrf, body)
      if (op === 'revoke') {
        leave()
        setMessage('Session ended. This diary can no longer be opened.')
        return
      }
      const nextToken = result.csrf_token ?? csrf
      const data = op === 'resume' ? result : await api('read', nextToken)
      if (!nextToken || !data.fictional || !Array.isArray(data.records) ||
          data.records.some((r:Entry)=>!presets.some(p=>p.key===r.preset))) throw new Error()
      const records: Entry[] = data.records
      const known: Dates = {}
      for (const r of records) if (dates[r.id]) known[r.id]=dates[r.id]
      if (op==='add' && diary && data.actions_used===diary.actions_used+1) {
        const added = records.filter(r=>!diary.records.some(old=>old.id===r.id))
        if (added.length===1 && added[0].preset===body?.preset) known[added[0].id]=localDate(new Date())
      }
      setDates(known)
      setCsrf(nextToken)
      setDiary({records,actions_used:data.actions_used})
      if (op==='resume') setMessage('Temporary diary restored.')
      if (op==='edit') setMessage('Entry moved to its new preset. View all entries in Migraine diary.')
      if (op==='add') setMessage('Example added to your diary.')
      if (op==='remove') setMessage('Entry deleted.')
      if (op==='reset') setMessage('Diary cleared. Clearing uses one action and keeps your remaining budget.')
    } catch (error) {
      if (error===401) {
        leave()
        setMessage(op==='resume' ? '' : 'Session unavailable. Enable cookies or start again after a restart or expiry.')
      } else {
        setRetry(true)
        setMessage(error===429 ? 'Demo limit reached. Wait a minute or end this session.' :
          'Could not confirm the latest diary. Refresh before trying another change.')
      }
    } finally {
      setBusy(false)
    }
  }
  useEffect(()=>{void run('resume')},[])
  const status = <>
    <p role="status">{busy ? 'Connecting… The free server may take a minute to wake up.' : message}</p>
    {retry && <button className="secondary" disabled={busy} onClick={()=>run('resume')}>Refresh diary</button>}
  </>
  const temporary = 'Temporary fictional records · Shared across tabs for up to one hour. Server sleep or restart may clear them sooner.'
  if (!diary) return <main className="auth-shell"><section className="panel">
    <p className="eyebrow">MIGRAMIND PORTFOLIO</p><h1>A gentler space to explore</h1>
    <p>Try the live diary with fictional presets only. No account or personal health details needed.</p>
    <p>{temporary}</p><p>No emergency contact, location sharing or clinical predictions.</p>
    {status}
    {!retry && <button className="primary" disabled={busy} onClick={()=>run('session')}>Explore Demo</button>}
  </section></main>

  if (attack) return <HostedAttack exit={()=>{
    setAttack(false)
    requestAnimationFrame(()=>attackEntry.current?.focus())
  }}/>

  const {records,actions_used} = diary
  const disabled = busy || retry || actions_used>=24
  const themeControl = <ThemeControl theme={theme} setTheme={setTheme}/>
  function add(index:number) {
    const {key,label} = presets[index]
    return <button key={key} className="primary" disabled={disabled || records.length>=6}
      onClick={()=>run('add',{preset:key})}><Plus size={18}/>Add {label.toLowerCase()} example</button>
  }
  function entries(list:Entry[]) {
    return list.length ? <div className="entries">{list.map(({id,label,preset},i)=>{
      const date = dates[id] && new Date(dates[id]+'T12:00:00')
      return <article className="entry hosted-entry" key={id}>
        <div className="datebadge"><b>{date?date.getDate():'–'}</b>
          <span>{date?date.toLocaleString('en',{month:'short'}):'N/A'}</span></div>
        <div className="entrybody"><h3>{label}</h3>
          <p>{date?'Added in this tab · '+dates[id]:'Addition date unavailable'}</p></div>
        <div className="actions">
          <select aria-label={'Change entry '+(i+1)} disabled={disabled} value={preset}
            onChange={e=>run('edit',{id,preset:e.target.value})}>
            {presets.map(p=><option key={p.key} value={p.key}>{p.label}</option>)}
          </select>
          <button className="icon" aria-label={'Delete entry '+(i+1)} disabled={disabled}
            onClick={()=>run('remove',{id})}><Trash2 size={16}/></button>
        </div>
      </article>
    })}</div> : <p className="empty">No fictional entries here yet.</p>
  }
  const calendar = <section className="panel">
    <CalendarFrame month={month} setMonth={setMonth}>
      {monthCells(month).map((day,i)=>{
        const date = day?localDate(new Date(month.getFullYear(),month.getMonth(),day)):''
        const count = records.filter(r=>dates[r.id]===date).length
        return <button key={i} disabled={!day} aria-label={day?date+': '+count+' additions':'Empty calendar cell'}
          aria-pressed={day?selected===date:undefined}
          className={[date===localDate(new Date())?'today':'',count?'recorded':'',date===selected?'selected':''].join(' ')}
          onClick={()=>{setSelected(date);setPage('Calendar')}}>
          <span>{day||''}</span>{count>0&&<span className="calendar-marker">{count}</span>}
        </button>
      })}
    </CalendarFrame>
    <p className="helper calendar-key">Counts show remaining entries added in this tab by local date.
      Presets have no symptom dates. Other tabs or blocked storage may leave entries undated.</p>
  </section>
  const card = <section className="panel saved-support-card"><h2>Caregiver companion card</h2><ExampleCard/></section>
  const support = <section className="support-banner">
    <span className="support-icon"><Heart/></span><div><h3>Support that feels like you.</h3>
      <p>Explore Alex’s illustrative preferences without contacting anyone.</p></div>
    <button className="text-button" onClick={()=>setPage('Caregiver profile')}>Your support profile <ArrowUpRight size={17}/></button>
  </section>
  const checkins = page==='Daily status'
  const category = checkins ? 2 : 1
  return <div className="app hosted">
    <a className="skip-link" href="#page-content">Skip to page content</a>
    <Sidebar page={page} name="Alex" fictional demo navigate={next=>{
      if (page===next) heading.current?.focus()
      setPage(next)
    }}/>
    <div className="main-shell">
      <header><span><span className="status-dot"/> Here for your everyday</span>
        <div className="header-actions">
          <button className="secondary" disabled={busy} onClick={()=>run('revoke')}>End session</button>
          {themeControl}
          <button ref={attackEntry} className="mode-button" disabled={busy} onClick={()=>setAttack(true)}>
            <Moon size={17}/> Enter Attack Mode
          </button>
        </div>
      </header>
      <main id="page-content" tabIndex={-1}>
        <div className="notice" role="note">{temporary}</div>
        <div className="page-heading">
          <div><p className="eyebrow">YOUR WELLBEING, IN FOCUS</p>
            <h1 ref={heading} tabIndex={-1}>{page==='Overview'?'A gentler day, Alex.':page}</h1>
            <p>{page==='Overview'?'Make space for how you feel. We’ll help you see the bigger picture.':'Explore fictional examples only.'}</p>
          </div>
          {page==='Overview'&&add(0)}
        </div>
        <section className="demo-guide" aria-label="Temporary session">
          <div className="panel-heading">
            <h2>Live diary · {records.length} of 6</h2>
            <span>{24-actions_used} actions left</span>
          </div>
          <p>Each change uses one action. Clearing your diary keeps the current session and its limits.</p>
          {records.length===6&&<p>Diary full. Delete an example to make room.</p>}
          {actions_used>=24&&<p>Action limit reached. You can still read entries or end this session.</p>}
          <div className="demo-guide-actions">
            <button className="secondary" onClick={()=>setPage('Migraine diary')}>View diary</button>
            <button className="secondary" disabled={busy} onClick={()=>run('resume')}>Refresh diary</button>
            <button className="secondary" disabled={disabled||!records.length} onClick={()=>run('reset')}>Clear diary</button>
          </div>
          {status}
        </section>
        {page==='Overview'&&<>
          <OverviewHero demoMode onCheckin={()=>setPage('Daily status')}/>
          <section className="panel"><h2>Daily migraine status</h2>
            <p>Try a fictional check-in. Missing entries cannot tell us how someone felt.</p>
            <div className="actions">{add(2)}{add(1)}</div>
          </section>
          <SessionStats records={records}/>
          <div className="dashboard-grid">
            <section className="panel"><div className="panel-heading"><h2>Recent episodes</h2>
              <button className="text-button" onClick={()=>setPage('Migraine diary')}>View diary <ArrowUpRight size={15}/></button></div>
              {entries(records.filter(r=>r.preset==='episode_example').slice(-3).reverse())}
            </section>
            {calendar}
          </div>
          {support}
        </>}
        {page==='Migraine diary'&&<section className="panel"><h2>Your recorded examples</h2>
          <p className="helper">Choose a preset to add it. Changing a dropdown updates that entry immediately.</p>
          <div className="actions">{presets.map((_,i)=>add(i))}</div>{entries(records)}
        </section>}
        {(checkins||page==='Wellness')&&<>
          <section className="panel"><h2>{checkins?'Daily status check-ins':'Daily wellness check-ins'}</h2>
            <p className="helper">Each preset adds a fictional entry without health measurements.</p>
            {add(category)}{entries(records.filter(r=>r.preset===presets[category].key))}
          </section>
          {!checkins&&<ExampleEntries wellness/>}
        </>}
        {page==='Calendar'&&<div className="dashboard-grid">{calendar}
          <section className="panel"><h2>{new Date(selected+'T12:00:00').toLocaleDateString('en',{dateStyle:'long'})}</h2>
            {entries(records.filter(r=>dates[r.id]===selected))}
            {records.some(r=>!dates[r.id])&&<><h3>Undated entries</h3>{entries(records.filter(r=>!dates[r.id]))}</>}
          </section>
        </div>}
        {page==='Insights'&&<><SessionStats detailed records={records}/><ExampleInsights/></>}
        {page==='Early symptoms'&&<ExampleEntries/>}
        {page==='Caregiver profile'&&card}
        {page==='Trusted contacts'&&<><section className="panel"><h2>Your trusted circle</h2>
          <p>Contact details, calls, text messages and location sharing are disabled in this demo.</p></section>{support}</>}
        {page==='Support feedback'&&<><section className="panel"><h2>Support feedback</h2>
          <p>Feedback collection is disabled. Explore the sample support card in Attack Mode.</p></section>{card}</>}
        {page==='Settings'&&<section className="panel profile"><span className="stat-icon mint"><Settings/></span>
          <h2>Make this space comfortable.</h2><p>Appearance changes last until you leave or refresh.</p>
          <div className="appearance-setting">{themeControl}</div></section>}
        {page==='Account'&&<section className="panel"><h2>Account unavailable</h2>
          <p>Alex is an illustrative profile. No sign-in, account or personal data export is available.</p></section>}
        <footer><Leaf size={14}/> Fictional portfolio · No medical advice or predictions.
          <span>No emergency contact or location sharing.</span></footer>
      </main>
    </div>
  </div>
}

createRoot(document.getElementById('root')!).render(<HostedSandbox/>)
