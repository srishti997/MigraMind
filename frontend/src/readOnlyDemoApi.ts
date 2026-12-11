// Offline integration adapter: this module exposes no arbitrary URL or mutation API.
export type PatternWindow=7|30|90;
type Validator=(v:unknown)=>boolean;
const text=(n:number):Validator=>v=>typeof v==='string'&&v.length<=n;
const integer:Validator=v=>typeof v==='number'&&Number.isSafeInteger(v)&&v>=0;
const number:Validator=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
const bool:Validator=v=>typeof v==='boolean';
const nullable=(f:Validator):Validator=>v=>v===null||f(v);
const literal=(...values:unknown[]):Validator=>v=>values.includes(v);
const list=(f:Validator,max:number):Validator=>v=>Array.isArray(v)&&v.length<=max&&v.every(f);
const object=(fields:Record<string,Validator>):Validator=>v=>!!v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).length===Object.keys(fields).length&&Object.entries(fields).every(([k,f])=>Object.hasOwn(v,k)&&f((v as Record<string,unknown>)[k]));
const day:Validator=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v+'T00:00:00Z'))&&new Date(v+'T00:00:00Z').toISOString().slice(0,10)===v;
const str=text(100), small=integer;
const episode=object({date:day,severity:nullable(v=>integer(v)&&(v as number)<=10),duration:nullable(integer),trigger:str,notes:text(200),symptoms:list(str,10)});
const wellness=object({date:day,sleep_hours:nullable(number),stress:nullable(integer),hydration_ml:nullable(integer)});
const early=object({symptom:str,onset_at:text(40)});
const daily=object({date:day,revision:integer,status:literal('migraine','no_migraine','unknown')});
const profile=object({name:str,support:text(200),avoid:text(200),communication:text(200),environment:text(200)});
const records=object({episodes:list(episode,2),wellness:list(wellness,1),early_symptoms:list(early,1),daily_status:list(daily,1),support_profile:profile});
const insights=object({window_start:day,window_end:literal('2026-01-03'),timezone_name:literal('UTC'),data_status:text(40),headache_days:nullable(small),episode_count:nullable(small),average_severity:nullable(number),severity_count:small,average_duration_minutes:nullable(number),duration_count:small,wellness_days:small,daily:list(object({date:day,episodes:small,headache_reported:bool}),30),limitations:text(500)});
const freq=object({name:str,count:small});
const patterns=object({window_start:day,window_end:literal('2026-01-03'),timezone_name:literal('UTC'),days:literal(7,30,90),status:literal('insufficient_data','descriptive_records'),episode_count:small,headache_days:small,average_severity:nullable(number),severity_count:small,missing_severity:small,average_duration_minutes:nullable(number),duration_count:small,missing_duration:small,symptom_frequencies:list(freq,20),associated_factor_frequencies:list(freq,20),recorded_dates:list(object({date:day,episodes:small}),2),unrecorded_dates:small,timed_episodes:small,limitations:list(text(500),5)});
const counts=object({episodes:small,wellness:small,early_symptoms:small,daily_status:small,support_profiles:small});
const readiness=object({window_start:day,window_end:literal('2026-01-03'),timezone_name:literal('UTC'),fictional_record_counts:counts,recorded_episode_dates:small,unrecorded_episode_dates:small,missing_severity:small,missing_duration:small,missing_wellness_fields:object({sleep_hours:small,stress:small,hydration_ml:small}),available_categories:list(str,8),descriptive_summary_available:bool,timed_pattern_comparison_available:bool,model_development_ready:literal(false),limitations:list(text(500),5)});
export interface DemoRecords {episodes:{date:string;severity:number|null;duration:number|null;trigger:string;notes:string;symptoms:string[]}[];wellness:{date:string;sleep_hours:number|null;stress:number|null;hydration_ml:number|null}[];early_symptoms:{symptom:string;onset_at:string}[];daily_status:{date:string;revision:number;status:string}[];support_profile:{name:string;support:string;avoid:string;communication:string;environment:string}}
export interface DemoInsights {window_start:string;window_end:string;timezone_name:'UTC';data_status:string;headache_days:number|null;episode_count:number|null;average_severity:number|null;severity_count:number;average_duration_minutes:number|null;duration_count:number;wellness_days:number;daily:{date:string;episodes:number;headache_reported:boolean}[];limitations:string}
export interface DemoPatterns {window_start:string;window_end:string;timezone_name:'UTC';days:PatternWindow;status:string;episode_count:number;headache_days:number;average_severity:number|null;severity_count:number;missing_severity:number;average_duration_minutes:number|null;duration_count:number;missing_duration:number;symptom_frequencies:{name:string;count:number}[];associated_factor_frequencies:{name:string;count:number}[];recorded_dates:{date:string;episodes:number}[];unrecorded_dates:number;timed_episodes:number;limitations:string[]}
export interface DemoReadiness {window_start:string;window_end:string;timezone_name:'UTC';fictional_record_counts:Record<string,number>;recorded_episode_dates:number;unrecorded_episode_dates:number;missing_severity:number;missing_duration:number;missing_wellness_fields:Record<string,number>;available_categories:string[];descriptive_summary_available:boolean;timed_pattern_comparison_available:boolean;model_development_ready:false;limitations:string[]}
export class DemoApiError extends Error{constructor(public kind:'busy'|'cancelled'|'timeout'|'overload'|'network'|'invalid'|'unavailable'){super('Fictional demonstration is unavailable.')}}
const MAX_BYTES=8192,TIMEOUT_MS=5000;
let busy=false;
async function get<T>(url:string,valid:Validator,signal?:AbortSignal):Promise<T>{
 if(busy)throw new DemoApiError('busy');
 busy=true;const controller=new AbortController();let timedOut=false;
 const abort=()=>controller.abort();
 const timer=setTimeout(()=>{timedOut=true;controller.abort()},TIMEOUT_MS);
 try{
  if(signal?.aborted)throw new DemoApiError('cancelled');
  signal?.addEventListener('abort',abort,{once:true});
  const response=await fetch(url,{method:'GET',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:controller.signal});
  if(response.status===503)throw new DemoApiError('overload');
  if(!response.ok)throw new DemoApiError('unavailable');
  if(!/^application\/json(?:\s*;|$)/i.test(response.headers.get('content-type')||''))throw new DemoApiError('invalid');
  const advertised=response.headers.get('content-length');
  if(advertised&&(!/^\d+$/.test(advertised)||Number(advertised)>MAX_BYTES))throw new DemoApiError('invalid');
  if(!response.body)throw new DemoApiError('invalid');
  const reader=response.body.getReader();const chunks:Uint8Array[]=[];let length=0;
  while(true){const item=await reader.read();if(item.done)break;length+=item.value.byteLength;if(length>MAX_BYTES){void reader.cancel().catch(()=>{});throw new DemoApiError('invalid')}chunks.push(item.value)}
  const bytes=new Uint8Array(length);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length}
  let value:unknown;try{value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes))}catch{throw new DemoApiError('invalid')}
  if(!valid(value))throw new DemoApiError('invalid');
  return value as T;
 }catch(e){if(e instanceof DemoApiError)throw e;if(controller.signal.aborted)throw new DemoApiError(timedOut?'timeout':'cancelled');throw new DemoApiError('network')}
 finally{clearTimeout(timer);signal?.removeEventListener('abort',abort);busy=false}
}
export const readOnlyDemoApi={
 records:(signal?:AbortSignal)=>get<DemoRecords>('/api/demo/v1/records',records,signal),
 insights:(signal?:AbortSignal)=>get<DemoInsights>('/api/demo/v1/insights',insights,signal),
 patterns:(days:PatternWindow,signal?:AbortSignal)=>{if(![7,30,90].includes(days))return Promise.reject(new DemoApiError('invalid'));return get<DemoPatterns>('/api/demo/v1/patterns?days='+days,v=>patterns(v)&&(v as DemoPatterns).days===days&&(v as DemoPatterns).window_start===new Date(Date.UTC(2026,0,3)-(days-1)*86400000).toISOString().slice(0,10),signal)},
 readiness:(signal?:AbortSignal)=>get<DemoReadiness>('/api/demo/v1/readiness',readiness,signal),
 health:(signal?:AbortSignal)=>get<{status:'ok'}>('/api/health',object({status:literal('ok')}),signal),
 serviceReady:(signal?:AbortSignal)=>get<{status:'ready'}>('/api/ready',object({status:literal('ready')}),signal),
};
