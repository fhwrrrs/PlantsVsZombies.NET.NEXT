"""Native automatic round-save capture test; no external scripts, no RNG/clock writes.
One initial mature QA formation, then actual native menu/chooser, natural game.
Original save callback equivalence not claimed. On any loss/rejection, retain result.
"""
from pathlib import Path
import os,sys,tempfile,threading,json,time,subprocess,importlib.util,hashlib,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'tools/machine-control'),str(ROOT/'tools/avz-next')]
from client import Client
import host as policy
spec=importlib.util.spec_from_file_location('natural_capture_host',ROOT/'tools/avz-next/v2rt/host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
class Trace(Client):
 def __init__(self,*a,**kw):self.lines=[];super().__init__(*a,**kw)
 def _read(self):
  try:
   for line in self.process.stdout:
    if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
    elif line.startswith((b'RINGQA ',b'PVZ_PRIVATE_NATURAL_SAVE')) or b'error' in line.lower() or b'exception' in line.lower():
     s=line.decode('utf-8','replace').strip();self.lines.append(s);print(s,flush=True)
  finally:self._answers.put(None)
def run(game,driver,dotnet,output,count):
 count=int(count);assert 1<=count<=5;game=Path(game).resolve();driver=Path(driver).resolve()
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
 with tempfile.TemporaryDirectory(prefix='pvz-natural-save-capture-') as t:
  root=Path(t)/'saves'
  c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(root)],cwd=game,version=2)
  rows=[];result='not-started';metadata=[];restoreProof={}
  try:
   end=time.monotonic()+1800
   while not (root/'qa-profile-ready').exists():
    if time.monotonic()>end or c.process.poll()!=None:raise RuntimeError('native profile startup failure')
    time.sleep(.1)
   info=c.ask('avz-debug-save-ring');assert info['ok'] and info['naturalRoundCapture'],info
   h._start_native_menu(c.ask,13,min(end,time.monotonic()+45),lambda x:print(x,flush=True))
   for i in range(count):
    deadline=min(end,time.monotonic()+90)
    while True:
     d=c.ask('deckstate')
     if d.get('ok') and d.get('ready'):break
     if time.monotonic()>deadline:raise TimeoutError('native chooser')
     time.sleep(.1)
    before=c.ask('roundstate');metadata.append(before);print('RINGQA actual chooser metadata',before,flush=True)
    assert before['round']==i,before
    policy._prepare_deck(c,deadline,(1,0,2,3,4,7,16,17,18,23),d)
    for j in range(20):
     # Existing native deck start uses actual UI and can reject the final animation.
     r=c.ask('deckstart')
     if r.get('ok'):break
     if r.get('error')!='deck-not-ready':raise RuntimeError(r)
     time.sleep(.15)
    assert r.get('ok') and r.get('result')=='deck-started',r
    print('RINGQA native deck started',i,flush=True)
    while time.monotonic()<end:
     if any(x.startswith('PVZ_PRIVATE_NATURAL_SAVE_REJECTED') for x in c.lines):raise RuntimeError('native natural capture rejected')
     rs=c.ask('roundstate')
     if rs.get('fightEnd')=='lost' or rs.get('scene')=='ZombiesWon':raise RuntimeError('native natural loss')
     # Wait through normal end transition into real next-round chooser.
     if rs.get('phase')=='chooser' and rs.get('round')==i+1:
      lines=[x for x in c.lines if x.startswith('PVZ_PRIVATE_NATURAL_SAVE ')]
      assert len(lines)==i+1,lines
      row=dict(x.split('=',1) for x in lines[-1].split()[1:])
      assert int(row['sequence'])==i+1 and int(row['slot'])==i and int(row['round'])==i and row['countdown']=='1',row
      assert int(row['wave'])==int(row['waves']),row
      normal=list(root.rglob('game1_13.dat'));assert len(normal)==1,normal
      actual=hashlib.sha256(normal[0].read_bytes()).hexdigest().upper()
      assert actual==row['sha'],(actual,row)
      assert before['boardSession']==rs['boardSession'],(before,rs)
      rows.append(dict(capture=row,nextChooser=rs,observedNormalSha=actual))
      checkpoint=Path(str(output)+'.checkpoint.tmp')
      checkpoint.write_text(json.dumps(dict(result='in-progress',requestedRounds=count,completedCaptures=rows,chooserMetadata=metadata,trace=c.lines,originalEquivalent=False),indent=2))
      checkpoint.replace(Path(str(output)+'.checkpoint.json'))
      print('RINGQA checkpoint verified',rows[-1],flush=True);break
     if c.process.poll()!=None:raise RuntimeError('native process ended')
     time.sleep(.25)
    else:raise TimeoutError('natural stage deadline')
   assert len(rows)==count
   # Once the native next chooser is reached, play the real next round, then
   # request the actual native Save+Leave confirmation. Fixture clicks it.
   deadline=min(end,time.monotonic()+90)
   while True:
    d=c.ask('deckstate')
    if d.get('ok') and d.get('ready'):break
    if time.monotonic()>deadline:raise TimeoutError('next chooser')
    time.sleep(.1)
   policy._prepare_deck(c,deadline,(1,0,2,3,4,7,16,17,18,23),d)
   r=c.ask('deckstart');assert r.get('ok'),r
   while True:
    rs=c.ask('roundstate')
    if rs.get('active') and rs.get('round')==count:break
    if time.monotonic()>deadline:raise TimeoutError('playing next native round')
    time.sleep(.05)
   resultMenu=h._return_native_menu(c.ask,deadline,25,lambda r:print(r,flush=True))
   assert resultMenu=='main-menu',resultMenu
   normal=list(root.rglob('game1_13.dat'));assert len(normal)==1
   before=hashlib.sha256(normal[0].read_bytes()).hexdigest().upper()
   oldest=rows[0]['capture']['sha'];assert before!=oldest
   ringInfo=c.ask('avz-debug-save-ring');assert ringInfo['naturalSequence']==count and ringInfo['naturalRoundCapture']
   blocked=c.ask('avz-debug-save-ring','capture',0);assert not blocked['ok'] and blocked['error']=='private-natural-save-ring-manual-capture-disabled'
   stale=c.ask('avz-debug-save-ring','restore',0,oldest,'0'*64);assert not stale['ok'] and stale['after']==before
   restored=c.ask('avz-debug-save-ring','restore',0,oldest,before);assert restored['result']=='restored' and restored['after']==oldest and restored['before']==before
   assert hashlib.sha256(normal[0].read_bytes()).hexdigest().upper()==oldest
   restoreProof.update(before=before,oldest=oldest,blocked=blocked,stale=stale,restored=restored)
   h._start_native_menu(c.ask,13,min(end,time.monotonic()+45),lambda x:print(x,flush=True))
   deadline=min(end,time.monotonic()+45)
   while time.monotonic()<deadline:
    rs=c.ask('roundstate')
    lines=[x for x in c.lines if x.startswith('RINGQA LOADED ')]
    if lines and rs.get('phase')=='chooser':
     observed=json.loads(lines[-1].split(' ',3)[3])
     restoreProof.update(loadedPreview=observed,nextChooser=rs)
     assert observed['round']==0 and observed['wave']==int(rows[0]['capture']['wave']) and observed['tick']==int(rows[0]['capture']['tick']),restoreProof
     assert rs['round']==1 and rs['wave']==0 and rs['boardSession']!=rows[0]['nextChooser']['boardSession'],restoreProof
     break
    time.sleep(.1)
   else:raise TimeoutError('restored native next chooser')
   print('RINGQA actual natural capture restore proof',restoreProof,flush=True)
   result='natural-capture-restore-pass'
  except BaseException as e:
   result=type(e).__name__+': '+str(e);print('RINGQA FAILURE',result,flush=True);raise
  finally:
   Path(output).write_text(json.dumps(dict(result=result,requestedRounds=count,completedCaptures=rows,chooserMetadata=metadata,trace=c.lines,originalEquivalent=False,restoreProof=restoreProof),indent=2))
   c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
