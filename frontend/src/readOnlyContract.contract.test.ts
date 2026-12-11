import {expect,it,vi} from 'vitest';
import {readOnlyDemoApi} from './readOnlyDemoApi';

declare const process: {env: Record<string,string|undefined>};

it('validates actual offline synthetic ASGI responses for every supported read',async()=>{
 const raw=process.env.READ_ONLY_CONTRACT;
 if(!raw)throw new Error('Synthetic ASGI contract input required');
 const responses=JSON.parse(raw) as Record<string,unknown>;
 const seen:string[]=[];
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>{
  if(!Object.hasOwn(responses,url))throw new Error('Unexpected contract path');
  seen.push(url);return new Response(JSON.stringify(responses[url]),{status:200,headers:{'content-type':'application/json'}});
 }));
 try{
  const records=await readOnlyDemoApi.records();const insights=await readOnlyDemoApi.insights();
  expect(records.episodes).toHaveLength(2);expect(records.episodes[1].severity).toBe(0);expect(records.episodes[1].duration).toBeNull();
  expect(insights.episode_count).toBe(2);expect(insights.headache_days).toBe(1);expect(insights.average_severity).toBe(2);expect(insights.average_duration_minutes).toBe(60);
  for(const days of [7,30,90] as const){const patterns=await readOnlyDemoApi.patterns(days);expect(patterns.days).toBe(days);expect(patterns.episode_count).toBe(2);expect(patterns.missing_duration).toBe(1)}
  const readiness=await readOnlyDemoApi.readiness();expect(readiness.fictional_record_counts.episodes).toBe(2);expect(readiness.model_development_ready).toBe(false);
  expect(await readOnlyDemoApi.health()).toEqual({status:'ok'});expect(await readOnlyDemoApi.serviceReady()).toEqual({status:'ready'});
  expect(seen).toHaveLength(8);
 }finally{vi.unstubAllGlobals()}
});
