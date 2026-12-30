"""Private, first-party C++ worker -> production Python host -> native board integration."""
import argparse,importlib.util,json,os,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/machine-control/PoolSmoke'))
from check import setup_pool
def imp(name,path):
 sp=importlib.util.spec_from_file_location(name,path);v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);return v
ct=imp('ct',root/'tests/machine-control/CobSmoke/check.py')
host=imp('newhost',root/'tools/avz-next/v2rt/host.py')
def main():
 p=argparse.ArgumentParser()
 for k in ('game','driver','dotnet','out'):p.add_argument(k)
 a=p.parse_args();o=Path(a.out).resolve();o.mkdir();game=Path(a.game).resolve();sdk=root/'tools/avz-next/v2rt'
 worker=o/'session';subprocess.check_call(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(root/'tests/machine-control/AvZ2ExactSync/live.cpp'),'-o',str(worker)])
 os.environ.pop('PVZ_EXACT_COOPERATIVE_1X',None)
 os.environ.update(PVZ_EXACT_RELEASE_INTENT='1',PVZ_EXACT_NATIVE_TRACE=str(o/'native.csv'),PVZ_EXACT_HOST_TRACE=str(o/'host.csv'),PVZ_QA_TICKS='260')
 c=ct.TraceClient([a.dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(Path(a.driver).resolve()),str(o/'fresh'),'--isolated-pool-fixture'],cwd=game,version=2)
 try:
  setup_pool(c);acks=[];ticks=[]
  def trace(r):
   if r.get('kind')=='ack':acks.append(r)
   elif r.get('kind')=='frame':ticks.append(r['frame']['tick'])
  stats=host.run_live(c,worker,timeout=75,max_frames=400,poll_interval=.001,exact_sync=True,private_avz=True,script_pace=True,recording_pace_1x=True,trace=trace)
  assert [r['result'] for r in acks]==['planted','planted'] and [r['observedTick'] for r in acks]==[250,251],acks
  assert ticks==list(range(ticks[0],ticks[-1]+1)) and ticks[-1]==252,(ticks[0],ticks[-1])
  assert not c.ask('sync','status')['armed']
  assert c.process.wait(20)==0
  assert 'hostPacing' not in (o/'host.csv').read_text()
  r=dict(stats=stats,first=ticks[0],last=ticks[-1],acks=acks,hostDoublePacing=False);(o/'result.json').write_text(json.dumps(r,indent=2));print(r)
 finally:
  c.close()
  if c.process.poll() is None:c.process.terminate();c.process.wait(10)
if __name__=='__main__':main()
