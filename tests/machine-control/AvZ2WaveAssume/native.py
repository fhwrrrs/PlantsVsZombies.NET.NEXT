import pathlib,sys,tempfile,subprocess,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('assume_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('positive','negative');negative=mode=='negative'
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz24-wave-assume-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-DPVZ_NEXT_VERIFY_DSL_TRIG',f'-DQA_NEGATIVE={int(negative)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   anchors={};ops=[]
   def record(r):
    if r['kind']=='frame':
     f=r['frame']
     if f['wave'] in (1,2) and f['wave'] not in anchors:
      anchors[f['wave']]=f['waveStart'];print('ASSUMEQA actual native observed anchor',f['wave'],f['waveStart'],f['tick'],flush=True)
    elif r['kind']=='queued':ops.append(r)
   failed=False
   try:result=host.run_live(c,exe,timeout=220,max_frames=6000,poll_interval=.001,trace=record,exact_sync=True)
   except EOFError:
    if not negative:raise
    failed=True;result=None
   assert set(anchors)=={1,2} and anchors[2]-anchors[1]>1 and not ops,(anchors,ops)
   assert failed==negative,(failed,negative)
   print('PASS native observed-wave assertion',mode,anchors,anchors[2]-anchors[1],result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
