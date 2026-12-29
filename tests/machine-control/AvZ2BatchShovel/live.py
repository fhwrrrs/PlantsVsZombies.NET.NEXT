import pathlib,sys,tempfile,subprocess,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('batch_shovel_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz34-shovel-') as t:
  tmp=pathlib.Path(t);exe=tmp/'own'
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
   ops=[];acks=[]
   def record(r):
    if r['kind']=='queued':ops.append(r);print('BATCHSHOVELQA',r,flush=True)
    if r['kind']=='ack':acks.append(r);print('BATCHSHOVELQA',r,flush=True)
   result=host.run_live(c,exe,timeout=100,max_frames=1200,poll_interval=.001,trace=record,exact_sync=True)
   assert result['requests']==result['receipts']==3 and len(ops)==len(acks)==3 and all(r['result']=='shoveled' for r in acks)
   assert all(r['op']=='shovel' for r in ops)
   print('PASS real ordinary multi-cell shovel preflight/layer preservation',result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
