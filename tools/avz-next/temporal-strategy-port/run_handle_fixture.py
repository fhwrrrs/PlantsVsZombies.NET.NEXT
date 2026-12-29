from pathlib import Path
import tempfile,subprocess,json,os
D=Path(__file__).resolve().parent
SDK=Path(os.environ.get('PVZ_TEMPORAL_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk62/tools/avz-next/v2rt')))
env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and not k.startswith('PVZ_TEMPORAL_')}
env.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1')
def frame(t,old=False,bad_grid=False):
 lines=[f"FRAME 9 {t} 1 100 -1 500 6 3 0 0 0 0 0","GCENTERS 54"]
 lines += [f"GCEN {r} {c} 1 {137+80*c+(1 if bad_grid and r==6 and c==9 else 0)} {120+85*(r-1)}" for r in range(1,7) for c in range(1,10)]
 lines += ["PRIVATEWAVE 1 500","PW 0 0"+" -1"*49,"PRIVATEENTITY 0 2"]
 # synthetic actual-wire values, including offscreen and full details.
 if old:lines += ["PZH 101 23 0 1100 3000 3000 10 .2 1 0 0"]
 else:lines += [f"PZD 101 23 0 1100 3000 3000 10 .2 1 0 0 70 {8-(t-100)} 30 {12-(t-100)} 0 1 80 .5 1 20 80 10 90 1120 80 1110 90"]
 lines += ["PZD 102 12 1 1100 1000 1000 10 .2 1 0 0 0 0 0 0 0 1 165 .2 1 10 133 20 80 1110 133 1120 80"]
 return '\n'.join([*lines,'END',''])
wire=frame(100)+"MOTION_RESULT 100 102 0\n"+frame(101)+"MOTION_RESULT 101 102 3\nMX 1100\nMX 1099\nMX 1098\n"
rows={}
for std in ('c++20','c++23'):
 with tempfile.TemporaryDirectory(dir=D,prefix='self-handle-') as t:
  exe=Path(t)/'self'
  subprocess.run(['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(D),'-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'handle_fixture.cpp'),'-o',str(exe)],check=True)
  def run(w):return subprocess.run([str(exe)],env=env,input=w,text=True,capture_output=True,timeout=10)
  ok=run(wire);assert ok.returncode==0 and 'MOTION 102 2' in ok.stdout and 'OP ' not in ok.stdout and ok.stdout.endswith('DONE\n'),(ok.stdout,ok.stderr)
  malformed=run(frame(100)+'MOTION_RESULT 100 999 0\n');assert malformed.returncode!=0 and 'DONE' not in malformed.stdout and 'invalid private motion response' in malformed.stderr,(malformed.stdout,malformed.stderr)
  wrong_grid=run(frame(100,bad_grid=True));assert wrong_grid.returncode!=0 and 'frame value out of range or duplicate' in wrong_grid.stderr and 'DONE' not in wrong_grid.stdout,(wrong_grid.stdout,wrong_grid.stderr)
  bad=run(frame(100,True));assert bad.returncode!=0 and 'native private zombie details unavailable' in bad.stderr and 'DONE' not in bad.stdout,(bad.stdout,bad.stderr)
  env.pop('PVZ_AVZ2_ORIGINAL_COORDS'); no_profile=run(frame(100));env['PVZ_AVZ2_ORIGINAL_COORDS']='1'
  assert no_profile.returncode!=0 and 'explicit --original-lawn-coordinates' in no_profile.stderr
  rows[std]={n:dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr) for n,q in [('complete',ok),('old_details_missing',bad),('malformed_motion',malformed),('wrong_grid',wrong_grid),('missing_profile',no_profile)]}
  print(std,'private full view + stable handle + 2 conditional prediction wires, no fake action; missing details rejected',flush=True)
(D/'handle-evidence.json').write_text(json.dumps(dict(scope='synthetic wire for own helper, no third party execution',sdk_commit='ca1995bfb04a7002effdf83301a6539f4de1a9d6',runs=rows),indent=2))
