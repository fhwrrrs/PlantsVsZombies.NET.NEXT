import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
spec=importlib.util.spec_from_file_location('trace',ROOT/'tests/machine-control/CobSmoke/check.py');trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
spec=importlib.util.spec_from_file_location('layer_host',ROOT/'tools/avz-next/v2rt/host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz17-layer-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_name('native.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_LAYER_SHOVEL_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();r=c.ask('deckstart')
   assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
   events=[];reported={}
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('LAYERQA',r,flush=True)
    if r['kind']=='frame':
     for p in r['frame']['plants']:
      if p.get('position') is not None:reported[p['id']]=(p['position']['x'],p['position']['y'])
   stats=host.run_live(c,exe,timeout=100,max_frames=300,poll_interval=.001,trace=record,exact_sync=True,plant_position=True)
   q=[r for r in events if r['kind']=='queued'];a=[r for r in events if r['kind']=='ack' and r['op']=='shovel']
   assert [r['args'] for r in q]==[[2,4,30],[2,5],[2,6,30]],q
   assert [r['result'] for r in a]==['shoveled','shoveled','wrong-target-plant'],a
   native={}
   while not c.traces.empty():
    x=c.traces.get_nowait().split()
    if x[:2]==['POOLQA','plantpos']:native[int(x[2])]=(int(x[3]),int(x[4]))
   common=native.keys()&reported.keys();assert len(common)>=5,len(common)
   assert all(native[i]==reported[i] for i in common),(native,reported)
   print('LAYERQA independent native plant positions',len(common),'max delta 0',flush=True)
   print('PASS actual native layer shoveling, identity preserved, wrong target refused and owned plant snapshot',stats,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
