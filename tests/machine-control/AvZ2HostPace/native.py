import pathlib,sys,tempfile,subprocess,importlib.util,time
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('pace_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('paced','default-reject')
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz25-host-pace-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   seen=[];changes=[];ops=[]
   def record(r):
    if r['kind']=='frame':seen.append((r['frame']['tick'],time.monotonic()))
    elif r['kind']=='script-pace':changes.append((r['tick'],r['milli']));assert r['hostOnly'];print('PACEQA actual host pace',r,flush=True)
    elif r['kind']=='queued':ops.append(r)
   if mode=='default-reject':
    try:host.run_live(c,exe,timeout=60,max_frames=100,poll_interval=.001,trace=record,exact_sync=True)
    except (EOFError,RuntimeError):
     assert not seen and not changes and not ops
     print('PASS default host refuses script pace before any observed game operation',flush=True);return
    raise AssertionError('missing default rejection')
   r=host.run_live(c,exe,timeout=100,max_frames=100,poll_interval=.001,trace=record,exact_sync=True,script_pace=True)
   ticks=[x[0] for x in seen];assert len(ticks)==41 and ticks==list(range(ticks[0],ticks[0]+41)),ticks
   assert changes==[(None,100),(ticks[0]+20,2000)] and not ops,(changes,ops)
   slow=seen[20][1]-seen[0][1];fast=seen[40][1]-seen[20][1]
   assert slow>=1.9 and fast<slow*.65,(slow,fast)
   print('PACEQA native contiguous tick range',ticks[0],ticks[-1], 'slowWall',slow,'fastWall',fast,'ratio',slow/fast,flush=True)
   print('PASS actual host-side pacing ceiling, identical native tick progression and no script actions',r,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
