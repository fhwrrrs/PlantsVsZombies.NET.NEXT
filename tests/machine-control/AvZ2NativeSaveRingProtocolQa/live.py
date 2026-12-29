"""Actual isolated native normal BoardSaveStore capture/restore and real menu Continue.
No original external scripts, no ordinary/real user archive, no raw file path command.
This two-save feasibility test does not prove five-round or RNG equivalence.
"""
from pathlib import Path
import os,sys,time,subprocess,tempfile,importlib.util,json,threading
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('native_save_ring_host',SDK/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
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
 with tempfile.TemporaryDirectory(prefix='pvz-native-save-ring-') as t:
  tmp=Path(t);root=tmp/'saves';exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'live.cpp'),'-o',str(exe)],check=True)
  c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(root)],cwd=game,version=2)
  try:
   wait(lambda:(root/'qa-profile-ready').exists());events=[];stats=[];ring=[]
   def record(e):
    if e['kind']=='menu-started':
     denied=c.ask('avz-debug-save-ring','capture 4');assert not denied['ok'] and denied['error']=='private-save-ring-requires-idle-main-menu';ring.append(denied)
    if e['kind'] in ('menu-step','menu-started','menu-return-request','menu-returned','queued','ack'):events.append(e);print(e,flush=True)
   def phase(i):
    os.environ['QA_RING_PHASE']=str(i)
    result=h.run_live(c,exe,timeout=75,poll_interval=.005,max_frames=200,trace=record,preview_roster=i==1,select_cards=i==1,exact_sync=True,menu_start=13,menu_return=i<3,menu_wait=10 if i<3 else 0,deck_warning_wait=20 if i==1 else 0)
    stats.append(result)
    if i<3:assert result['requests']==result['receipts']==1 and result['menuReturn']=='main-menu',result
    else:assert result['requests']==result['receipts']==0,result
   def command(s):
    state=c.ask('menu','state');assert state['main'] and not state['board'] and not state['modal'],state
    result=c.ask('avz-debug-save-ring',s);ring.append(result);return result
   assert c.ask('avz-debug-save-ring')['slots']==5
   empty=command('capture 0');assert not empty['ok'] and empty['error']=='private-save-ring-path-or-save-unavailable'
   for invalid in ['capture -1','capture 5','capture 0 /tmp/a','restore 0 BAD BAD']:
    result=command(invalid);assert not result['ok'] and result['error']=='invalid-private-save-ring-command'
   phase(1);a=command('capture 0');assert a['result']=='captured' and a['after']==a['before']
   # Deliberately replace only this disposable QA normal file while idle.
   # Ensure reject cannot write to the link target or consume over-capacity.
   paths=list(root.rglob("game1_13.dat"));assert len(paths)==1
   normal=paths[0];backup=normal.with_name("qa-only-native-backup.dat")
   import hashlib
   original=normal.read_bytes();assert hashlib.sha256(original).hexdigest().upper()==a['after']
   normal.rename(backup)
   try:
    normal.symlink_to(backup)
    linked=command('capture 4');assert not linked['ok'] and linked['error']=='private-save-ring-path-or-save-unavailable' and backup.read_bytes()==original
    normal.unlink()
    with normal.open('xb') as out:out.truncate(4*1024*1024+1)
    over=command('capture 4');assert not over['ok'] and over['error']=='private-save-ring-capacity' and backup.read_bytes()==original
   finally:
    if normal.exists() or normal.is_symlink():normal.unlink()
    backup.rename(normal)

   phase(2);b=command('capture 1');assert b['result']=='captured' and b['after']!=a['after']
   miss=command('restore 4 '+a['after']+' '+b['after']);assert miss['error']=='missing-slot' and miss['after']==b['after']
   bad=command('restore 0 '+'0'*64+' '+b['after']);assert bad['error']=='hash-or-identity-mismatch' and bad['after']==b['after']
   stale=command('restore 0 '+a['after']+' '+'0'*64);assert stale['error']=='hash-or-identity-mismatch' and stale['after']==b['after']
   restore=command('restore 0 '+a['after']+' '+b['after']);assert restore['result']=='restored' and restore['before']==b['after'] and restore['after']==a['after']
   phase(3)
   wait(lambda:len([s for s in c.lines if s.startswith('RINGQA ACTIVE')])==3)
   loaded=[json.loads(s.split(' ',3)[3]) for s in c.lines if s.startswith('RINGQA LOADED ')]
   assert len(loaded)==2 and loaded[0]==loaded[1],loaded
   assert any(p['type']==1 and p['row']==1 and p['col']==2 for p in loaded[1]['plants']),loaded
   ack=[e for e in events if e['kind']=='ack'];assert len(ack)==2 and [e['result'] for e in ack]==['planted','shoveled']
   disabled_root=tmp/'disabled-saves'
   d=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(disabled_root),'--no-ring'],cwd=game,version=2)
   try:
    wait(lambda:(disabled_root/'qa-profile-ready').exists())
    disabled=d.ask('avz-debug-save-ring');assert not disabled['ok'] and disabled['error']=='private-save-ring-disabled';ring.append(disabled)
   finally:d.close();d.process.terminate();d.process.wait(15)
   proof=dict(scope='two real same-round normal menu saves (not five rounds or full RNG)',stats=stats,ring=ring,nativeContinueLoaded=loaded,events=events)
   Path(output).write_text(json.dumps(proof,indent=2));print('NATIVE SAVE RING FEASIBILITY PASS',stats,ring,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
