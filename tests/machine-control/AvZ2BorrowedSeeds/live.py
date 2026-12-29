import pathlib,sys,tempfile,subprocess,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('borrow_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz18-borrow-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_name('native.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();r=c.ask('deckstart');assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
   acks=[];last=[]
   def record(r):
    if r['kind']=='ack':
     acks.append(r);print('BORROWQA',r,flush=True)
    if r['kind']=='frame':
     for p in r['frame']['seeds']:
      if p['type']==1:last.append((r['frame']['tick'],p['elapsedCd'],p['cooldown'],p['ready']))
   info=host.run_live(c,exe,timeout=120,max_frames=1500,poll_interval=.001,trace=record,fight_hooks=True,exact_sync=True)
   assert len([r for r in acks if r['op']=='card' and r['result']=='planted'])==1,acks
   assert last[-1][1]>=9 and last[-1][2]>0 and not last[-1][3],last[-5:]
   print('BORROWQA native final cooldown',last[-1],info,flush=True)
   print('PASS real retained seed pointer resolves current native cooldown across ticks; saved copy immutable',flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
