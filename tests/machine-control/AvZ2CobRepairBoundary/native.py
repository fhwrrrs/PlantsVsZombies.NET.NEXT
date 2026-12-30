"""Cloud ordinary real game, old/new SDK comparison. Fresh disposable profile."""
from pathlib import Path
import sys,os,subprocess,tempfile,json,hashlib,importlib.util,argparse
D=Path(__file__).resolve().parent;ROOT=D.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import setup_pool
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
host=load('repair_boundary_host',SDK/'host.py')
trace=load('repair_boundary_trace',ROOT/'tests/machine-control/CobSmoke/check.py')
def main():
 a=argparse.ArgumentParser();a.add_argument('game',type=Path);a.add_argument('dotnet');a.add_argument('out',type=Path);a.add_argument('--sdk',type=Path,default=SDK);a.add_argument('--expect-stale',action='store_true');x=a.parse_args()
 x.game=x.game.resolve();x.sdk=x.sdk.resolve()
 if x.out.exists():raise ValueError("new output required")
 driver=x.game/'PoolSmoke.dll'
 for k in list(os.environ):
  if k.startswith(('PVZ_','QA_')):del os.environ[k]
 os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2')
 if x.expect_stale:os.environ['QA_REPAIR_EXPECT_STALE']='1'
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 proof={'gameSha':sha(x.game/'Lawn.dll'),'driverSha':sha(driver),'hostSha':sha(SDK/'host.py'),'repairHeaderSha':sha(x.sdk/'include/avz_cob_repair.h'),'expectStale':x.expect_stale}
 with tempfile.TemporaryDirectory(prefix='repair-scope-native-') as d:
  p=Path(d);exe=p/'trusted'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(x.sdk/'include'),str(x.sdk/'entry.cpp'),str(D/'native.cpp'),'-o',str(exe)],check=True)
  proof['workerSha']=sha(exe)
  c=trace.TraceClient([x.dotnet,'exec','--runtimeconfig',str(x.game/'Lawn.runtimeconfig.json'),'--depsfile',str(x.game/'Lawn.deps.json'),str(driver),str(p/'saves'),'--isolated-pool-fixture'],cwd=x.game,version=2)
  try:
   before=setup_pool(c,deck=[3,0,1,16,34,47,35,14,62])
   get=lambda s:[p for p in s['state']['plants'] if p['type']=='Cobcannon' and (p['row'],p['col'])==(1,3)]
   orig=get(before)[0];records=[]
   def record(r):
    if r['kind']in ('queued','ack'):records.append(r);print(r,flush=True)
   result=host.run_live(c,exe,timeout=180,max_frames=1300,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=True,cob_repair=True)
   after=get(c.ask('snapshot'));assert len(after)==1 and after[0]['id']==orig['id']
   assert result['requests']==result['receipts']==(0 if x.expect_stale else 1)
   acks=[r for r in records if r['kind']=='ack']
   assert [r['result']for r in acks]==([] if x.expect_stale else ['fired'])
   proof.update(initial=orig,after=after[0],records=records,result=result,passed=True)
   x.out.write_text(json.dumps(proof,ensure_ascii=False,indent=2));print("REPAIRNATIVE VERIFIED",proof,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main()
