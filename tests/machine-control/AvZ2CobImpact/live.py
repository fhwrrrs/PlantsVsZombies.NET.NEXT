import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('cob_impact_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode,expected_horizon):
 assert mode in ('flat','roof','collision');roof=mode!='flat';collision=mode=='collision';horizon=int(expected_horizon)
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz28-cob-impact-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++',f'-DQA_ROOF={int(roof)}',f'-DQA_COLLISION={int(collision)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_DSL_COB_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-roof-fixture' if roof else '--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,33,34,47,35,14,82,0,3] if roof else [1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   denied=c.ask('cobimpacts','enable');assert denied.get('error')=='cob-impacts-requires-held-sync',denied
   events=[];impacts=[];delivery=[]
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('IMPACTQA',r,flush=True)
    elif r['kind']=='cob-impacts':impacts.extend(r['impacts']);delivery.extend([r['tick']]*len(r['impacts']));print('IMPACTQA engine',r,flush=True)
   result=host.run_live(c,exe,timeout=260,max_frames=10000,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=roof,cob_impacts=True)
   fires=[e for e in events if e['kind']=='ack' and e['result']=='fired']
   assert len(fires)==len(impacts)==1,(events,impacts)
   f=fires[0]['observedTick'];actual=impacts[0]['tick']-f
   assert delivery==[impacts[0]['tick']+1],delivery
   if collision:assert actual<horizon,(f,impacts)
   else:
    assert actual==horizon,(f,impacts)
    assert impacts[0]["tick"]==(1088 if roof else 1700),(mode,f,impacts)
   print('IMPACTQA actual fired',f,'engine effect',impacts[0]['tick'],'next observation',delivery[0],'horizon',actual,'age',impacts[0]['age'],flush=True)
   print('PASS actual cannon impact event',mode,result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
