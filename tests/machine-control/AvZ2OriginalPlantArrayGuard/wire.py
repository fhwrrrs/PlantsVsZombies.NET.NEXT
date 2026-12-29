from pathlib import Path
import subprocess,os,json,tempfile,sys
D=Path(__file__).resolve().parent;SDK=D.parents[2]/'tools/avz-next/v2rt'
def frame(t,private):
 rows=[(10,0,1,1),(20,3,2,2)] if t==100 else [(20,3,2,2)]
 lines=[f'FRAME 9 {t} 1 100 -1 500 6 2 0 0 {len(rows)} 0 0']+[f'P {i} {typ} {r} {c} 300 0' for i,typ,r,c in rows]
 if private:lines+=['GCENTERS 54']+[f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]+['PRIVATEWAVE 1 500','PW 0 0'+' -1'*49,f'PRIVATEENTITY {len(rows)} 0']+[f'PE {i} {typ} {r-1} {c-1} 300 0' for i,typ,r,c in rows]
 return '\n'.join([*lines,'END',''])
base={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')};orig=dict(base,PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1',PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP='1',QA_ORIGINAL_PLANT_LOOKUP='1');res={}
for std in ('c++20','c++23'):
 with tempfile.TemporaryDirectory(prefix='plant-guard-wire-') as td:
  exe=Path(td)/'trusted';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Werror','-Wall','-Wextra','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
  res[std]={}
  for n,env,private in [('original',orig,True),('ordinary',base,False)]:
   q=subprocess.run([str(exe)],env=env,input=frame(100,private)+frame(101,private),capture_output=True,text=True,timeout=10)
   res[std][n]=dict(code=q.returncode,stdout=q.stdout,stderr=q.stderr);assert q.returncode==0 and 'DONE' in q.stdout and 'OP ' not in q.stdout,(n,q.returncode,q.stdout,q.stderr)
  print(std,'2 actual-runner wire modes, guarded stale access + ordinary historical snapshot',flush=True)
  Path(sys.argv[1]).write_text(json.dumps(res,indent=2))
