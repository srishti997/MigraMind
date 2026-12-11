// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {ReadOnlyDemo} from './ReadOnlyDemo';
afterEach(()=>{cleanup();vi.unstubAllGlobals();vi.restoreAllMocks()});
it('uses only the same-origin read-only adapter during entry, navigation and exit',async()=>{
 const body={window_start:'2025-12-05',window_end:'2026-01-03',timezone_name:'UTC',data_status:'recorded_episodes',headache_days:1,episode_count:2,average_severity:2,severity_count:2,average_duration_minutes:60,duration_count:1,wellness_days:1,daily:[],limitations:'Fictional records only.'};
 const fetchMock=vi.fn().mockResolvedValue(new Response(JSON.stringify(body),{status:200,headers:{'content-type':'application/json'}}));vi.stubGlobal('fetch',fetchMock);
 const get=vi.spyOn(Storage.prototype,'getItem'),set=vi.spyOn(Storage.prototype,'setItem');
 render(<ReadOnlyDemo/>);fireEvent.click(screen.getByRole('button',{name:'Explore Demo'}));
 expect(await screen.findByText('From 2 rated entries')).toBeVisible();
 expect(fetchMock).toHaveBeenCalledTimes(1);expect(fetchMock).toHaveBeenCalledWith('/api/demo/v1/insights',expect.objectContaining({method:'GET',credentials:'omit'}));
 fireEvent.click(screen.getByRole('button',{name:'Attack Mode'}));await waitFor(()=>expect(screen.getByText(/No one has been contacted/)).toBeVisible());
 fireEvent.click(screen.getByRole('button',{name:'Exit Demo'}));expect(fetchMock).toHaveBeenCalledTimes(1);expect(get).not.toHaveBeenCalled();expect(set).not.toHaveBeenCalled();
});
