import pathlib,sys,tempfile,os,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
import importlib.util
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pool=load('poolfixture',ROOT/'tests/machine-control/PoolSmoke/check.py');sys.modules['check']=pool
cobs=load('cobfixture',ROOT/'tests/machine-control/CobSmoke/check.py')
host=load('hostphase9',ROOT/'tools/avz-next/v2rt/host.py')
def run(gamedir,driver,dotnet):
 game=pathlib.Path(gamedir).resolve();driver=pathlib.Path(driver).resolve()
 with tempfile.TemporaryDirectory(prefix='avz9-cooldown-') as tmp:
  d=pathlib.Path(tmp);exe=d/'runner'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I',str(ROOT/'tools/avz-next/v2rt/include'),str(ROOT/'tools/avz-next/v2rt/entry.cpp'),str(pathlib.Path(__file__).with_name('native.cpp')),'-o',str(exe)],check=True)
  c=cobs.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves'),'--isolated-pool-fixture'],cwd=game,version=2)
  rows=[]
  def trace(r):
   if r['kind'] in ('ack','queued'):rows.append(r);print('CDQA',r,flush=True)
  try:
   pool.setup_pool(c,deck=[0,3,1,16,34,47,35,14,62])
   stats=host.run_live(c,exe,timeout=190,poll_interval=.006,trace=trace,cobs=True,cob_cooldown=True)
   ack=[r for r in rows if r['kind']=='ack' and r['op']!='collectcfg']
   cannon=[r for r in ack if r['op'] in ('wavecob','rawrecover')]
   fired=[r for r in cannon if r['result']=='fired']
   assert len(fired)==4 and all(r['result'] in ('fired','expired-observation') for r in cannon),ack
   assert sum(r['result']=='planted' for r in ack)>=2,ack
   ev=c.ask('events',0);anchor=next(e['tick'] for e in ev['events'] if e['kind']=='wave' and e['wave']==1)
   assert [r['observedTick'] for r in fired[:2]]==[anchor-95,anchor-90]
   print('CDQA HOST_RESULT',stats,'EVENTS',ev,flush=True);print('PASS real exact cooldown prediction, reversed-list selection and actual native recovery',flush=True)
  finally:
   c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
