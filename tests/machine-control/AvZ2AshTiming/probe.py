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
  subprocess.run(['g++',f'-DQA_NIGHT={int(night)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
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
   events=[]
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('ASHQA',r,flush=True)
   result=host.run_live(c,exe,timeout=320,max_frames=9000,poll_interval=.001,trace=record,exact_sync=True,plant_reject=True)
   lines=[]
   while not c.traces.empty():
    line=c.traces.get_nowait()
    if line.startswith('POOLQA ash-'):lines.append(line)
   for line in lines:print(line,flush=True)
   acks=[e for e in events if e['kind']=='ack' and e['op']!='collectcfg']
   assert len(acks)==(4 if night else 6),(events,lines)
   assert [e['result'] for e in acks[:2]]==['seed-not-ready','seed-not-ready'],acks
   assert all(e['result']=='planted' for e in acks[2:-1]),acks
   assert acks[-1]['result'] in (('planted',) if night else ('planted','occluded')),acks
   print('DIAGNOSTIC ONLY: early cooldown rejections and actual native ordinary outcomes',mode,[e['result'] for e in acks],result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
