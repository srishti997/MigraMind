import {useEffect, useRef, useState} from 'react'
import {Activity, Heart, Leaf, X} from 'lucide-react'
import {EarlyEntries, InsightsPanel, WellnessEntries} from './TrackingViews'
import {PatternReport} from './PatternReport'
import * as examples from './portfolioFixtures'

export const presets = [
  {key: 'episode_example', label: 'Episode', icon: Activity},
  {key: 'wellness_example', label: 'Wellness', icon: Leaf},
  {key: 'checkin_example', label: 'Check-in', icon: Heart},
] as const
export type Entry = {id: string; preset: string; label: string}

export function SessionStats({records, detailed=false}: {records: Entry[]; detailed?: boolean}) {
  const counts = presets.map(p => records.filter(r => r.preset === p.key).length)
  return <section className="insights-section" aria-label="Live session statistics">
    <div className="section-label"><h2>Your session</h2><span>Current fictional records</span></div>
    <div className="stats">{presets.map(({key, label, icon: Icon},i) =>
      <article key={key}>
        <span className="stat-icon mint"><Icon size={20}/></span>
        <span>{label} entries</span><div><b>{counts[i]}</b></div>
        <p>{records.length ? Math.round(100 * counts[i] / records.length) + '% of current entries' : 'No entries yet'}</p>
      </article>)}</div>
    {detailed && <section className="panel">
      <h2>Your recorded patterns</h2>
      <p>Entry types in the order they were added, using their current presets.</p>
      {records.length ? <ol className="hosted-sequence">{records.map((entry,i) => {
        const preset = presets.find(p=>p.key===entry.preset)!
        return <li key={entry.id}><preset.icon size={18}/> {i+1}. {preset.label}</li>
      })}</ol> : <p className="empty">Add a preset to see the sequence.</p>}
      <p className="helper">These counts reflect your choices in this demo. Presets contain no pain ratings,
        durations or symptom times, so clinical trends and forecasts are unavailable.</p>
    </section>}
  </section>
}

export function ExampleInsights() {
  const [days,setDays] = useState(30)
  return <details className="panel hosted-example">
    <summary>Explore illustrative charts and pattern insights</summary>
    <p className="notice">Illustration only · Fixed portfolio examples through 3 January 2026 UTC.
      These charts are independent of your live diary. The sample episodes have dates but no exact onset times.</p>
    <InsightsPanel episodes={examples.episodes} insights={examples.insights}/>
    <div className="pattern-insights">
      <label>Example window<select value={days} onChange={e=>setDays(Number(e.target.value))}>
        {[7,30,90].map(d=><option key={d} value={d}>{d} days</option>)}
      </select></label>
      <PatternReport data={examples.patterns(days)}/>
    </div>
  </details>
}

export function ExampleEntries({wellness=false}: {wellness?:boolean}) {
  const readOnly = {readOnly:true, onEdit:()=>{}, onDelete:()=>{}}
  return <section className="panel">
    <h2>{wellness?'Illustrative wellness details':'Possible early symptoms'}</h2>
    <p className="notice">Illustration only · January 2026 portfolio example. Excluded from your session.</p>
    {wellness ? <WellnessEntries {...readOnly} entries={examples.wellness}/> : <EarlyEntries {...readOnly} entries={examples.early}/>}
  </section>
}

export function ExampleCard() {
  const profile = examples.portfolioApi('profile') as Record<string,string>
  return <>
    <p className="helper">Illustrative support preferences for Alex · No messages or location sharing.</p>
    <dl>{[['Preferred environment','environment'],['What helps','support'],['What to avoid','avoid'],
      ['Communication','communication']].map(([label,key])=>
      <div key={key}><dt>{label}</dt><dd>{profile[key]}</dd></div>)}</dl>
  </>
}

export function HostedAttack({exit}: {exit:()=>void}) {
  const title = useRef<HTMLHeadingElement>(null)
  const [open,setOpen] = useState(false)
  useEffect(()=>title.current?.focus(),[])
  return <div className="app attack">
    <main className="attack-content assistance" onKeyDown={event=>{if(event.key==='Escape') exit()}}>
      <div className="attack-heading">
        <div><p className="eyebrow">ATTACK ASSISTANCE</p><h1 ref={title} tabIndex={-1}>One thing at a time.</h1></div>
        <div className="attack-top-actions">
          <button className="attack-exit" onClick={exit}><X size={20}/> Exit Attack Mode</button>
          <button disabled className="attack-button sos-entry"><Heart/> SOS / Get help</button>
        </div>
      </div>
      <div className="session-strip"><p>Fictional preview · No tracking, calls, texts or location access.</p></div>
      <div className="assistance-grid">
        <section className="assistance-card">
          <h2>Your support options</h2>
          <div className="assistance-actions"><button className="attack-button" aria-expanded={open}
            aria-controls="example-support" onClick={()=>setOpen(!open)}>{open?'Hide':'Show'} support card</button></div>
        </section>
        <section className="assistance-card emergency-card"><h2>Urgent help</h2>
          <p>This demo cannot contact anyone. In an emergency, contact your local emergency service directly.</p>
        </section>
      </div>
      <section className="support-card" id="example-support" hidden={!open}><h2>My support card</h2><ExampleCard/></section>
    </main>
  </div>
}
