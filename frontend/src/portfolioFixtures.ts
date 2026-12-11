import type {Episode, Wellness, Early, Insights} from './tracking';

// Fixed fictional examples. These are not visitor data or clinical predictions.
export const referenceDate='2026-01-03';
export const episodes:Episode[]=[
 {id:1,date:'2026-01-02',severity:3,duration:60,trigger:'Stress',notes:'Fictional example',symptoms:['Nausea'],timezone_name:'UTC'},
 {id:2,date:'2026-01-02',severity:5,duration:90,trigger:'Poor sleep',notes:'Fictional example',symptoms:['Nausea','Light sensitivity'],timezone_name:'UTC'}
];
export const wellness:Wellness[]=[{id:1,date:'2026-01-02',timezone_name:'UTC',recorded_at:'2026-01-02T18:00:00Z',sleep_hours:7,sleep_quality:6,stress:4,hydration_ml:1500,missed_meals:false,screen_hours:3,menstrual_notes:null,episode_observation:'episode'}];
export const early:Early[]=[{id:1,symptom:'Fatigue',onset_at:'2026-01-02T09:00:00Z',timezone_name:'UTC',notes:'Fictional observation'}];
function dates(days:number){return Array.from({length:days},(_,i)=>new Date(Date.parse(referenceDate+'T12:00:00Z')-(days-1-i)*86400000).toISOString().slice(0,10))}
export const insights:Insights={data_status:'available',headache_days:1,episode_count:2,average_severity:4,average_duration_minutes:75,severity_count:2,duration_count:2,wellness_days:1,window_start:dates(30)[0],window_end:referenceDate,timezone_name:'UTC',daily:dates(30).map(date=>({date,episodes:date==='2026-01-02'?2:0,headache_reported:date==='2026-01-02'})),limitations:'Fictional observations only; missing entries do not establish episode-free days.'};
export function patterns(days:number){if(![7,30,90].includes(days))throw new Error('Unsupported example range');const daily=dates(days);return {version:'portfolio-1',window_start:daily[0],window_end:referenceDate,timezone_name:'UTC',data_status:'insufficient_data',summary:{timed_episodes:0,average_severity:4,severity_count:2,average_duration_minutes:null,duration_count:0,wellness_checkins:1,early_observations:1,early_before_onset:0,early_timing_uncertain:1,cycle_notes_checkins:0},warnings:{legacy_date_only_episodes:2},factors:[],daily:daily.map(date=>({date,episodes:0,status:date==='2026-01-02'?'episode_recorded':'unknown',completed:true})),symptoms:[{symptom:'Fatigue',count:1}],timeline:[{kind:'early',id:1,label:'Fatigue',at:'2026-01-02T09:00:00Z',ended_at:null,relation:'No timed episode onset available',hours_before:null}],timeline_total:1,daily_observations:[{id:1,date:'2026-01-02',timezone_name:'UTC',recorded_at:'2026-01-02T18:00:00Z',episode_observation:'episode'}],comparison_minimum_per_group:3,comparison_basis:'Fictional records are insufficient for comparison.',limitations:['Not medical advice; no predictions or causal conclusions.']}}
const values={date:'2026-01-02',timezone_name:'UTC',status:'migraine',observed_at:'2026-01-02T18:00:00Z',event_at:'',sleep_hours:7,sleep_quality:6,stress:4,hydration_ml:1500,routine_changes:null,early_symptoms:'Fatigue'};
const checkin={id:1,date:values.date,timezone_name:'UTC',created_at:values.observed_at,revision:1,deleted_at:null,values,retrospective:false,day_complete:true,whole_day_confirmed:false,episode_discrepancy:null,wellness_discrepancy:false};
const resources:Record<string,unknown>={episodes,wellness,'early-symptoms':early,insights,contacts:[],profile:{name:'Alex',support:'Quiet company',avoid:'Bright lights',communication:'Ask before helping',environment:'A quiet room'},'support/preferences':{},'support/recommendations':{actions:[]},'support/feedback':[],'attack-sessions':[],'attack-sessions/current':null,'v1/forecast':{status:'model_unavailable'},'daily-checkins':[checkin],'daily-checkins/1/history':[{id:1,revision:1,action:'created',recorded_at:values.observed_at,values}]};
export function portfolioApi(path:string,method='GET'):unknown{
 if(method!=='GET'||path.startsWith('/')||path.includes('#'))throw new Error('Portfolio mode permits fictional read-only views only.');
 const url=new URL(path,'https://fixture.invalid/');if(url.origin!=='https://fixture.invalid')throw new Error('Unknown portfolio resource');
 const key=url.pathname.slice(1);let result:unknown;
 if(key==='pattern-insights'){const keys=[...url.searchParams.keys()];if(keys.some(k=>!['days','timezone_name'].includes(k))||url.searchParams.getAll('days').length!==1||url.searchParams.getAll('timezone_name').length>1)throw new Error('Invalid fixture query');result=patterns(Number(url.searchParams.get('days')))}
 else {const allowed:Record<string,string[]>={'insights':['timezone_name'],'daily-checkins':['include_deleted']};if([...url.searchParams.keys()].some(k=>!(allowed[key]||[]).includes(k))||!Object.prototype.hasOwnProperty.call(resources,key))throw new Error('Unknown portfolio resource');result=resources[key]}
 return JSON.parse(JSON.stringify(result));
}
