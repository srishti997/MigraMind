// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
import {Authentication} from './Authentication';
import {clearAuthentication} from './api';
import {AttackMode} from './AttackMode';
import {AIInsights} from './AIInsights';

vi.mock('./main',()=>({App:()=> <div>Fictional workspace</div>}));
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals();clearAuthentication()});

test('demo login is clearly labelled and personal registration is unavailable',async()=>{
 vi.spyOn(globalThis,'fetch').mockResolvedValue(new Response(JSON.stringify({user:null,csrf_token:'synthetic-token',demo_mode:true})));
 render(<Authentication/>);await screen.findByRole('button',{name:'Sign in'});
 expect(screen.getByRole('note')).toHaveTextContent('Do not enter real health information');
 expect(screen.getByLabelText('Email')).toHaveValue('demo@synthetic.example.test');
 expect(screen.getByLabelText('Email')).toHaveAttribute('readonly');
 expect(screen.queryByRole('button',{name:'Create a new account'})).toBeNull();
});

test('unattested backend cannot expose the fictional workspace',async()=>{
 vi.spyOn(globalThis,'fetch').mockResolvedValue(new Response(JSON.stringify({user:{id:1},csrf_token:'synthetic-token',demo_mode:false})));
 render(<Authentication/>);expect(await screen.findByRole('alert')).toHaveTextContent('Could not connect');
 expect(screen.queryByText('Fictional workspace')).toBeNull();
 expect(screen.queryByRole('button',{name:'Create a new account'})).toBeNull();
});

test('support does not automatically share location or contact anyone',async()=>{
 const locate=vi.fn(),share=vi.fn();vi.stubGlobal('navigator',{userAgent:'Synthetic',maxTouchPoints:0,geolocation:{getCurrentPosition:locate},share});
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,status:200,json:async()=>null})));
 render(<AttackMode contacts={[]} profile={{name:'Synthetic',support:'',avoid:'',communication:''}} loading={false} dataError='' onRetry={vi.fn()} onExit={vi.fn()} onSetup={vi.fn()} onEdit={vi.fn()} onLog={vi.fn()} demoMode/>);
 fireEvent.click(screen.getByRole('button',{name:'SOS / Get help'}));
 expect(locate).not.toHaveBeenCalled();expect(share).not.toHaveBeenCalled();
 expect(vi.mocked(fetch).mock.calls.every(([,options])=>!options||options.method==='GET')).toBe(true);
});

test('unvalidated forecasting is not presented as a medical prediction',async()=>{
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,status:200,json:async()=>({status:'insufficient_data',probability:null,clinically_validated:false})})));
 const view=render(<AIInsights/>);await screen.findByText('Insufficient verified data for forecasting.');
 expect(view.container.textContent).not.toMatch(/\d+\s*%/);
});
