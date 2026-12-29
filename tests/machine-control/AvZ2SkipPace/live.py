import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('skip_pace_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz34-skip-pace-') as t:
  tmp=pathlib.Path(t);exe=tmp/'own'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  env=dict(os.environ);env.pop('PVZ_AVZ2_SCRIPT_PACE',None)
  r=subprocess.run([str(exe)],input=b'',capture_output=True,env=env)
  assert r.returncode!=0 and b'--script-pace' in r.stderr,r.stderr
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   frames=[];pace=[]
   def record(r):
    if r['kind']=='frame':frames.append(r['frame']['tick'])
    if r['kind']=='script-pace':pace.append((r['tick'],r['milli']));print('SKIPPACEQA',r,flush=True)
   result=host.run_live(c,exe,timeout=100,max_frames=1200,poll_interval=.001,trace=record,exact_sync=True,script_pace=True)
   assert frames==list(range(1,61)),frames
   assert result['requests']==result['receipts']==0 and pace==[(None,10000),(40,1500)],(result,pace)
   print('PASS ASkipTick host-only pacing; all 60 native ticks intact; restore 1.5x ceiling',result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
