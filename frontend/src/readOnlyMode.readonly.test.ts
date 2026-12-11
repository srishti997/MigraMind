import {expect,it,vi} from 'vitest';
import {api} from './api';
import {readOnlyDemoMode} from './readOnlyDemoMode';
it('blocks every legacy authentication and mutation call without network access',async()=>{const fetchMock=vi.fn();vi.stubGlobal('fetch',fetchMock);expect(readOnlyDemoMode).toBe(true);for(const path of ['auth/login','auth/register','auth/logout','auth/session','auth/activity','account','episodes','v1/research-export'])await expect(api(path,'POST',{})).rejects.toThrow('unavailable');await expect(api('episodes')).rejects.toThrow('unavailable');expect(fetchMock).not.toHaveBeenCalled();vi.unstubAllGlobals()});
