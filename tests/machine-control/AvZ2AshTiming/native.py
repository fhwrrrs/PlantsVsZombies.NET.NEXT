import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('ash_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('day','night');night=mode=='night';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz22-ash-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-DPVZ_NEXT_NATIVE_MUSHROOM_TIMING','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_DSL_ASH_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if night else '--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[2,20,14,15,35,62,1,16,8]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   events=[];actual=[];delivery=[]
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('ASHQA',r,flush=True)
    elif r['kind']=='plant-effects':actual.extend(r['effects']);delivery.extend([r['tick']]*len(r['effects']));print('ASHQA engine',r,flush=True)
   result=host.run_live(c,exe,timeout=320,max_frames=9000,poll_interval=.001,trace=record,exact_sync=True,plant_reject=True,plant_effects=True)
   lines=[]
   while not c.traces.empty():
    line=c.traces.get_nowait()
    if line.startswith('POOLQA ash-'):lines.append(line)
   for line in lines:print(line,flush=True)
   acks=[e for e in events if e['kind']=='ack' and e['op']!='collectcfg'];assert all(e['result']=='planted' for e in acks)
   assert len(acks)==(5 if night else 8),(events,lines)
   deaths=[x.split() for x in lines if x.startswith('POOLQA ash-dead')]
   assert sorted(int(x[3]) for x in deaths if x[4] in ('Iceshroom','Doomshroom','Cherrybomb','Jalapeno'))==[4001,4051,4201,4851,5651],deaths
   assert [e["tick"] for e in actual]==[4000,4050,4200,4850,5650],actual
   assert [e["type"] for e in actual]==[14,2,20,15,14] and delivery==[e["tick"]+1 for e in actual],(actual,delivery)
   freezes=[x.split() for x in lines if x.startswith('POOLQA ash-freeze')]
   craters=[x.split() for x in lines if x.startswith('POOLQA ash-crater')]
   assert len(freezes)==2 and all(int(x[3])>=299 for x in freezes),freezes
   assert len(craters)==1 and int(craters[0][3])==1 and int(craters[0][4])==1,craters
   print('PASS exact in-engine DSL ash effects and next observed frame distinction',mode,result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
