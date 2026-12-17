import {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Activity, Leaf, Sun, Heart, Plus, Trash2} from 'lucide-react'
import './style.css'
import './hosted.css'

const presets = [
  {key: 'episode_example', label: 'Episode', icon: Activity, hint: 'Try a migraine diary entry'},
  {key: 'wellness_example', label: 'Wellness', icon: Sun, hint: 'Add a daily wellness example'},
  {key: 'checkin_example', label: 'Check-in', icon: Heart, hint: 'Explore a support check-in'},
]
type Entry = {id: string; preset: string; label: string}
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

  async function run(op: Operation, body?: Record<string,string>) {
    setBusy(true)
    setMessage('')
    setRetry(false)
    try {
      const result = await api(op, csrf, body)
      if (op === 'revoke') {
        setCsrf('')
        setDiary(undefined)
        setMessage('Session ended. This diary can no longer be opened.')
        return
      }
      const nextToken = result.csrf_token ?? csrf
      const data = op === 'resume' ? result : await api('read', nextToken)
      if (!nextToken || !data.fictional || !Array.isArray(data.records)) throw new Error()
      setCsrf(nextToken)
      setDiary(data)
      if (op === 'resume') setMessage('Temporary diary restored.')
    } catch (error) {
      if (error === 401) {
        setCsrf('')
        setDiary(undefined)
        setMessage(op === 'resume' ? '' : 'Session unavailable. Enable cookies or start again after a restart or expiry.')
      } else {
        setRetry(true)
        setMessage(error === 429 ? 'Demo limit reached. Wait a minute or end this session.' :
          'Could not confirm the latest diary. Refresh to check before trying another change.')
      }
    } finally {
      setBusy(false)
    }
  }
  useEffect(() => { void run('resume') }, [])
  const limited = diary?.actions_used === 24
  const disabled = busy || retry || limited

  return <main className="fiction">
    <div className="demo-bar"><strong><Leaf aria-hidden/> MigraMind</strong><span>Fictional demo</span></div>
    <h1>A little more ease.</h1>
    <p className="demo-intro">Explore a migraine diary with fictional examples. No account or personal details needed.</p>
    <p className="notice">Temporary storage · Your diary is shared across tabs in this browser for up to one hour.
      It can disappear sooner if the free server sleeps or restarts.</p>
    <div role="status">{busy ? 'Connecting… The free server may take a minute to wake up.' : message}</div>
    {retry && <button className="secondary" disabled={busy} onClick={() => run('resume')}>Refresh diary</button>}
    {!diary && !retry && <button className="primary" disabled={busy} onClick={() => run('session')}>Start a fictional diary</button>}
    {diary && <>
      <div className="demo-bar"><h2>Add an example</h2><span>{24 - diary.actions_used} actions left</span></div>
      <div className="demo-presets">
        {presets.map(({key, label, icon: Icon, hint}) =>
          <button className="panel" key={key} disabled={disabled || diary.records.length >= 6}
            onClick={() => run('add', {preset:key})}>
            <Icon aria-hidden/><strong>{label}</strong><span>{hint}</span><Plus aria-hidden/>
          </button>)}
      </div>
      <section className="panel">
        <div className="demo-bar"><h2>Diary · {diary.records.length} of 6</h2>
          <button className="secondary" disabled={disabled || !diary.records.length}
            onClick={() => run('reset')}>Clear diary</button></div>
        {!diary.records.length && <p>Choose an example above to make your first entry.</p>}
        {diary.records.map(({id, preset, label}, index) =>
          <div className="demo-row" key={id}>
            <span>{index + 1}. {label}</span>
            <select aria-label={'Change entry ' + (index+1)} disabled={disabled} value={preset}
              onChange={event => run('edit', {id, preset:event.target.value})}>
              {presets.map(p => <option value={p.key} key={p.key}>{p.label}</option>)}
            </select>
            <button className="secondary" aria-label={'Delete entry ' + (index+1)} disabled={disabled}
              onClick={() => run('remove', {id})}><Trash2 size={18} aria-hidden/></button>
          </div>)}
      </section>
      <div className="demo-bar"><span>{limited ? 'Action limit reached.' : 'Each change, including clearing, uses one action.'}</span>
        <button className="secondary" disabled={busy} onClick={() => run('revoke')}>End session</button></div>
    </>}
    <p className="demo-note">Portfolio demonstration only. No emergency messages, location sharing or clinical predictions. No medical advice.</p>
  </main>
}

createRoot(document.getElementById('root')!).render(<HostedSandbox/>)
