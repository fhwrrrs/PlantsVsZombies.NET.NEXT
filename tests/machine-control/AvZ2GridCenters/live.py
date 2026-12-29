import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('grid_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,kind):
 assert kind in ('pool','roof')
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz18-grid-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_name('native.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_GRID_CENTER_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture' if kind=='pool' else '--isolated-roof-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0] if kind=='pool' else [1,33,34,47,35,14,82,0,3]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();r=c.ask('deckstart');assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
   projected={}
   def record(r):
    if r['kind']=='frame':
     for p in r['frame']['gridCenters']:
      projected[p['row'],p['col']]=(p['x'],p['y'])
   info=host.run_live(c,exe,timeout=100,max_frames=400,poll_interval=.01,trace=record,exact_sync=True,plant_position=True,grid_centers=True)
   raw={}
   while not c.traces.empty():
    x=c.traces.get_nowait().split()
    if x[:2]==['POOLQA','gridcenter']:
     row,col,a,b=map(int,x[2:]);raw[row,col]=(a,b)
   assert projected==raw and len(raw)==(54 if kind=='pool' else 45),(projected,raw)
   print('GRIDQA native independently measured',kind,'count',len(raw),'sums',sum(x for x,y in raw.values()),sum(y for x,y in raw.values()),'max delta 0',info,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
