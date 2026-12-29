import os
from pathlib import Path
import subprocess,tempfile,json,os
D=Path(__file__).resolve().parent;SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk56/tools/avz-next/v2rt')))
env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')}
env.update(PVZ_AVZ2_BOARD_KEYS='1',PVZ_AVZ2_BOARD_MOUSE='1')
def frame(t,keys,mouse,acks=()):
 a=[f"FRAME 9 {t} 0 -1 25 100 6 2 0 1 0 0 {len(acks)}","S 1 1 1 0"]
 a+= [f'R {i} {status} {when}' for i,status,when in acks]
 a += [f"BOARDKEYS {len(keys)}", *[f"BK {k}" for k in keys]]
 a += [f"BOARDMOUSE {len(mouse)}", *[f"BM {k} {r} {c}" for k,r,c in mouse]]
 return "\n".join([*a,"END",""])
wire=frame(10,[81,87],[(81,3,460),(87,4,240)])+frame(11,[],[],[(1,'planted',11),(2,'planted',11)])
bad=frame(10,[81],[(81,-1,-1)])
result={}
for std in ('c++20','c++23'):
 with tempfile.TemporaryDirectory(dir=D,prefix='self-key-') as tmp:
  exe=Path(tmp)/'self-key'
  subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(D),'-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'key_fixture.cpp'),'-o',str(exe)],check=True)
  run=subprocess.run([str(exe)],env=env,input=wire,text=True,capture_output=True)
  assert run.returncode==0,(run.stdout,run.stderr)
  assert 'KEYTRIG 2 81 87' in run.stdout and 'OP 1 card 1 3 5\nOP 2 card 1 4 2' in run.stdout and run.stdout.endswith('DONE\n'),run.stdout
  neg=subprocess.run([str(exe)],env=env,input=bad,text=True,capture_output=True)
  assert neg.returncode!=0 and 'OP ' not in neg.stdout and 'no observed in-lawn mouse' in neg.stderr,(neg.stdout,neg.stderr)
  disabled=subprocess.run([str(exe)],env={k:v for k,v in env.items() if not k.startswith('PVZ_AVZ2_')},input='',text=True,capture_output=True)
  assert disabled.returncode!=0 and 'requires startup' in disabled.stderr,disabled.stderr
  result[std]={'valid':{'return':run.returncode,'stdout':run.stdout,'stderr':run.stderr},'invalid_mouse':{'return':neg.returncode,'stdout':neg.stdout,'stderr':neg.stderr},'no_opt_in':{'return':disabled.returncode,'stdout':disabled.stdout,'stderr':disabled.stderr}}
  print(std, 'key event per-key coordinates and rounding PASS, invalid/no-opt-in rejected',flush=True)
(D/'key-fixture-evidence.json').write_text(json.dumps(result,indent=2))
