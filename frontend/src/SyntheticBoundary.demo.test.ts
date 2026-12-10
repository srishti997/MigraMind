// @vitest-environment jsdom
import {afterEach,expect,test,vi} from 'vitest';
import {api,clearAuthentication} from './api';

afterEach(()=>{clearAuthentication();vi.restoreAllMocks()});

test.each([
 ['auth/register','POST'],['episodes','POST'],['episodes/1','PUT'],['episodes/1','DELETE'],
 ['wellness','POST'],['daily-checkins','POST'],['early-symptoms','POST'],
 ['contacts','POST'],['profile','PUT'],['support/preferences','PUT'],
 ['support/feedback','POST'],['attack-sessions/start','POST'],
 ['account','PUT'],['account','DELETE'],['account/consents','POST'],['account/consents/1','DELETE'],
])('synthetic build blocks %s %s before transmitting a body',async(path,method)=>{
 const fetcher=vi.spyOn(globalThis,'fetch');
 await expect(api(path,method,{notes:'fictional only'})).rejects.toThrow('read-only');
 expect(fetcher).not.toHaveBeenCalled();
});

test('synthetic build refuses a backend that does not attest demo mode',async()=>{
 vi.spyOn(globalThis,'fetch').mockResolvedValue(new Response(JSON.stringify({user:null,csrf_token:'synthetic-token',demo_mode:false})));
 await expect(api('auth/session')).rejects.toThrow('requires a synthetic backend');
});

test('synthetic build allows authenticated reads and explicit sign-in and sign-out',async()=>{
 const fetcher=vi.spyOn(globalThis,'fetch').mockResolvedValueOnce(new Response(JSON.stringify({user:null,csrf_token:'synthetic-csrf',demo_mode:true})))
  .mockResolvedValueOnce(new Response(JSON.stringify({user:{id:1},csrf_token:'next-csrf',demo_mode:true})))
  .mockResolvedValueOnce(new Response(JSON.stringify([{id:1}])))
  .mockResolvedValueOnce(new Response(null,{status:204}));
 await api('auth/session');await api('auth/login','POST',{email:'demo@synthetic.example.test',password:'fictional-password'});
 expect(await api('episodes')).toEqual([{id:1}]);await api('auth/logout','POST');
 expect(fetcher.mock.calls[2][1]).toMatchObject({credentials:'include',cache:'no-store',headers:{'X-CSRF-Token':'next-csrf'}});
 expect(fetcher).toHaveBeenCalledTimes(4);
});

test('explicit research export remains server-authorized and does not permit consent mutation',async()=>{
 const fetcher=vi.spyOn(globalThis,'fetch').mockResolvedValue(new Response(JSON.stringify({synthetic_demo:true})));
 await api('v1/research-export','POST',{confirmed:true});
 expect(fetcher).toHaveBeenCalledTimes(1);
 await expect(api('account/consents','POST',{confirmed:true})).rejects.toThrow('read-only');
 expect(fetcher).toHaveBeenCalledTimes(1);
});
