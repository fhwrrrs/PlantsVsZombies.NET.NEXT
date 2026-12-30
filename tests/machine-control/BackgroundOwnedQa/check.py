import sys,pathlib,importlib.util,os,json,subprocess,csv,time
D=pathlib.Path(__file__).resolve().parent; ROOT=D.parents[2]; SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pool=load("bg_pool",ROOT/"tests/machine-control/PoolSmoke/check.py");setup_pool=pool.setup_pool;wait=pool.wait
trace=load('bg_trace',ROOT/'tests/machine-control/CobSmoke/check.py');host=load('bg_host',SDK/'host.py')
def run(game,dotnet,driver,out):
 game=pathlib.Path(game).resolve();out=pathlib.Path(out).resolve();out.mkdir()
 worker=out/'worker'
 subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'strategy.cpp'),'-o',str(worker)],check=True)
 c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),driver,str(out/'run'),'auto'],cwd=game,version=2)
 records=[];report={}
 try:
  state=wait(lambda:c.ask('background','state'),lambda x:x.get('enabled') and not x.get('focused'),timeout=80);report['initial']=state
  assert not state['claimed']
  print('INITIAL',state,flush=True)
  assert c.ask('background','claim')['ok']
  ready=wait(lambda:c.ask('deckstate'),lambda x:x.get('ok') and x.get('ready'),timeout=25);print('READY',ready,flush=True)
  s=setup_pool(c,deck=[1,16,3,34,47,35,14,62,0]); report['chooserState']=c.ask('background','state');assert not report['chooserState']['focused']
  def record(x):
   if x['kind'] in ('ack','queued','cob-impacts','background-owner'):records.append(x);print(x,flush=True)
  result=host.run_live(c,worker,timeout=120,max_frames=1300,poll_interval=.001,trace=record,exact_sync=True,background=True,cobs=True,cob_cooldown=True,cob_impacts=True)
  report['result']=result;report['state']=c.ask('background','state')
  a=[x for x in records if x['kind']=='ack'];impact=[e for x in records if x['kind']=='cob-impacts' for e in x['impacts']]
  print('ACKS',a,'IMPACTS',impact,flush=True)
  assert len([x for x in a if x['result']=='planted'])==2 and len([x for x in a if x['result']=='fired'])==2
  assert len(impact)==2 and not report['state']['revoked']
  rows=list(csv.DictReader((out/'run/samples.csv').open()))
  for lo,hi in [(260,340),(430,490),(510,840)]:
   q=[x for x in rows if lo<=int(x['tick'])<=hi]
   assert len(q)==hi-lo+1 and all(x['active']=='False' and x['window']!=x['focus'] for x in q), (lo,hi,q[:2])
   if lo==510:
    assert len({(x['draws'],x['completedPresents']) for x in q})==1,(lo,hi)
   else:
    assert all(int(x['flags'])&(4|8|64)==4 for x in q)
    assert all(int(q[-1][k])-int(q[0][k])>=2 for k in ('draws','completedPresents')),(lo,hi,'visible unfocused window froze')
  q=[x for x in rows if 510<=int(x['tick'])<=840];assert all(int(x['flags'])&8 for x in q)
  report['minimized']=any(int(x['flags'])&64 for x in rows if 860<=int(x['tick'])<=990)
  report['pass']=True
 except Exception as e:
  report['pass']=False;report['error']=repr(e);print('RECENT',list(c.recent_output),flush=True);raise
 finally:
  report['records']=records;(out/'report.json').write_text(json.dumps(report,indent=2))
  c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
