"""Private fixture: real save A, Continue, actual unsaved board mutation,
ordinary confirmation, cancel then confirmed no-save exit, unchanged normal A,
and real native Continue. No original external code or real player profile."""
from pathlib import Path
import os,sys,time,subprocess,tempfile,importlib.util,json,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_no_save_exit_host',SDK/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
sys.path.insert(0,str(ROOT/'tools/machine-control'));from client import Client
class Trace(Client):
 def __init__(self,*args,**kwargs):self.lines=[];super().__init__(*args,**kwargs)
 def _read(self):
  try:
   for line in self.process.stdout:
    if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
    elif line.startswith(b'RINGQA '):self.lines.append(line.decode().strip());print(self.lines[-1],flush=True)
    elif b'error' in line.lower() or b'exception' in line.lower():print(line.decode('utf-8','replace').strip(),flush=True)
  finally:self._answers.put(None)
def wait(f,limit=60):
 end=time.monotonic()+limit
 while time.monotonic()<end:
  x=f()
  if x:return x
  time.sleep(.05)
 raise TimeoutError('native fixture wait')
def run(game,driver,dotnet,output):
 game=Path(game).resolve();driver=Path(driver).resolve()
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
 with tempfile.TemporaryDirectory(prefix='pvz-private-no-save-exit-') as t:
  tmp=Path(t);root=tmp/'saves';exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'live.cpp'),'-o',str(exe)],check=True)
  args=[dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver)]
  c=Trace(args+[str(root)],cwd=game,version=2)
  proof={};outcome='start'
  try:
   wait(lambda:(root/'qa-profile-ready').exists());events=[];stats=[];checks=[]
   def record(e):
    if e['kind'] in ('menu-step','menu-started','menu-return-request','menu-returned','queued','ack'):events.append(e);print(e,flush=True)
   def phase(i):
    os.environ['QA_RING_PHASE']=str(i)
    result=h.run_live(c,exe,timeout=75,poll_interval=.005,max_frames=200,trace=record,preview_roster=i==1,select_cards=i==1,exact_sync=True,menu_start=13 if i!=4 else None,menu_return=i==1,menu_wait=10 if i==1 else 0,deck_warning_wait=20 if i==1 else 0)
    stats.append(result)
    if i in (1,2):assert result['requests']==result['receipts']==1,result
    else:assert result['requests']==result['receipts']==0,result
    if i==1:assert result['menuReturn']=='main-menu'
   assert c.ask('avz-debug-no-save-exit')['humanConfirmation']
   phase(1)
   a=c.ask('avz-debug-save-ring','capture',0);assert a['ok'] and a['result']=='captured',a
   files=list(root.rglob('game1_13.dat'));assert len(files)==1;normal=files[0]
   original=normal.read_bytes();sha=hashlib.sha256(original).hexdigest().upper();assert sha==a['after']
   def fileidentity():
    st=normal.stat();return dict(inode=st.st_ino,modifiedNs=st.st_mtime_ns,size=st.st_size)
   initialIdentity=fileidentity()
   def unchanged():assert normal.read_bytes()==original and fileidentity()==initialIdentity,(initialIdentity,fileidentity())
   def request(expected):return c.ask('avz-debug-no-save-exit','request',expected)
   menu_reject=request(sha);assert not menu_reject['ok'];checks.append(menu_reject);unchanged()
   phase(2);unchanged()
   bad=request('0'*64);assert not bad['ok'] and bad['error']=='private-no-save-exit-unbound-normal-hash';checks.append(bad);unchanged()
   no_fake=c.ask('avz-debug-no-save-exit','confirm',sha);assert not no_fake['ok'];checks.append(no_fake)
   def choice(decision):
    prior=sum(x.startswith('RINGQA NO_SAVE_PROMPT ') for x in c.lines)
    r=request(sha);assert r['ok'] and r['result']=='human-confirmation-required',r
    wait(lambda:sum(x.startswith('RINGQA NO_SAVE_PROMPT ') for x in c.lines)==prior+1)
    prompt=json.loads([x for x in c.lines if x.startswith('RINGQA NO_SAVE_PROMPT ')][-1].split(' ',2)[2]);assert prompt['dialog']==61 and prompt['paused'] and prompt['board'] and prompt['modalCount']==1 and 'WITHOUT saving' in prompt['mDialogLines']
    duplicate=request(sha);assert not duplicate['ok'];checks.append(duplicate)
    status=c.ask('avz-debug-no-save-exit');assert status['pending']==r['ticket']
    token=root/'qa-no-save-choice';assert not token.exists();token.write_text(decision)
    def receipt():
     q=c.ask('avz-debug-no-save-exit')
     return q.get('receipt') if q.get('pending') is None else None
    ack=wait(receipt,15);assert ack['ok'] and ack['ticket']==r['ticket'],ack
    unchanged();result=dict(request=r,prompt=prompt,uiChoice=decision,receipt=ack);checks.append(result);return ack
   cancelled=choice('cancel');assert cancelled['result']=='cancelled'
   rs=c.ask('menu','state');assert rs['board'] and not rs['modal'],rs
   phase(4);unchanged() # true current live Board remains altered, cancel was not rollback
   discarded=choice('discard');assert discarded['result']=='left-without-saving' and discarded['before']==discarded['after']==sha and discarded['boardAbsent']
   rs=wait(lambda:(x if (x:=c.ask('menu','state'))['main'] and not x['board'] and not x['modal'] else None),12)
   phase(3);unchanged()
   loaded=[json.loads(s.split(' ',3)[3]) for s in c.lines if s.startswith('RINGQA LOADED ')]
   assert len(loaded)==2 and loaded[0]==loaded[1] and any(p['type']==1 and p['row']==1 and p['col']==2 for p in loaded[1]['plants']),loaded
   ack=[e for e in events if e['kind']=='ack'];assert len(ack)==2 and [e['result'] for e in ack]==['planted','shoveled'],ack
   disabled_root=tmp/'disabled';d=Trace(args+[str(disabled_root),'--no-nosave'],cwd=game,version=2)
   try:
    wait(lambda:(disabled_root/'qa-profile-ready').exists());dis=d.ask('avz-debug-no-save-exit');assert not dis['ok'] and dis['error']=='private-no-save-exit-disabled';checks.append(dis)
   finally:d.close();d.process.terminate();d.process.wait(15)
   proof=dict(normalSha=sha,normalBytes=len(original),normalIdentityBefore=initialIdentity,normalIdentityAfter=fileidentity(),checks=checks,stats=stats,events=events,loaded=loaded,ui=c.lines)
   outcome='private-no-save-native-pass';print('PRIVATE NO-SAVE NATIVE PASS',sha,flush=True)
  finally:
   Path(output).write_text(json.dumps(dict(outcome=outcome,proof=proof,trace=c.lines),indent=2));c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
