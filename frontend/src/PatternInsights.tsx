import {useEffect,useState} from 'react';
import {portfolioMode} from './portfolioMode';
import {api} from './api';
import {deviceZone} from './tracking';

export type Factor={key:string,label:string,unit:string,count:number,missing_count:number,mean:number|null,comparison_status:string,episode_days:number,non_episode_days:number,episode_mean:number|null,non_episode_mean:number|null};
export type PatternData={version:string,window_start:string,window_end:string,timezone_name:string,data_status:string,
 summary:{timed_episodes:number,average_severity:number|null,severity_count:number,average_duration_minutes:number|null,duration_count:number,wellness_checkins:number,early_observations:number,early_before_onset:number,early_timing_uncertain:number,cycle_notes_checkins:number},
 warnings:Record<string,number>,factors:Factor[],daily:{date:string,episodes:number,status:string,completed:boolean}[],
 symptoms:{symptom:string,count:number}[],timeline:{kind:string,id:number,label:string,at:string,ended_at:string|null,relation:string,hours_before:number|null}[],timeline_total:number,
 daily_observations:{id:number,date:string,timezone_name:string,recorded_at:string,episode_observation:string|null}[],comparison_minimum_per_group:number,comparison_basis:string,limitations:string[]};
import {PatternReport} from './PatternReport';

export function PatternInsights({refreshKey=0}:{refreshKey?:number}){
 const [zone,setZone]=useState(()=>portfolioMode?'UTC':deviceZone()),[days,setDays]=useState(30),[data,setData]=useState<PatternData|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(true),[retry,setRetry]=useState(0);
 useEffect(()=>{let live=true;setLoading(true);setData(null);setError('');api(`pattern-insights?timezone_name=${encodeURIComponent(zone)}&days=${days}`).then(result=>{if(live){if(!result?.version)throw new Error('Insights response unavailable.');setData(result)}}).catch(()=>{if(live)setError('Your pattern insights could not be loaded. Please retry.')}).finally(()=>{if(live)setLoading(false)});return()=>{live=false}},[zone,days,refreshKey,retry]);
 return <div className="pattern-insights"><section className="panel"><h2>Your recorded patterns</h2><p>Descriptive observations from your account. Associations do not establish triggers, causes or a diagnosis.</p><div className="pattern-controls"><label>Reporting window<select value={days} onChange={e=>setDays(Number(e.target.value))}><option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option></select></label><label>Reporting timezone<select disabled={portfolioMode} value={zone} onChange={e=>setZone(e.target.value)}>{Array.from(new Set([deviceZone(),'UTC','Asia/Kolkata','America/New_York','Europe/London'])).map(z=><option key={z}>{z}</option>)}</select></label></div><p className="helper">Daily sleep, stress and other wellness values have dates, not exposure onset times. Their recording timestamp does not establish whether they preceded an attack.</p></section>
 {loading&&<p role="status">Loading your recorded patterns…</p>}{error&&<div role="alert" className="error">{error} <button className="secondary" onClick={()=>setRetry(v=>v+1)}>Retry pattern insights</button></div>}
 {data&&<PatternReport data={data}/>}
 </div>
}
