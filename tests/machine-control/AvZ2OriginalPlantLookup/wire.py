from pathlib import Path
import subprocess,os,json,tempfile,sys
D=Path(__file__).resolve().parent;SDK=D.parents[2]/'tools/avz-next/v2rt'
rows=[(10,16,3,6),(20,0,3,6),(30,30,3,6),(40,16,3,5),(50,30,2,4),(60,14,2,1),(70,0,1,1),(80,3,1,1)]
def frame(change='ok'):
 lines=['FRAME 9 100 1 100 -1 500 6 3 1 0 8 0 0']
 lines += [f'P {i} {t} {r} {c} 300 0' for i,t,r,c in rows]
 if change=='bare':return '\n'.join([*lines,'END',''])
 lines += ['GCENTERS 54']+[f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
 lines += ['PRIVATEWAVE 1 500','PW 0 0'+' -1'*49]
 private=[rows[7],*rows[:6],rows[6],(90,0,1,9)]
 if change=='missing-id':private.remove(rows[3])
 if change=='duplicate-id':private.append(private[0])
 if change=='mismatching-type':private[1]=(10,0,3,6)
 if change!='missing-detail':lines += [f'PRIVATEENTITY {len(private)} 0']+[f'PE {i} {t} {r-1} {c-1} 300 0' for i,t,r,c in private]
 if change=='full-grid':lines += ['PRIVATEGRID 9 100 54']+[f'PGCEN {r} {c} {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
 return '\n'.join([*lines,'END',''])
base={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')};base.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1')
orig=dict(base,QA_ORIGINAL_PLANT_LOOKUP='1',PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP='1');results={}
for std in ('c++20','c++23'):
 with tempfile.TemporaryDirectory(prefix='plant-lookup-wire-') as td:
  exe=Path(td)/'trusted';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Werror','-Wall','-Wextra','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
  cases={'original':(orig,frame(),True),'combined-full-grid':(dict(orig,PVZ_AVZ2_ORIGINAL_FULL_GRID='1'),frame('full-grid'),True),'ordinary':(base,frame(),True),'bare-ordinary':({k:v for k,v in base.items() if not k.startswith('PVZ_AVZ2_')},frame('bare'),True),'missing-entity-profile':(dict(orig,PVZ_AVZ2_PRIVATE_ENTITIES='0'),frame(),False),'missing-private-profile':(dict(orig,PVZ_AVZ2_PRIVATE_COMPAT='0'),frame(),False),'missing-coordinates':(dict(orig,PVZ_AVZ2_ORIGINAL_COORDS='0'),frame(),False),'missing-id':(orig,frame('missing-id'),False),'duplicate-id':(orig,frame('duplicate-id'),False),'mismatching-type':(orig,frame('mismatching-type'),False),'missing-detail':(orig,frame('missing-detail'),False)}
  results[std]={}
  for name,(env,wire,ok) in cases.items():
   q=subprocess.run([str(exe)],env=env,input=wire,capture_output=True,text=True,timeout=10);results[std][name]=dict(code=q.returncode,stdout=q.stdout,stderr=q.stderr)
   assert (q.returncode==0)==ok and ('DONE' in q.stdout)==ok and 'OP ' not in q.stdout,(name,q.returncode,q.stdout,q.stderr)
   if name=='combined-full-grid':assert q.stdout.index('ORIGINALFULLGRID 1')<q.stdout.index('ORIGINALPLANTLOOKUP 1')
  print(std,'4 positive, 7 negative',flush=True)
  Path(sys.argv[1]).write_text(json.dumps(results,indent=2))
