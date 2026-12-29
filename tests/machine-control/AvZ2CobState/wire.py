"""Strict profile and row validation, self-authored test-only wire."""
from pathlib import Path
import os,tempfile,subprocess,importlib.util
root=Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('host',sdk/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def frame(ready,state=None,kind=47):
 p=dict(id=8,type=kind,row=1,col=3,hp=300,asleep=False,cobReady=ready)
 if state is not None:p['cobState']=state
 return dict(epoch=1,tick=100,wave=0,waveStart=None,confirmedNextWaveIn=None,sun=500,rows=5,scene=0,enemiesHidden=False,seeds=[],plants=[p],zombies=[],cobCooldown=True)
for ready,state,good in [(True,37,True),(False,35,True),(False,36,True),(False,38,True),(False,37,True),(None,None,True),(None,35,False),(True,35,False),(True,None,False),(False,34,False)]:
 try:
  records=list(h._encode(frame(ready,state),[],cobs=True,cob_state=True));assert any(x.startswith('CSTATE ') for x in records);ok=True
 except ValueError:ok=False
 assert ok==good,(ready,state,ok)
print('PASS host phase/visibility validation 10 cases')
with tempfile.TemporaryDirectory(prefix='avz31-wire-') as t:
 exe=Path(t)/'runner'
 subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
 cases=[(True,1,37,True),(True,0,35,True),(True,0,36,True),(True,0,38,True),(True,0,37,True),(True,-1,-1,True),
        (True,-1,35,False),(True,1,35,False),(True,1,-1,False),(True,0,34,False),(True,0,39,False),(False,1,37,False),(True,0,None,False),(False,0,None,True)]
 pre='FRAME 1 100 0 -1 -1 100 5 0 0 0 1 0 0\nP 8 47 1 3 300 0\nCOBS 1\n'
 for flag,ready,state,expected in cases:
  env=dict(os.environ);env.pop('PVZ_AVZ2_COB_STATE',None)
  if flag:env['PVZ_AVZ2_COB_STATE']='1'
  env['PVZ_AVZ2_COBS']='1'
  body=f'CB 8 {ready}\n'+(f'COBSTATE 1\nCSTATE 8 {state}\n' if state is not None else '')
  r=subprocess.run([str(exe)],input=pre+body+'END\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
  print(flag,ready,state,r.returncode,r.stdout.strip().replace('\n',' | '),flush=True);assert (r.returncode==0)==expected
 for body in ['CB 8 0\nCOBSTATE 1\nCSTATE 9 35\n','CB 8 0\nCOBSTATE 2\nCSTATE 8 35\nCSTATE 8 36\n']:
  env=dict(os.environ,PVZ_AVZ2_COB_STATE='1',PVZ_AVZ2_COBS='1')
  r=subprocess.run([str(exe)],input=pre+body+'END\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
  assert r.returncode!=0
 print('PASS 16 C++ native-wire phase negotiation/visibility cases')
