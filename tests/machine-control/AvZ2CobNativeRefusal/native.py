"""First-party PvZ native ordinary native overlapping-source target refusal/retry; fresh save only."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json,hashlib
D=pathlib.Path(__file__).resolve().parent; ROOT=D.parents[2]; SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import setup_pool
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=load('pair_trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=load('pair_host',SDK/'host.py')
def run(game,dotnet,out):
 game=pathlib.Path(game).resolve(); driver=game/'PoolSmoke.dll';output=pathlib.Path(out)
 if output.exists():raise ValueError('new output required')
 os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2')
 for key in tuple(os.environ):
  if key.startswith('PVZ_'):del os.environ[key]
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 records=[];report={'game':sha(game/'Lawn.dll'),'driver':sha(driver),'host':sha(SDK/'host.py'),'sdk':sha(SDK/'include/avz.h')}
 with tempfile.TemporaryDirectory(prefix='native-refusal-') as td:
  p=pathlib.Path(td);exe=p/'worker'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'native.cpp'),'-o',str(exe)],check=True)
  report['worker']=sha(exe)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(p/'saves'),'--isolated-pool-fixture'],cwd=game,version=2)
  try:
   initial=setup_pool(c,deck=[3,0,1,16,34,47,35,14,62]);report['initialCobs']=[q for q in initial['state']['plants'] if q['type']=='Cobcannon']
   def record(q):
    if q['kind'] in ('ack','queued','cob-impacts'):records.append(q);print(q,flush=True)
   result=host.run_live(c,exe,timeout=180,max_frames=1800,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=True,cob_impacts=True)
   q=[r for r in records if r['kind']=='queued' and r['op']=='rawcob']
   a=[r for r in records if r['kind']=='ack' and r['op']=='rawcob']
   impacts=[e for r in records if r['kind']=='cob-impacts' for e in r['impacts']]
   assert len(q)==len(a)==3 and len(impacts)==2,(q,a,impacts)
   assert a[0]['result']==a[2]['result']=='fired' and a[1]['result'] in ('cob-target-too-close','cob-target-occluded')
   assert [x['args'] for x in q]==[[1,3,2,800],[5,3,5,350],[5,3,2,800]]
   assert a[0]['observedTick']==a[1]['observedTick'] and a[2]['observedTick']==a[0]['observedTick']+35
   assert all(x['row']==2 for x in impacts) and impacts[0]['x']==impacts[1]['x']
   report['result']=result;report['pass']=True
  except Exception as error:
   report['pass']=False;report['failure']=repr(error);print('LAST',list(c.recent_output),flush=True);raise
  finally:
   report['records']=records
   report['nativeTrace']=list(c.traces.queue) if hasattr(c.traces,'queue') else []
   with output.open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
   c.close();c.process.terminate();c.process.wait(15)
 print('REFUSAL PASS',report['result'],flush=True)
if __name__=='__main__':run(*sys.argv[1:])
