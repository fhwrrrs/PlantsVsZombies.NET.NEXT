"""Real native exact-sync opt-in: verify adjacent callbacks and lease auto-release."""
import pathlib,sys,tempfile,subprocess,importlib.util,time
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import setup_pool
spec=importlib.util.spec_from_file_location('trace',ROOT/'tests/machine-control/CobSmoke/check.py');trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
spec=importlib.util.spec_from_file_location('exact_host',ROOT/'tools/avz-next/v2rt/host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def run(game,driver,dotnet,mode="negative"):
 assert mode in ("negative","positive");positive=mode=="positive";first=1800 if positive else 250
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz12-sync-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture';subprocess.run(['g++',f'-DQA_POSITIVE={int(positive)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-pool-fixture'],cwd=game,version=2)
  try:
   setup_pool(c)
   a=c.ask('sync','arm');assert a['ok'],a
   now=c.ask('sync','status');assert now['armed'] and now['held'],now
   after=c.ask('sync','status');assert after['tick']==now['tick'],after
   stale=c.ask('sync','nowop',now['epoch'],now['tick']+1,'card',1,2,5);assert stale['error']=='sync-stale-observation',stale
   time.sleep(2.4)
   status=c.ask('sync','status');assert not status['armed'] and status['tick']>now['tick'],status
   no=c.ask('sync','nowop',status['epoch'],status['tick'],'card',1,2,5);assert no['error']=='sync-unavailable',no
   print('PASS lease auto-release no input',now,status,flush=True)
   events=[]
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('EXACTQA',r,flush=True)
   stats=host.run_live(c,exe,timeout=150,max_frames=2200 if positive else 750,poll_interval=.001,trace=record,exact_sync=True)
   queued=[r for r in events if r['kind']=='queued'];acks=[r for r in events if r['kind']=='ack']
   assert [(r['tick'],r['args']) for r in queued]==[(first,[1,2,5]),(first+1,[16,3,2])],queued
   assert [r['observedTick'] for r in acks]==[first,first+1] and all(r['result']=='planted' for r in acks),acks
   result=c.ask('sync','status');assert not result['armed'],result
   state=c.ask('snapshot');assert {(p['type'],p['row'],p['col']) for p in state['state']['plants']}>={('Sunflower',2,5),('Lilypad',3,2)},state
   print('PASS exact native callbacks + adjacent ACK + ordinary post-session',stats,result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
