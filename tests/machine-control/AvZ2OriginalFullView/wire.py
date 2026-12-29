from pathlib import Path
import subprocess,os,json,tempfile,sys
D=Path(__file__).resolve().parent; SDK=D.parents[2]/"tools/avz-next/v2rt"
def frame(t,missing=False):
 lines=[f'FRAME 9 {t} 1 100 -1 500 6 3 1 0 0 0 0','GCENTERS 54']
 lines += [f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
 lines += ['PRIVATEWAVE 1 500','PW 0 0'+' -1'*49,'PRIVATEENTITY 0 2']
 lines+=['PZH 101 23 0 1100 3000 3000 10 .2 1 0 0' if missing else f'PZD 101 23 0 1100 3000 3000 10 .2 1 0 0 70 {8-(t-100)} 30 {12-(t-100)} 0 1 80 .5 1 20 80 10 90 1120 80 1110 90','PZD 102 12 1 1100 1000 1000 10 .2 1 0 0 0 0 0 0 0 1 -17 .2 1 10 133 20 80 1110 133 1120 80','END','']
 return '\n'.join(lines)
base={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')};base.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1')
result={}
for std in ('c++20','c++23'):
 tmp=tempfile.TemporaryDirectory(prefix='avz-original-view-wire-');exe=Path(tmp.name)/'trusted';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Werror','-Wall','-Wextra','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
 profiles={'explicit':(dict(base,QA_FULL_VIEW='1',PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='1'),frame(100)+frame(101),True),'unselected_hidden':(base,frame(100),True),'incomplete_native_detail':(dict(base,QA_FULL_VIEW='1',PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='1'),frame(100,True),False),'missing_private':(dict(base,QA_FULL_VIEW='1',PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='1',PVZ_AVZ2_PRIVATE_COMPAT='0'),frame(100),False),'missing_entities':(dict(base,QA_FULL_VIEW='1',PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='1',PVZ_AVZ2_PRIVATE_ENTITIES='0'),frame(100),False),'missing_coordinates':(dict(base,QA_FULL_VIEW='1',PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='1',PVZ_AVZ2_ORIGINAL_COORDS='0'),frame(100),False)}
 result[std]={}
 for label,(env,wire,success) in profiles.items():
  q=subprocess.run([str(exe)],env=env,input=wire,capture_output=True,text=True,timeout=10);result[std][label]=dict(code=q.returncode,stdout=q.stdout,stderr=q.stderr)
  assert (q.returncode==0)==success,(label,q.stdout,q.stderr)
  assert ('DONE' in q.stdout)==success and 'OP ' not in q.stdout,(label,q.stdout,q.stderr)
  assert ('ORIGINALFULLZOMBIES 1' in q.stdout)==(label in ('explicit','incomplete_native_detail'))
 Path(sys.argv[1]).write_text(json.dumps(result,indent=2));tmp.cleanup()
 print(std,'2 positive, 4 negative',flush=True)
