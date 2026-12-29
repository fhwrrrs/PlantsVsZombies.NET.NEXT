import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('effects_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz26-hidden-effect-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_DSL_ASH_QA']='1';os.environ['PVZ_DSL_EFFECT_HIDDEN_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,15,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   effects=[]
   def rec(e):
    if e['kind']=='plant-effects':effects.extend(e['effects'])
   info=host.run_live(c,exe,timeout=120,max_frames=300,poll_interval=.001,trace=rec,exact_sync=True,plant_effects=True)
   lines=[]
   while not c.traces.empty():lines.append(c.traces.get_nowait())
   fixture=[x for x in lines if x.startswith('POOLQA hidden-effect-fixture')]
   actual=[x for x in lines if x.startswith('POOLQA ash-freeze')]
   assert fixture and 'visible=False' in fixture[0] and actual and int(actual[0].split()[3])>=299 and not effects,(fixture,actual,effects)
   print('PASS actual hidden native freeze occurred, no effect event disclosed',fixture,actual,info,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
