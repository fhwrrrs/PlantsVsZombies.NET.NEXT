import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('timeline_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz21-timeline-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_name('cannon.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_DSL_COB_QA']='1'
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
   anchors={};queued={};acks={};impacts=[]
   def record(r):
    if r['kind']=='frame':
     f=r['frame']
     if f['wave'] in (1,2):anchors[f['wave']]=f['waveStart']
    if r['kind']=='cob-impacts':impacts.extend(r['impacts']);print('TIMELINEQA actual native impact',r,flush=True)
    if r['kind']=='queued':queued[r['rid']]=r;print('TIMELINEQA',r,flush=True)
    if r['kind']=='ack' and r['op']!='collectcfg':acks[r['rid']]=r;print('TIMELINEQA',r,flush=True)
   result=host.run_live(c,exe,timeout=220,max_frames=8000,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_impacts=True)
   assert len(queued)==len(acks)==1,(queued,acks)
   q=next(iter(queued.values()));a=next(iter(acks.values()))
   assert q['tick']==1325 and q['op']=='rawcob' and a['result']=='fired' and a['observedTick']==q['tick']
   launches=[];disposals=[]
   while not c.traces.empty():
    line=c.traces.get_nowait().split()
    if line[:2]==['POOLQA','dslprojectile']:launches.append(tuple(map(int,line[2:])))
    if line[:2]==['POOLQA','dsldisposed']:disposals.append(tuple(map(int,line[2:])))
   assert len(launches)==len(disposals)==1,(launches,disposals)
   actual=disposals[0][1]-q['tick'];print('TIMELINEQA native cannon fire',q['tick'],'launch',launches,'impact',disposals,'nominal delay',actual,flush=True)
   assert actual==376 and len(impacts)==1 and impacts[0]["tick"]==1700 and impacts[0]["tick"]-q["tick"]==375,(q,launches,disposals,impacts)
   print('PASS original P DSL actual engine horizon 375, next observation 376',result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
