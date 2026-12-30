"""First-party PvZ native ordinary native fog visibility and legal fire; fresh save only."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json,hashlib
D=pathlib.Path(__file__).resolve().parent; ROOT=D.parents[2]; SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=load('pair_trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=load('pair_host',SDK/'host.py')
def run(game,driver,dotnet,out):
 game=pathlib.Path(game).resolve(); driver=pathlib.Path(driver).resolve();output=pathlib.Path(out)
 if output.exists():raise ValueError('new output required')
 os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2')
 for key in tuple(os.environ):
  if key.startswith('PVZ_'):del os.environ[key]
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 os.environ['PVZ_COBSTATE_FOG_QA']='1'
 records=[];report={'game':sha(game/'Lawn.dll'),'driver':sha(driver),'host':sha(SDK/'host.py'),'sdk':sha(SDK/'include/avz.h')}
 with tempfile.TemporaryDirectory(prefix='native-fog-cob-') as td:
  p=pathlib.Path(td);exe=p/'worker'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'native.cpp'),'-o',str(exe)],check=True)
  report['worker']=sha(exe)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(p/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,seed in enumerate([1,16,3,30,14,62,35,36,0],1):
    ready();r=c.ask('deckpick',seed)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',seed)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   def record(q):
    if q['kind'] in ('ack','queued','cob-impacts'):records.append(q);print(q,flush=True)
   result=host.run_live(c,exe,timeout=180,max_frames=1800,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=True,cob_state=True,cob_impacts=True)
   q=[r for r in records if r['kind']=='queued' and r['op']=='rawcob']
   a=[r for r in records if r['kind']=='ack' and r['op']=='rawcob']
   impacts=[e for r in records if r['kind']=='cob-impacts' for e in r['impacts']]
   assert len(q)==len(a)==len(impacts)==1,(q,a,impacts)
   assert a[0]['result']=='fired' and a[0]['observedTick']==q[0]['tick']
   assert impacts[0]['row']==1
   report['result']=result;report['pass']=True
  except Exception as error:
   report['pass']=False;report['failure']=repr(error);print('LAST',list(c.recent_output),flush=True);raise
  finally:
   report['records']=records
   report['nativeTrace']=list(c.traces.queue) if hasattr(c.traces,'queue') else []
   with output.open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
   c.close();c.process.terminate();c.process.wait(15)
 print('FOG PASS',report['result'],flush=True)
if __name__=='__main__':run(*sys.argv[1:])
