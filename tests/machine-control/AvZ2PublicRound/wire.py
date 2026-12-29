from pathlib import Path
import os,tempfile,subprocess
root=Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
with tempfile.TemporaryDirectory(prefix='avz34-round-wire-') as t:
 exe=Path(t)/'own'
 subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
 pre='FRAME 1 100 0 -1 -1 100 5 0 0 0 0 0 0\n'
 for flag,round_,expected in [(True,0,True),(True,99,True),(True,-1,True),(True,-2,False),(True,2147483648,False),(True,None,False),(False,0,False),(False,None,True)]:
  env=dict(os.environ);env.pop('PVZ_AVZ2_SURVIVAL_ROUND',None)
  if flag:env['PVZ_AVZ2_SURVIVAL_ROUND']='1'
  body='' if round_ is None else f'SURVROUND {round_}\n'
  r=subprocess.run([str(exe)],input=pre+body+'END\n',env=env,text=True,capture_output=True)
  print(flag,round_,r.returncode,r.stdout.strip().replace('\n',' | '),r.stderr,flush=True);assert (r.returncode==0)==expected
 print('PASS 8 public round negotiation/native non-survival/overflow cases')
