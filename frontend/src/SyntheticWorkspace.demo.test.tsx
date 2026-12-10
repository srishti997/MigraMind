// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import {afterEach,beforeEach,expect,test,vi} from 'vitest';
import {cleanup,fireEvent,render,screen,within} from '@testing-library/react';
import {App} from './main';
import {api} from './api';
import {DEFAULT_PREFERENCES} from './support';

vi.mock('./api',()=>({api:vi.fn()}));
beforeEach(()=>{localStorage.clear();vi.mocked(api).mockImplementation(async path=>{
 if(path==='profile')return {name:'Synthetic',support:'Quiet',avoid:'',communication:''};
 if(path==='support/preferences')return DEFAULT_PREFERENCES;
 if(path.startsWith('insights?')||path.startsWith('pattern-insights?'))return null;
 return [];
})});
afterEach(()=>{cleanup();vi.resetAllMocks()});

test('synthetic workspace permits navigation and calendar but blocks episode creation',async()=>{
 render(<App demoMode/>);await screen.findByText('Synthetic demonstration');
 fireEvent.click(screen.getByRole('button',{name:'Show example calendar'}));
 expect(screen.getByRole('heading',{name:'Calendar'})).toBeVisible();
 fireEvent.click(screen.getByRole('button',{name:'Add episode'}));
 expect(screen.getByRole('status')).toHaveTextContent('read-only');
 expect(screen.queryByRole('dialog')).toBeNull();
 expect(vi.mocked(api).mock.calls.every(([,method])=>!method||method==='GET')).toBe(true);
});

test('synthetic caregiver preferences are visible but disabled',async()=>{
 render(<App demoMode/>);await screen.findByText('Synthetic demonstration');
 fireEvent.click(within(screen.getByRole('navigation',{name:'Main navigation'})).getByRole('button',{name:'Caregiver profile'}));
 expect(await screen.findByLabelText('What helps me feel supported')).toBeDisabled();
 expect(screen.getByRole('button',{name:'Save my preferences'})).toBeDisabled();
 expect(screen.getByRole('button',{name:'Save support choices'})).toBeDisabled();
});
