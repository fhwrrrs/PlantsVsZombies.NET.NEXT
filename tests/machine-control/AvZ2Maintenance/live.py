import pathlib,sys,tempfile,subprocess,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
spec=importlib.util.spec_from_file_location('trace',ROOT/'tests/machine-control/CobSmoke/check.py');trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
spec=importlib.util.spec_from_file_location('maintenance_host',ROOT/'tools/avz-next/v2rt/host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def run(game,driver,dotnet,mode="normal"):
 assert mode in ("normal","low");low=mode=="low"
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz14-maintenance-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture';subprocess.run(['g++',f'-DQA_LOW={int(low)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-low' if low else '--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
    assert [p['seed'] for p in ready()['selected']]==deck[:i]
   assert c.ask('deckstart').get('result')=='deck-started'
   events=[]
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('MAINTQA',r,flush=True)
    elif r['kind']=='frame' and r['frame']['tick']%1000==0:
     print('MAINTQA public seed cooldown',r['frame']['tick'],[(x['type'],x['cooldown'],x['ready']) for x in r['frame']['seeds']],flush=True)
   info=host.run_live(c,exe,timeout=170,max_frames=6000,poll_interval=.001,trace=record,plant_reject=True,entity_health=True,exact_sync=True)
   queued=[r for r in events if r['kind']=='queued'];ack=[r for r in events if r['kind']=='ack'];
   if low:
    assert not queued and all(r['op']=='collectcfg' for r in ack),events
    state=c.ask('snapshot');assert state['state']['sun']==25,state
    print('PASS low budget only explicit collector OFF; no card/shovel, native originals preserved',info,flush=True);return
   assert len(queued)==6 and len(ack)==6 and [r['result'] for r in ack].count('planted')==5 and [r['result'] for r in ack].count('coffee-replaced')==1,(queued,ack)
   assert {(r['op'],*r['args']) for r in queued if r['op']=='card'}=={('card',3,2,3),('card',30,2,4),('card',14,5,1),('card',62,1,1)},queued
   wakes=[r for r in queued if r['op']=='coffeeid'];assert len(wakes)==2 and all(r['args'][:3]==[5,1,14] for r in wakes) and wakes[0]['args'][3]!=wakes[1]['args'][3],wakes
   state=c.ask('snapshot');plants={(x['type'],x['row'],x['col']):x for x in state['state']['plants']}
   assert plants[('Wallnut',2,3)]['hp']>100 and plants[('Pumpkinshell',2,4)]['hp']>100 and plants[('Garlic',6,2)]['hp']==100 and ('Iceshroom',5,1) not in plants and plants[('Iceshroom',1,1)]['asleep'],plants
   print('PASS actual independent C++ first aid and ice filler with no forced repair',info,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
