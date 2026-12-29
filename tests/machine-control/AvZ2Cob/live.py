"""Phase8 real software GL pool fixture; original source is read in temp only."""
import pathlib,sys,tempfile,os,collections,subprocess,hashlib,zipfile,re,time
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/machine-control/CobSmoke'))
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
# import explicitly by path to avoid ambiguously named check.py
import importlib.util
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
# CobSmoke's check imports PoolSmoke check (not this file)
sys.path.remove(str(ROOT/'tests/machine-control/CobSmoke'))
pool=load('poolfixture',ROOT/'tests/machine-control/PoolSmoke/check.py')
sys.modules['check']=pool
cobs=load('cobfixture',ROOT/'tests/machine-control/CobSmoke/check.py')
host=load('hostphase8',ROOT/'tools/avz-next/v2rt/host.py')
def run(gamedir,driver,dotnet,ref,mode):
 game=pathlib.Path(gamedir).resolve(); driver=pathlib.Path(driver).resolve()
 with tempfile.TemporaryDirectory(prefix='avz8-pool-') as d:
  d=pathlib.Path(d);exe=d/'test'
  src=[pathlib.Path(__file__).with_name('native.cpp')]
  if mode=='original':
   with zipfile.ZipFile(ref) as z:
    n=next(x for x in z.namelist() if x.endswith('/tutorial/07connect_time.md'))
    blocks=re.findall(rb'(?ms)^\x60\x60\x60(?:C\+\+|cpp|c\+\+)\s*\n(.*?)^\x60\x60\x60',z.read(n))
   b=blocks[0];orig=d/'original.cpp';orig.write_bytes(b)
   print('ORIGINAL whole tutorial block bytes',len(b),'sha',hashlib.sha256(b).hexdigest(),flush=True)
   companion=d/'companion.cpp';companion.write_text('''#include "avz.h"
AOnBeforeTick(if(AvZNext::Pending()==0 && AGetMainObject()->GameClock()>2200) AvZNext::RequestStop());
''')
   src=[orig,companion]
  subprocess.run(['g++','-std=c++20','-pedantic-errors','-include','avz.h','-I',str(ROOT/'tools/avz-next/v2rt/include'),str(ROOT/'tools/avz-next/v2rt/entry.cpp'),*map(str,src),'-o',str(exe)],check=True)
  c=cobs.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves'),'--isolated-pool-fixture'],cwd=game,version=2)
  records=[]
  def trace(r):
   if r['kind'] in ('ack','queued'):
    records.append(r);print('COBQA',r,flush=True)
  try:
   pool.setup_pool(c)
   result=host.run_live(c,exe,timeout=190,poll_interval=.001 if mode=='original' else .01,trace=trace,cobs=True,fight_hooks=mode=='original')
   print('HOST_RESULT',result,flush=True)
   ev=c.ask('events',0)
   print('EVENTS',ev,flush=True)
   ack=[r for r in records if r['kind']=='ack' and r['op']!='collectcfg'];q=[r for r in records if r['kind']=='queued']
   if mode=='original':
    print('ORIGINAL_RESULT',ack,flush=True)
    assert any(r['op']=='rawcob' and r['result']=='fired' for r in ack),ack
    # source includes a real card, report actual confirmation or sampled miss separately
    assert any(r['op']=='card' and r['result']=='planted' for r in ack),ack
   else:
    assert sum(x['result']=='fired' for x in ack)==4 and all(x['result'] in ('fired','expired-observation') for x in ack),ack
    anchor=next(x['tick'] for x in ev['events'] if x['kind']=='wave' and x['wave']==1)
    assert ack[0]['observedTick']==anchor-95,(anchor,ack)
   print('PASS',mode,flush=True)
  finally:
   c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
