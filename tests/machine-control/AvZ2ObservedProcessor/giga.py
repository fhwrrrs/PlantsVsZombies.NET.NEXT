"""Synthetic own wire assertion; not a real native encounter."""
import pathlib,subprocess,tempfile,os
root=pathlib.Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
with tempfile.TemporaryDirectory() as t:
 e=pathlib.Path(t)/'giga';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(e)],check=True)
 for hidden in (False,True):
  frame='FRAME 2 100 1 10 -1 1500 6 '+('3 1 0 0 0 0\n' if hidden else '2 0 0 0 4 0\nZ 1 32 1 600 100\nZ 2 32 1 610 200\nZ 3 32 2 620 50\nZ 4 0 1 630 900\n')+'END\n'
  r=subprocess.run([str(e)],input=frame,text=True,capture_output=True,timeout=5,env={});assert r.returncode==0 and r.stdout.splitlines()==['READY 1','DONE'],(r.stdout,r.stderr)
  print('PASS synthetic current visible Giga aggregate' if not hidden else 'PASS synthetic hidden Giga aggregate unknown')
