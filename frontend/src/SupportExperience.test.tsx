// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import {act,cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {AttackMode} from './AttackMode';
import {SOSMessage} from './SOSMessage';
import {SupportCard} from './SupportCard';
import {SupportFeedbackPanel} from './SupportFeedbackPanel';
import {SupportPreferencesForm} from './SupportPreferencesForm';
import {DEFAULT_PREFERENCES} from './support';
import {api} from './api';

vi.mock('./api',()=>({api:vi.fn()}));
const contacts=[{id:1,name:'Synthetic Alex',phone:'+12025550100',relationship:'Friend'},{id:2,name:'Synthetic Sam',phone:'+12025550101',relationship:'Friend'}];
const profile={name:'Synthetic',support:'Quiet',avoid:'Noise',communication:'Text'};
const props=()=>({contacts,profile,loading:false,dataError:'',onRetry:vi.fn(),onExit:vi.fn(),onSetup:vi.fn(),onEdit:vi.fn(),onLog:vi.fn()});
beforeEach(()=>vi.mocked(api).mockResolvedValue(null));
afterEach(()=>{cleanup();vi.resetAllMocks();vi.unstubAllGlobals();vi.restoreAllMocks()});

it('identifies the contact and clears action feedback when the recipient changes',async()=>{
 render(<AttackMode {...props()}/>);
 const call=screen.getByRole('link',{name:'Call contact'});
 expect(call).toHaveAccessibleDescription(/Synthetic Alex.*12025550100/);
 call.addEventListener('click',event=>event.preventDefault());fireEvent.click(call);
 expect(screen.getByText('Dialer requested for Synthetic Alex. A call is not confirmed.')).toHaveAttribute('role','status');
 fireEvent.change(screen.getByLabelText('Trusted contact'),{target:{value:'2'}});
 expect(call).toHaveAccessibleDescription(/Synthetic Sam.*12025550101/);
 expect(screen.queryByText(/Dialer requested/)).not.toBeInTheDocument();
 await screen.findByText('No active session');
 expect(vi.mocked(api).mock.calls.every(([,method])=>!method||method==='GET')).toBe(true);
});

it('keeps the SOS text on close and reopen but clears location and discards the draft on exit',async()=>{
 const locate=vi.fn((success:PositionCallback)=>success({coords:{latitude:12.34,longitude:56.78,accuracy:50}} as GeolocationPosition));
 vi.stubGlobal('navigator',{userAgent:'Synthetic',maxTouchPoints:0,geolocation:{getCurrentPosition:locate}});
 const view=render(<AttackMode {...props()}/>);await screen.findByText('No active session');
 const sos=screen.getByRole('button',{name:'SOS / Get help'});fireEvent.click(sos);
 fireEvent.change(screen.getByLabelText('Help-request message'),{target:{value:'Synthetic draft'}});
 fireEvent.click(screen.getByText(/Optional one-time location/));fireEvent.click(screen.getByRole('checkbox'));
 fireEvent.click(screen.getByRole('button',{name:'Get my location once'}));
 expect((screen.getByLabelText('Prepared message to copy or send') as HTMLTextAreaElement).value).toContain('Location:');
 fireEvent.click(screen.getByRole('button',{name:'Close help request'}));expect(sos).toHaveFocus();
 fireEvent.click(sos);expect(screen.getByLabelText('Help-request message')).toHaveValue('Synthetic draft');
 expect(screen.getByRole('checkbox',{hidden:true})).not.toBeChecked();
 expect(screen.getByLabelText('Prepared message to copy or send')).toHaveValue('Synthetic draft');
 view.unmount();render(<AttackMode {...props()}/>);fireEvent.click(screen.getByRole('button',{name:'SOS / Get help'}));
 expect(screen.getByLabelText('Help-request message')).not.toHaveValue('Synthetic draft');
 expect(locate).toHaveBeenCalledOnce();
});

it('handles a synchronous device location failure without losing manual help',()=>{
 vi.stubGlobal('navigator',{userAgent:'Synthetic',maxTouchPoints:0,geolocation:{getCurrentPosition:()=>{throw new DOMException('Denied','SecurityError')}}});
 render(<SOSMessage contacts={contacts} contact={contacts[0]} onSelect={vi.fn()} initialMessage="Synthetic help" onClose={vi.fn()} onSetup={vi.fn()}/>);
 fireEvent.click(screen.getByText(/Optional one-time location/));fireEvent.click(screen.getByRole('checkbox'));
 fireEvent.click(screen.getByRole('button',{name:'Get my location once'}));
 expect(screen.getByText(/permission declined/)).toHaveAttribute('role','status');
 expect(screen.getByRole('button',{name:'Copy help message'})).toBeEnabled();
 expect(screen.getByRole('link',{name:'Open SMS composer'})).toHaveAccessibleDescription(/Synthetic Alex/);
});

it('does not issue a second location request while the first is pending',()=>{
 const locate=vi.fn();
 vi.stubGlobal('navigator',{userAgent:'Synthetic',maxTouchPoints:0,geolocation:{getCurrentPosition:locate}});
 render(<SOSMessage contacts={contacts} contact={contacts[0]} onSelect={vi.fn()} initialMessage="Synthetic help" onClose={vi.fn()} onSetup={vi.fn()}/>);
 fireEvent.click(screen.getByText(/Optional one-time location/));fireEvent.click(screen.getByRole('checkbox'));
 const button=screen.getByRole('button',{name:'Get my location once'});fireEvent.click(button);fireEvent.click(button);
 expect(locate).toHaveBeenCalledOnce();expect(button).toBeDisabled();
});

