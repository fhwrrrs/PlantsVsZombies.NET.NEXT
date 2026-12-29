import pathlib,sys,tempfile,subprocess,importlib.util,itertools
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
spec=importlib.util.spec_from_file_location('trace',ROOT/'tests/machine-control/CobSmoke/check.py');trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
spec=importlib.util.spec_from_file_location('processor_host',ROOT/'tools/avz-next/v2rt/host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def classification(g,G,Z,F,B):
 if g:return 0 if G or Z and (F or B) else 1
 if G:return 0 if Z or F or B else 2
 return (3 if Z else 2) if F or B else 4

def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt';here=pathlib.Path(__file__).resolve().parent
 with tempfile.TemporaryDirectory(prefix='avz15-processor-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture';p=tmp/'profiles';common=['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include')]
  subprocess.run([*common,str(here/'profiles.cpp'),'-o',str(p)],check=True)
  rows=subprocess.check_output([str(p)],text=True).splitlines();assert len(rows)==243
  for row in rows:
   n,actual=map(int,row.split());v=n;facts=[]
   for _ in range(5):facts.append(v%3);v//=3
   possible={classification(*bits) for bits in itertools.product((False,True),repeat=5) if all(f==2 or bool(f)==b for f,b in zip(facts,bits))}
   expected=next(iter(possible)) if len(possible)==1 else -1
   assert actual==expected,(facts,actual,expected)
  print('PASS all 243 tri-state public roster cases, including five known profiles and ambiguous unknowns',flush=True)
  subprocess.run([*common,str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-processor-fixture'],cwd=game,version=2)
  try:
   projected={};preview=[]
   def record(r):
    if r['kind']=='preview-roster':preview.append(r['types']);print('PROCESSORQA preview',r,flush=True)
    if r['kind']=='frame':
     f=r['frame']
     for z in f['zombies']:
      if z['type']!=0 or z.get('geometry') is None:continue
      for p in f['plants']:
       if p['type']!=3 or p['row']!=z['row'] or p.get('geometry') is None:continue
       g,h=z['geometry'],p['geometry'];a=g['effectiveAttackLeft'];b=h['effectiveDefenseLeft']
       projected[(f['tick'],z['id'],p['id'])]=min(a+g['effectiveAttackWidth'],b+h['effectiveDefenseWidth'])-max(a,b)
   info=host.run_live(c,exe,timeout=150,max_frames=4000,poll_interval=.01,trace=record,preview_roster=True,select_cards=True,zombie_geometry=True,plant_geometry=True)
   native={}
   while not c.traces.empty():
    x=c.traces.get_nowait().split()
    if x[:2]==['POOLQA','geom']:native[tuple(map(int,x[2:5]))]=int(x[5])
   common=set(native)&set(projected);assert len(common)>=20,len(common)
   diff=[(k,native[k],projected[k]) for k in common if native[k]!=projected[k]];assert not diff,diff[:10]
   negative=sum(native[k]<0 for k in common);positive=sum(native[k]>=20 for k in common);assert negative>=10 and positive>=10,(negative,positive)
   print('PASS actual native exact same-tick rectangle overlap',len(common),'negative',negative,'criterion positive',positive,'max delta 0',info,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
