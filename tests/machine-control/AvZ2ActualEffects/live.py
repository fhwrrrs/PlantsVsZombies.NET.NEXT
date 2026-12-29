import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('effects_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('positive','negative','doom','disabled','strict-positive','strict-near')
 code={'positive':0,'negative':1,'doom':2,'disabled':0,'strict-positive':0,'strict-near':3}[mode]
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz26-real-effects-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++',*(['-DPVZ_NEXT_EFFECT_EXACT_ONLY'] if mode.startswith('strict-') else []),f'-DQA_MODE={code}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  os.environ["PVZ_DSL_ASH_QA"]="1"
  if mode!='doom':os.environ["PVZ_DSL_ASH_STORED_QA"]="1"
  else:os.environ.pop("PVZ_DSL_ASH_STORED_QA",None)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,15,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   unauthorized=c.ask('effects','enable');assert unauthorized.get('error')=='plant-effects-requires-held-sync',unauthorized
   print('EFFECTQA native observer requires held sync',unauthorized,flush=True)
   actions=[];effects=[];acks=[];delivery=[]
   def record(r):
    if r['kind']=='queued':actions.append(r);print('EFFECTQA',r,flush=True)
    elif r['kind']=='ack':acks.append(r);print('EFFECTQA',r,flush=True)
    elif r['kind']=='plant-effects':effects.extend(r['effects']);delivery.extend([r['tick']]*len(r['effects']));print('EFFECTQA native',r,flush=True)
   failed=False
   try:result=host.run_live(c,exe,timeout=230,max_frames=6000,poll_interval=.001,trace=record,exact_sync=True,plant_reject=True,plant_effects=(mode!='disabled'))
   except EOFError:
    if mode not in ('negative','disabled','strict-near'):raise
    failed=True;result=None
   assert failed==(mode in ('negative','disabled','strict-near'))
   if mode=='disabled':
    assert not actions and not effects
   elif mode in ('positive','negative','strict-positive','strict-near'):
    assert len(actions)==1 and actions[0]['op']=='coffeeid' and actions[0]['tick']==1401,actions
    assert len(effects)==1 and effects[0]['type']==14 and effects[0]['id']==actions[0]['args'][3] and effects[0]['tick']==1699 and delivery==[1700],(effects,delivery)
   else:
    assert len(actions)==2 and all(a['op']=='card' for a in actions),actions
    assert len(effects)==1 and effects[0]['type']==15 and effects[0]['tick']-actions[-1]['tick'] in (296,297,298,299,300) and delivery==[effects[0]['tick']+1],(effects,delivery)
   print('PASS actual plant effect observer and timing verification',mode,result,effects,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
