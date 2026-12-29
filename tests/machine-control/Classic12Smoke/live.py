"""Actual original classic12 input (exact user archive); explicit natural-roster port.
Only reviewed source executes as a static exporter inside verified private isolation.
Game consumes the validated data plan, not the C++ binary.
"""
from pathlib import Path
import collections,hashlib,importlib.util,os,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/avz-next'));sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
import host
from check import wait

def load(n,p):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
iso=load('original_gate',ROOT/'tests/machine-control/AvZ1OriginalGate/check.py')
trace=load('classic_trace',ROOT/'tests/machine-control/CobSmoke/check.py')

def export(archive,tmp):
 source=iso.originals(archive)['classic12.cpp']
 sdk=ROOT/'tools/avz-next'; temp=tmp/'private';temp.mkdir();(temp/'include').mkdir()
 for rel,digest in {'include/avz.h':'7746a9ac9003c445e3da3fca62fa4bb935ca3aabf6a47f0da1c3b7f780e7c6c9','entry.cpp':'6afcab5580303a132c0edcea864267715ecb955fcd6b2c3d005f8f30c0a22197'}.items():
  data=(sdk/rel).read_bytes();assert hashlib.sha256(data).hexdigest()==digest,rel
  (temp/rel).write_bytes(data)
 common=[iso.tool('g++'),'-std=c++17','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(temp/'include')]
 for opt,name in (([], 'default'),(['-DPVZ_NEXT_NATURAL_ROSTER_PORT'],'natural')):
  obj=temp/(name+'.o');exe=temp/name
  iso.command([*common,*opt,'-c','-x','c++','-','-o',str(obj)],temp,source)
  iso.command([*common,*opt,str(temp/'entry.cpp'),str(obj),'-static','-o',str(exe)],temp)
  iso.verify_static(exe,temp)
 print('PASS exact reviewed source statically compiled in default and explicit port modes; not executed',flush=True)
 try:iso.probe_isolation(temp)
 except RuntimeError as e:
  print('EXACT ORIGINAL EXPORT BLOCKED:',e,flush=True)
  # No unisolated execution: read the exact source with a restricted QA parser.
  if os.environ.get('AVZ_QA_DECLARATIVE_ONLY')!='1':raise
  from source_data import read_source_plan
  plan=read_source_plan(source,host)
  print('QA DATA ONLY: read exact source with restricted data parser; original C++ binary NOT executed',flush=True)
  return plan
 for name in ('default','natural'):
  code,out,err=iso.isolated(temp/name)
  if name=='default':assert code==2 and not out and 'research-only-prescribed-roster' in err,(code,out,err)
  else:
   assert code==0 and not err,(code,out,err)
   p=tmp/'plan.txt';p.write_text(out,encoding='ascii');plan=host.read_plan(p)
   counts=collections.Counter(o.verb for o in plan.operations)
   assert counts=={'boundfire':41,'boundrecover':12,'card':1,'list':1},counts
   assert plan.repeat=='main' and len(plan.deck)==10 and len(plan.natural_roster)==11,plan
   print('PASS actual original SHA',hashlib.sha256(source).hexdigest(),'explicit port plan counts',counts,flush=True)
   return plan

def run(archive,game,driver,dotnet):
 game=game.resolve();driver=driver.resolve()
 with tempfile.TemporaryDirectory(prefix='avz11-classic12-') as t:
  tmp=Path(t);plan=export(archive,tmp)
  try:host.drive_rounds(None,plan,1,timeout=1)
  except ValueError as e:assert 'explicit natural roster' in str(e)
  else:raise AssertionError('unapproved natural roster port')
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-classic12-fixture'],cwd=game,version=2)
  try:
   def observe(read,result):
    rows=result['receipts'];state=result['last'];print('CLASSICQA RECEIPTS',rows,flush=True)
    counts=collections.Counter(r['result'] for r in rows)
    print('CLASSICQA counts',counts,'native wave',state.get('wave'),flush=True)
    # Record same board through actual transition/loss, not just last scheduled action.
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
     r=read('roundstate')
     if r.get('fightEnd') or not r.get('active'):
      print('CLASSICQA terminal',r,flush=True);return
     time.sleep(.15)
    raise TimeoutError('native terminal phase not observed')
   res=host.drive_rounds(c,plan,1,timeout=1050,after_round=observe,allow_rejected_receipts=True,allow_natural_roster_port=True)
   assert len(res)==1 and len(res[0]['receipts'])==55,res
   print('CLASSICQA complete scheduled operation ledger (does not by itself establish victory)',len(res[0]['receipts']),flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':
 if len(sys.argv)!=5:raise SystemExit('archive game-directory driver dotnet')
 run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
