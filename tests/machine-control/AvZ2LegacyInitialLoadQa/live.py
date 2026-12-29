"""Private initial normal load receipt from actual native menu Save/Continue.
No third-party scripts or history file writes. A same-round Save A is only
load-observation evidence, not a genuine original BeforeScript boundary.
"""
from pathlib import Path
import os,sys,time,subprocess,tempfile,importlib.util,json,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('native_initial_host',SDK/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
sys.path.insert(0,str(ROOT/'tools/machine-control'));from client import Client
class Trace(Client):
 def __init__(self,*a,**k):self.lines=[];super().__init__(*a,**k)
 def _read(self):
  try:
   for line in self.process.stdout:
    if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
    elif line.startswith((b'RINGQA ',b'PVZ_PRIVATE_LEGACY_INITIAL')) or b'error' in line.lower() or b'exception' in line.lower():
     self.lines.append(line.decode('utf-8','replace').strip());print(self.lines[-1],flush=True)
  finally:self._answers.put(None)
def wait(f,limit=60):
 end=time.monotonic()+limit
 while time.monotonic()<end:
  x=f()
  if x:return x
  time.sleep(.035)
 raise TimeoutError('native fixture wait')
def run(game,driver,dotnet,output,mode):
 game=Path(game).resolve();driver=Path(driver).resolve();assert mode in ('enabled','disabled')
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
 with tempfile.TemporaryDirectory(prefix='pvz-legacy-initial-load-') as t:
  root=Path(t)/'saves';exe=Path(t)/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(ROOT/'tests/machine-control/AvZ2NativeSaveRingQa/live.cpp'),'-o',str(exe)],check=True)
  c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(root),mode],cwd=game,version=2)
  evidence=dict(mode=mode,result='in-progress',events=[])
  def record(e):
   if e['kind'] in ('menu-step','menu-started','menu-return-request','menu-returned','queued','ack'):
    evidence['events'].append(e);print(e,flush=True)
  def info():return c.ask('avz-debug-legacy-initial-load')
  def reject(*args,expected):
   r=c.ask('avz-debug-legacy-initial-load',*args);assert r.get('ok') is False and r.get('error')==expected,r;return r
  def file():
   rows=list(root.rglob('game1_13.dat'));assert len(rows)==1,rows;return rows[0]
  def sha():return hashlib.sha256(file().read_bytes()).hexdigest().upper()
  try:
   wait(lambda:(root/'qa-profile-ready').exists());initial=info();evidence['initial']=initial
   if mode=='enabled':
    assert initial['state']=='waiting-normal-load',initial
    evidence['early']=reject('take',1,'A'*64,expected='private-legacy-initial-receipt-unavailable')
   else:assert initial=={'ok':False,'error':'private-legacy-initial-disabled'},initial
   os.environ['QA_RING_PHASE']='1'
   result=h.run_live(c,exe,timeout=75,poll_interval=.005,max_frames=200,trace=record,preview_roster=True,select_cards=True,exact_sync=True,menu_start=13,menu_return=True,menu_wait=20,deck_warning_wait=20)
   evidence['firstSave']=result;assert result['requests']==result['receipts']==1 and result['menuReturn']=='main-menu',result
   hashA=sha();size=file().stat().st_size;evidence['shaA']=hashA;evidence['sizeA']=size
   noLoad=info();evidence['afterSaveInfo']=noLoad
   if mode=='enabled':assert noLoad['state']=='waiting-normal-load',noLoad
   # Enter same actual native mode from main menu: native Continue dialog is
   # handled via real fixture click. Do not instantiate another worker yet.
   h._start_native_menu(c.ask,13,time.monotonic()+45,record)
   active=wait(lambda:(lambda r:r if r.get('active') else None)(c.ask('roundstate')),45);evidence['active']=active
   rows=[json.loads(x.split(' ',3)[3]) for x in c.lines if x.startswith('RINGQA LOADED ')]
   assert len(rows)==1 and any(p['type']==1 and p['row']==1 and p['col']==2 for p in rows[0]['plants']),rows
   evidence['loadedPreview']=rows[0]
   if mode=='enabled':
    ready=info();evidence['ready']=ready;assert ready['state']=='ready' and ready['sha']==hashA,ready
    evidence['wrongSession']=reject('take',ready['boardSession']+1,hashA,expected='private-legacy-initial-receipt-identity')
    evidence['wrongSha']=reject('take',ready['boardSession'],'A'*64,expected='private-legacy-initial-receipt-identity')
    receipt=c.ask('avz-debug-legacy-initial-load','take',ready['boardSession'],hashA);evidence['receipt']=receipt
    assert receipt['ok'] and receipt['result']=='normal-load-observed' and receipt['sha']==hashA and receipt['size']==size and receipt['boardSession']==active['boardSession'] and receipt['boardSession']>receipt['priorBoardSession'] and receipt['savedRound']==rows[0]['round'] and receipt['savedWave']==rows[0]['wave'] and receipt['savedTick']==rows[0]['tick'],receipt
    assert receipt['observedPhase']=='playing' and receipt['originalBeforeScriptBoundary'] is False and receipt['exactHistoryCaptured'] is False,receipt
    evidence['duplicate']=reject('take',ready['boardSession'],hashA,expected='private-legacy-initial-receipt-unavailable')
    evidence['consumed']=info();assert evidence['consumed']['state']=='consumed'
   else:evidence['disabledAfterLoad']=reject(expected='private-legacy-initial-disabled')
   assert sha()==hashA; evidence['normalShaAfter']=sha();evidence['result']='actual-normal-load-pass';print('NATIVE LEGACY INITIAL LOAD PASS',evidence,flush=True)
  except BaseException as e:
   evidence['result']=str(e);raise
  finally:
   evidence['trace']=c.lines;Path(output).write_text(json.dumps(evidence,indent=2));c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
