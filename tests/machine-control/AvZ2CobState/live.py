import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('cob_state_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('day','fog');fog=mode=='fog'
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz31-cobstate-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++',f'-DQA_FOG={int(fog)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  if fog:os.environ['PVZ_COBSTATE_FOG_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if fog else '--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   previous=None;states=[];acks=[];obscured_samples=0
   def record(r):
    nonlocal previous,obscured_samples
    if r['kind']=='frame':
     f=r['frame']
     if fog:
      cobs=[p for p in f['plants'] if p['type']==47]
      if cobs:
       assert len(cobs)==2
       known=[p for p in cobs if p.get('cobReady') is not None]
       unknown=[p for p in cobs if p.get('cobReady') is None]
       assert len(known)==len(unknown)==1 and 35<=known[0]['cobState']<=38 and 'cobState' not in unknown[0],cobs
       obscured_samples+=1
     else:
      p=next((p for p in f['plants'] if p['type']==47 and p['row']==1 and p['col']==3),None)
      if p and p.get('cobState')!=previous:
       previous=p['cobState'];states.append((previous,f['tick']));print('COBSTATEQA native frame',previous,f['tick'],flush=True)
    elif r['kind']=='ack':acks.append(r);print('COBSTATEQA',r,flush=True)
   result=host.run_live(c,exe,timeout=260,max_frames=7000,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_state=True)
   if fog:assert obscured_samples>=899 and not acks,result
   else:assert [s for s,t in states]==[35,36,37,38,35,36,37],states;assert len(acks)==1 and acks[0]['result']=='fired'
   print('PASS actual native phases and visibility',mode,states,'obscured samples',obscured_samples,result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
