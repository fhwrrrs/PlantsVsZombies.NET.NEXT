"""Single real natural-loss private fixture. Normal game plays with no defense
after a legitimate sunflower shovel; no seed, mower, wave, speed, or loss writes.
Actual native GameOverDialog Main Menu removes completed native normal save."""
from pathlib import Path
import os,sys,time,subprocess,tempfile,importlib.util,json,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_loss_host',SDK/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
sys.path.insert(0,str(ROOT/'tools/machine-control'));from client import Client
class Trace(Client):
 def __init__(self,*args,**kwargs):self.lines=[];super().__init__(*args,**kwargs)
 def _read(self):
  try:
   for line in self.process.stdout:
    if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
    elif line.startswith((b'RINGQA ',b'PVZ_PRIVATE_LOSS_REMOVAL')):self.lines.append(line.decode().strip());print(self.lines[-1],flush=True)
    elif b'error' in line.lower() or b'exception' in line.lower():print(line.decode('utf-8','replace').strip(),flush=True)
  finally:self._answers.put(None)
def wait(f,limit=60):
 end=time.monotonic()+limit
 while time.monotonic()<end:
  x=f()
  if x:return x
  time.sleep(.1)
 raise TimeoutError('native fixture wait')
def run(game,driver,dotnet,output,loss_wait_seconds="220"):
 loss_wait_seconds=int(loss_wait_seconds);assert 1<=loss_wait_seconds<=900
 game=Path(game).resolve();driver=Path(driver).resolve()
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
 with tempfile.TemporaryDirectory(prefix='pvz-private-loss-save-') as t:
  tmp=Path(t);root=tmp/'saves';exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'live.cpp'),'-o',str(exe)],check=True)
  args=[dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver)]
  c=Trace(args+[str(root)],cwd=game,version=2)
  proof={};outcome='start';events=[];stats=[];checks=[]
  try:
   wait(lambda:(root/'qa-profile-ready').exists())
   def record(e):
    if e['kind'] in ('menu-step','menu-started','menu-return-request','menu-returned','queued','ack'):events.append(e);print(e,flush=True)
   def phase(i):
    os.environ['QA_RING_PHASE']=str(i)
    result=h.run_live(c,exe,timeout=75,poll_interval=.005,max_frames=200,trace=record,preview_roster=i==1,select_cards=i==1,exact_sync=True,menu_start=13,menu_return=i==1,menu_wait=10 if i==1 else 0,deck_warning_wait=20 if i==1 else 0)
    stats.append(result)
    if i in (1,2):assert result['requests']==result['receipts']==1,result
    else:assert result['requests']==result['receipts']==0,result
    if i==1:assert result['menuReturn']=='main-menu'
   assert c.ask('avz-debug-loss-save-ring')['receipt'] is None
   phase(1)
   a=c.ask('avz-debug-save-ring','capture',0);assert a['ok'] and a['result']=='captured',a
   files=list(root.rglob('game1_13.dat'));assert len(files)==1;normal=files[0]
   original=normal.read_bytes();sha=hashlib.sha256(original).hexdigest().upper();assert sha==a['after']
   def restore(ticket,slot,digest):return c.ask('avz-debug-loss-save-ring','restore',ticket,slot,digest)
   without=restore(1,0,sha);assert not without['ok'] and without['error']=='private-loss-removal-receipt-unavailable';checks.append(without)
   phase(2)
   assert normal.read_bytes()==original
   # Let native simulation finish naturally; no commands that modify the Board.
   lastObserved=None
   def lost():
    nonlocal lastObserved
    state=c.ask('roundstate')
    marker=(state.get('round'),state.get('wave'),state.get('phase'),state.get('tick',0)//6000)
    if marker!=lastObserved:
     lastObserved=marker
     print('RINGQA natural progress '+json.dumps(state),flush=True)
     proof['lastProgress']=state
    if state.get('phase')=='chooser' and state.get('round',0)>0:raise RuntimeError('native completed round without loss')
    return state if state.get('phase')=='lost' and state.get('fightEnd')=='lost' else None
   loss=wait(lost,loss_wait_seconds);print('RINGQA native natural loss',loss,flush=True)
   assert normal.read_bytes()==original and c.ask('avz-debug-loss-save-ring')['receipt'] is None
   wait(lambda:any(x.startswith('RINGQA ACTUAL_LOSS_DIALOG ') for x in c.lines),45)
   dialog=json.loads(next(x for x in c.lines if x.startswith('RINGQA ACTUAL_LOSS_DIALOG ')).split(' ',2)[2]);assert dialog['dialog']==17 and dialog['result']=='Lost' and dialog['scene']=='ZombiesWon'
   assert normal.exists()
   token=root/'qa-loss-menu-choice';assert not token.exists();token.write_text('main')
   wait(lambda:(x if (x:=c.ask('menu','state'))['main'] and not x['board'] and not x['modal'] else None),20)
   status=c.ask('avz-debug-loss-save-ring');receipt=status['receipt'];assert receipt and receipt['before']==sha and receipt['after']=='missing' and not receipt['consumed'],status
   assert not normal.exists() and not normal.is_symlink()
   old=c.ask('avz-debug-save-ring','restore',0,sha,sha);assert not old['ok'] and old['error']=='private-save-ring-path-or-save-unavailable';checks.append(old)
   for result in (restore(2,0,sha),restore(1,4,sha),restore(1,0,'0'*64)):
    assert not result['ok'] and not normal.exists();checks.append(result)
   restored=restore(1,0,sha);assert restored['ok'] and restored['result']=='restored-after-native-loss' and restored['after']==sha and normal.read_bytes()==original,restored;checks.append(restored)
   again=restore(1,0,sha);assert not again['ok'] and again['error']=='private-loss-removal-receipt-unavailable' and normal.read_bytes()==original;checks.append(again)
   statusAfter=c.ask('avz-debug-loss-save-ring');assert statusAfter['receipt']['consumed'] and statusAfter['outcome']==restored,statusAfter
   phase(3)
   loaded=[json.loads(s.split(' ',3)[3]) for s in c.lines if s.startswith('RINGQA LOADED ')]
   assert len(loaded)==2 and loaded[0]==loaded[1] and any(p['type']==1 and p['row']==1 and p['col']==2 for p in loaded[1]['plants']),loaded
   ack=[e for e in events if e['kind']=='ack'];assert len(ack)==2 and [e['result'] for e in ack]==['planted','shoveled'],ack
   disabled_root=tmp/'disabled';d=Trace(args+[str(disabled_root),'--no-loss'],cwd=game,version=2)
   try:
    wait(lambda:(disabled_root/'qa-profile-ready').exists());dis=d.ask('avz-debug-loss-save-ring');assert not dis['ok'] and dis['error']=='private-loss-save-ring-disabled';checks.append(dis)
   finally:d.close();d.process.terminate();d.process.wait(15)
   proof=dict(normalSha=sha,normalBytes=len(original),loss=loss,dialog=dialog,receipt=receipt,statusAfter=statusAfter,checks=checks,stats=stats,events=events,loaded=loaded,ui=c.lines)
   outcome='private-native-loss-restore-pass';print('PRIVATE NATIVE LOSS RESTORE PASS',sha,flush=True)
  except BaseException as e:
   outcome=type(e).__name__+': '+str(e);print('RINGQA FAILURE',outcome,flush=True);raise
  finally:
   Path(output).write_text(json.dumps(dict(outcome=outcome,lossWaitSeconds=loss_wait_seconds,proof=proof,trace=c.lines,checks=checks,stats=stats,events=events),indent=2));c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
