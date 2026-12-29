"""Native simultaneous list recovery: exact identity, cooldown and rejection."""
import pathlib,sys,tempfile,time,importlib.util,queue
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import setup_pool,wait
spec=importlib.util.spec_from_file_location('trace',ROOT/'tests/machine-control/CobSmoke/check.py');trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
 with tempfile.TemporaryDirectory(prefix='avz11-recover-') as tmp:
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(pathlib.Path(tmp)/'saves'),'--isolated-pool-fixture'],cwd=game,version=2)
  try:
   setup_pool(c)
   wait(lambda:c.ask('cobs'),lambda r:len(r['cobs'])==2 and all(x['ready'] for x in r['cobs']))
   def submit(*op):
    s=c.ask('snapshot');r=c.ask('nowop',s['epoch'],s['tick'],256,*op);assert r['ok'],r;return r['id']
   def ack(i):return wait(lambda:c.ask('ack',i),lambda r:r['result']!='pending',timeout=80)
   def op(*args):return ack(submit(*args))
   assert op('list',1,1,3,5,3)['result']=='configured'
   fired=[op('boundfire',1,2,770),op('boundfire',1,4,880)]
   assert all(r['result']=='fired' for r in fired),fired
   ids=[submit('boundrecover',1,2,770),submit('boundrecover',1,4,880)]
   assert all(c.ask('ack',i)['result']=='pending' for i in ids)
   reject=op('boundrecover',1,3,880);assert reject['result']=='cob-reservation-unsupported',reject
   for r in (op('rawcob',1,3,4,880),op('shovel',5,3)):
    assert r['result']=='cob-reservation-unsupported',r
   recovered=[ack(i) for i in ids];assert all(r['result']=='fired' for r in recovered),recovered
   print('PASS distinct native reserved cobs',fired,recovered,reject,flush=True)
   traces=[]
   while not c.traces.empty():traces.append(c.traces.get_nowait())
   for k in [(1,3),(5,3)]:
    row,col=k;ready=[int(x.split()[-1]) for x in traces if x.startswith(f'POOLQA ready {row} {col} ')]
    firing=[int(x.split()[-1]) for x in traces if x.startswith(f'POOLQA state {row} {col} CobcannonFiring ')]
    assert len(ready)>=2 and len(firing)>=2 and firing[1]==ready[1]+1,(k,ready,firing)
   print('PASS both actual cooldowns completed at native Ready ticks; third reservation/shovel/raw fire refused',flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
