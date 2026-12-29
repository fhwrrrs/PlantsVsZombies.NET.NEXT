"""Standalone COST opt-in: malformed, omitted, duplicate and unrequested values."""
from pathlib import Path
import os,subprocess,tempfile
root=Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
with tempfile.TemporaryDirectory(prefix='avz23-price-proto-') as folder:
 exe=Path(folder)/'worker'
 subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
 pre='FRAME 1 1 0 -1 -1 150 5 0 0 1 0 0 0\nS 1 0 1 0\n'
 cases=[(True,'COST 1\nCS 1 100\n',True),(False,'COST 1\nCS 1 100\n',False),(True,'',False),
        (True,'COST 2\nCS 1 100\nCS 1 100\n',False),(True,'COST 1\nCS 2 100\n',False),
        (True,'COST 1\nCS 1 100001\n',False),(True,'COST 1\nCS 1 -1\n',False)]
 for flag,data,expected in cases:
  env=dict(os.environ);env.pop('PVZ_AVZ2_SEED_COST',None)
  if flag:env['PVZ_AVZ2_SEED_COST']='1'
  r=subprocess.run([str(exe)],input=pre+data+'END\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
  print(flag,repr(data),r.returncode,r.stdout.strip().replace('\n',' | '),flush=True)
  assert (r.returncode==0)==expected,(flag,data,r.stdout)
 print('PASS 7 independent wire price cases')