it('focuses sharing review, prevents duplicate share, and restores focus after cancellation',async()=>{
 let rejectShare!:(reason:Error)=>void;
 const share=vi.fn(()=>new Promise<void>((_,reject)=>{rejectShare=reject}));
 vi.stubGlobal('navigator',{share,clipboard:{writeText:vi.fn()}});
 render(<SupportCard profile={profile} preferences={DEFAULT_PREFERENCES}/>);
 const review=screen.getByRole('button',{name:'Review card for sharing'});fireEvent.click(review);
 expect(screen.getByLabelText('Card text to share')).toHaveFocus();expect(share).not.toHaveBeenCalled();
 const button=screen.getByRole('button',{name:'Open device share…'});fireEvent.click(button);fireEvent.click(button);
 expect(share).toHaveBeenCalledOnce();expect(button).toBeDisabled();
 await act(async()=>rejectShare(new DOMException('Canceled','AbortError')));
 expect(screen.getByText('Sharing canceled.')).toHaveAttribute('role','status');
 fireEvent.click(screen.getByRole('button',{name:'Close preview'}));expect(review).toHaveFocus();
});

it('focuses and selects the sharing preview when clipboard access fails',async()=>{
 vi.stubGlobal('navigator',{clipboard:{writeText:vi.fn(async()=>{throw new Error('Synthetic denied')})}});
 render(<SupportCard profile={profile} preferences={DEFAULT_PREFERENCES}/>);
 fireEvent.click(screen.getByRole('button',{name:'Review card for sharing'}));
 fireEvent.click(screen.getByRole('button',{name:'Copy card text'}));
 await screen.findByText(/Clipboard is unavailable/);
 const preview=screen.getByLabelText('Card text to share') as HTMLTextAreaElement;
 expect(preview).toHaveFocus();expect(preview.selectionStart).toBe(0);expect(preview.selectionEnd).toBe(preview.value.length);
});

it('prevents duplicate session and preference submissions while requests are pending',async()=>{
 let finishSession!:(value:unknown)=>void;
 vi.mocked(api).mockImplementation(async(path,method)=>path==='attack-sessions/start'&&method==='POST'?new Promise(resolve=>{finishSession=resolve}):null);
 const view=render(<AttackMode {...props()}/>);await screen.findByText('No active session');
 const start=screen.getByRole('button',{name:'Start attack session'});fireEvent.click(start);fireEvent.click(start);
 expect(vi.mocked(api).mock.calls.filter(([path])=>path==='attack-sessions/start')).toHaveLength(1);
 await act(async()=>finishSession({id:1,started_at:'2025-01-01T00:00:00Z',ended_at:null}));
 await screen.findByText(/Session active/);view.unmount();
 let finishPrefs!:(value:unknown)=>void;
 vi.mocked(api).mockImplementation(async()=>new Promise(resolve=>{finishPrefs=resolve}));
 render(<SupportPreferencesForm preferences={DEFAULT_PREFERENCES} contacts={contacts} onSaved={vi.fn()}/>);
 const form=screen.getByRole('button',{name:'Save support choices'}).closest('form')!;
 fireEvent.submit(form);fireEvent.submit(form);
 expect(vi.mocked(api).mock.calls.filter(([path])=>path==='support/preferences')).toHaveLength(1);
 await act(async()=>finishPrefs(DEFAULT_PREFERENCES));
 expect(await screen.findByText('Support choices saved. Nothing was shared.')).toBeVisible();
});

it('does not present failed feedback loading as an empty history',async()=>{
 vi.mocked(api).mockRejectedValue(new Error('Synthetic feedback unavailable'));
 render(<SupportFeedbackPanel sessions={[]}/>);
 expect(await screen.findByRole('alert')).toHaveTextContent('Synthetic feedback unavailable');
 expect(screen.queryByText('No feedback saved.')).not.toBeInTheDocument();
 expect(screen.getByRole('button',{name:'Retry feedback'})).toBeVisible();
});

it('prevents duplicate feedback submissions while a save is pending',async()=>{
 const ended={id:7,started_at:'2025-01-01T10:00:00Z',ended_at:'2025-01-01T11:00:00Z'};
 let finish!:(value:unknown)=>void;
 vi.mocked(api).mockImplementation(async(path,method)=>{
  if(path==='support/feedback'&&method==='POST')return new Promise(resolve=>{finish=resolve});
  return path==='attack-sessions'?[ended]:[];
 });
 render(<SupportFeedbackPanel sessions={[ended]} initialSessionId={7} initialAction="support_card"/>);
 const helpful=await screen.findByLabelText('Was this support action helpful?');
 fireEvent.change(helpful,{target:{value:'yes'}});
 const form=screen.getByRole('button',{name:'Save optional feedback'}).closest('form')!;
 fireEvent.submit(form);fireEvent.submit(form);
 expect(vi.mocked(api).mock.calls.filter(([path,method])=>path==='support/feedback'&&method==='POST')).toHaveLength(1);
 await act(async()=>finish({id:1}));
 expect(await screen.findByText('Feedback saved. You can delete it at any time.')).toBeVisible();
});
