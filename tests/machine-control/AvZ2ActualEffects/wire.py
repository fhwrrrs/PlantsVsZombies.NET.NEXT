from pathlib import Path
import os,tempfile,subprocess
root=Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
with tempfile.TemporaryDirectory(prefix='avz26-wire-') as t:
 exe=Path(t)/'runner'
 subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
 pre='FRAME 1 100 0 -1 -1 100 5 0 0 0 0 0 0\n'
 cases=[(True,'EFFECTS 1\nEF 1 8 14 1 1 100\n',True),(False,'EFFECTS 1\nEF 1 8 14 1 1 100\n',False),
        (True,'',False),(True,'EFFECTS 1\nEF 2 8 14 1 1 100\n',False),
        (True,'EFFECTS 1\nEF 1 8 14 1 1 101\n',False),(True,'EFFECTS 1\nEF 1 8 0 1 1 100\n',False),
        (True,'EFFECTS 1\nEF 1 8 14 6 1 100\n',False)]
 for flag,data,expected in cases:
  env=dict(os.environ);env.pop('PVZ_AVZ2_PLANT_EFFECTS',None)
  if flag:env['PVZ_AVZ2_PLANT_EFFECTS']='1'
  r=subprocess.run([str(exe)],input=pre+data+'END\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
  print(flag,repr(data),r.returncode,r.stdout.strip().replace('\n',' | '),flush=True)
  assert (r.returncode==0)==expected
 print('PASS 7 actual-effect wire validation cases')
