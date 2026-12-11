import {afterEach,describe,expect,it,vi} from 'vitest';
import {applicationMode} from './portfolioConfig';
import {DemoApiError,readOnlyDemoApi} from './readOnlyDemoApi';

afterEach(()=>{vi.unstubAllGlobals();vi.useRealTimers()});
describe('mode isolation',()=>{
 it('requires explicit non-conflicting activation',()=>{
  expect(applicationMode({})).toBe('personal');
  expect(applicationMode({VITE_DATA_MODE:'synthetic'})).toBe('synthetic');
  expect(applicationMode({VITE_PORTFOLIO_MODE:'true'})).toBe('portfolio');
  expect(applicationMode({VITE_READ_ONLY_DEMO_MODE:'true'})).toBe('read-only-demo');
  for(const value of [{VITE_READ_ONLY_DEMO_MODE:'false'},{VITE_READ_ONLY_DEMO_MODE:'true',VITE_PORTFOLIO_MODE:'true'},{VITE_READ_ONLY_DEMO_MODE:'true',VITE_DATA_MODE:'synthetic'},{VITE_READ_ONLY_DEMO_MODE:'true',VITE_API_URL:'https://outside.invalid'},{VITE_READ_ONLY_DEMO_MODE:'true',MIGRAMIND_API_PROXY:'x'}])expect(()=>applicationMode(value)).toThrow();
 });
});
const fixture={episodes:[{date:'2026-01-02',severity:0,duration:null,trigger:'Unknown',notes:'Fictional example',symptoms:['Fatigue']}],wellness:[{date:'2026-01-02',sleep_hours:0,stress:null,hydration_ml:0}],early_symptoms:[],daily_status:[],support_profile:{name:'Fictional',support:'Quiet',avoid:'Lights',communication:'Ask',environment:'Quiet'}};
const response=(data:unknown)=>new Response(JSON.stringify(data),{status:200,headers:{'Content-Type':'application/json'}});
it('requests only the fixed relative endpoint without credentials and preserves zero and null',async()=>{
 const fetchMock=vi.fn().mockResolvedValue(response(fixture));vi.stubGlobal('fetch',fetchMock);
 const result=await readOnlyDemoApi.records();expect(result.episodes[0].severity).toBe(0);expect(result.episodes[0].duration).toBeNull();expect(result.wellness[0].sleep_hours).toBe(0);
 expect(fetchMock).toHaveBeenCalledOnce();const [url,options]=fetchMock.mock.calls[0];expect(url).toBe('/api/demo/v1/records');expect(options).toMatchObject({method:'GET',credentials:'omit',redirect:'error'});expect(options.headers).toBeUndefined();expect(options.body).toBeUndefined();
});
it('refuses malformed, unexpected, invalid JSON and oversized responses',async()=>{
 const fake=vi.fn().mockResolvedValueOnce(response({...fixture,owner_id:1})).mockResolvedValueOnce(new Response('{',{headers:{'Content-Type':'application/json'}})).mockResolvedValueOnce(new Response('x'.repeat(8193),{headers:{'Content-Type':'application/json'}}));vi.stubGlobal('fetch',fake);
 for(let i=0;i<3;i++)await expect(readOnlyDemoApi.records()).rejects.toMatchObject({kind:'invalid'});
});
it('refuses invalid pattern windows without making a request',async()=>{const fake=vi.fn();vi.stubGlobal('fetch',fake);await expect(readOnlyDemoApi.patterns(8 as 7)).rejects.toMatchObject({kind:'invalid'});expect(fake).not.toHaveBeenCalled()});
it('uses generic errors for overload, network and cancelled requests',async()=>{
 const fake=vi.fn().mockResolvedValueOnce(new Response('secret',{status:503})).mockRejectedValueOnce(new Error('private'));
 vi.stubGlobal('fetch',fake);await expect(readOnlyDemoApi.health()).rejects.toMatchObject({kind:'overload'});await expect(readOnlyDemoApi.health()).rejects.toMatchObject({kind:'network'});
 const controller=new AbortController();controller.abort();await expect(readOnlyDemoApi.health(controller.signal)).rejects.toMatchObject({kind:'cancelled'});expect(fake).toHaveBeenCalledTimes(2);
});
it('bounds active work and times out without retries',async()=>{
 vi.useFakeTimers();const fake=vi.fn((_url:string,opts:RequestInit)=>new Promise((_resolve,reject)=>opts.signal?.addEventListener('abort',()=>reject(new Error('aborted')))));
 vi.stubGlobal('fetch',fake);const pending=readOnlyDemoApi.health();const assertion=expect(pending).rejects.toMatchObject({kind:'timeout'});await expect(readOnlyDemoApi.health()).rejects.toMatchObject({kind:'busy'});await vi.advanceTimersByTimeAsync(5000);await assertion;expect(fake).toHaveBeenCalledOnce();
});
it('exposes only six read operations',()=>expect(Object.keys(readOnlyDemoApi).sort()).toEqual(['health','insights','patterns','readiness','records','serviceReady']));

it('requests each supported pattern window using its exact bounded query',async()=>{
 const pattern={window_start:'2025-12-28',window_end:'2026-01-03',timezone_name:'UTC',days:7,status:'insufficient_data',episode_count:2,headache_days:1,average_severity:2,severity_count:2,missing_severity:0,average_duration_minutes:60,duration_count:1,missing_duration:1,symptom_frequencies:[],associated_factor_frequencies:[],recorded_dates:[{date:'2026-01-02',episodes:2}],unrecorded_dates:6,timed_episodes:0,limitations:[]};
 const fake=vi.fn((url:string)=>Promise.resolve(response({...pattern,days:Number(url.split('=')[1]),window_start:new Date(Date.UTC(2026,0,3)-(Number(url.split('=')[1])-1)*86400000).toISOString().slice(0,10)})));vi.stubGlobal('fetch',fake);
 for(const days of [7,30,90] as const){const result=await readOnlyDemoApi.patterns(days);expect(result.days).toBe(days);expect(fake).toHaveBeenLastCalledWith('/api/demo/v1/patterns?days='+days,expect.objectContaining({method:'GET',credentials:'omit'}))}
});
it('rejects a readiness failure without exposing its body',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response('internal secret',{status:503})));try{await readOnlyDemoApi.serviceReady();throw new Error('unexpected')}catch(e){expect(e).toBeInstanceOf(DemoApiError);expect(String(e)).not.toContain('secret')}});
