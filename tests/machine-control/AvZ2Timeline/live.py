import pathlib,sys,tempfile,subprocess,importlib.util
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
   anchors={};queued={};acks={}
   def record(r):
    if r['kind']=='frame':
     f=r['frame']
     if f['wave'] in (1,2):anchors[f['wave']]=f['waveStart']
    if r['kind']=='queued':queued[r['rid']]=r;print('TIMELINEQA',r,flush=True)
    if r['kind']=='ack' and r['op']!='collectcfg':acks[r['rid']]=r;print('TIMELINEQA',r,flush=True)
   result=host.run_live(c,exe,timeout=220,max_frames=8000,poll_interval=.001,trace=record,exact_sync=True)
   assert len(queued)==len(acks)==5,(queued,acks)
   expected=[('card',[1,1,1],anchors[1]-100,'planted'),('shovel',[2,4,30],anchors[1]+20,'shoveled'),
             ('card',[0,2,1],anchors[1]+32,'planted'),('shovel',[2,1],anchors[1]+42,'shoveled'),('card',[3,2,2],anchors[2]+20,'planted')]
   got=[(v['op'],v['args'],v['tick'],acks[r]['result']) for r,v in queued.items()]
   assert expected==got,(anchors,got,expected)
   assert all(acks[r]['observedTick']==v['tick'] for r,v in queued.items())
   print('PASS actual native DSL timeline; native anchors',anchors,'five exact actions and positive acknowledgments',result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
