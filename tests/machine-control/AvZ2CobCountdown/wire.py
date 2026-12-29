"""Owned strict wire inputs: current cooldown count never revealed in fog/nonarming."""
from pathlib import Path
import os,tempfile,subprocess,importlib.util
root=Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('host',sdk/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def frame(ready,state,count=None,kind=47):
 p=dict(id=8,type=kind,row=1,col=3,hp=300,asleep=False,cobReady=ready)
 if state is not None:p['cobState']=state
 if count is not None:p['cobStateCountdown']=count
 return dict(epoch=1,tick=100,wave=0,waveStart=None,confirmedNextWaveIn=None,sun=500,rows=5,scene=0,enemiesHidden=False,seeds=[],plants=[p],zombies=[],cobCooldown=True)
cases=[(False,35,500,True),(False,35,0,True),(False,35,3000,True),(False,35,3001,False),(False,35,None,True),
       (False,36,5,False),(False,36,None,True),(True,37,10,False),(True,37,None,True),(False,38,0,False),(None,None,3,False),(None,None,None,True)]
for ready,phase,count,good in cases:
 try:r=list(h._encode(frame(ready,phase,count),[],cobs=True,cob_state=True,cob_countdown=True));assert any(x.startswith('CCNT ') for x in r);ok=True
 except ValueError:ok=False
 assert ok==good,(ready,phase,count,ok)
print('PASS host 12 bounded current countdown/hidden/nonarming cases')
with tempfile.TemporaryDirectory(prefix='avz33-wire-') as t:
 exe=Path(t)/'runner'
 subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
 pre='FRAME 1 100 0 -1 -1 100 5 0 0 0 1 0 0\nP 8 47 1 3 300 0\nCOBS 1\n'
 for ready,phase,count,expected in cases:
  env=dict(os.environ,PVZ_AVZ2_COB_STATE='1',PVZ_AVZ2_COBS='1',PVZ_AVZ2_COB_COUNTDOWN='1')
  body=f'CB 8 {-1 if ready is None else int(ready)}\nCOBSTATE 1\nCSTATE 8 {-1 if phase is None else phase}\nCOBCOUNT 1\nCCNT 8 {-1 if count is None else count}\n'
  r=subprocess.run([str(exe)],input=pre+body+'END\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
  print(ready,phase,count,r.returncode,r.stdout.strip().replace('\n',' | '),flush=True);assert (r.returncode==0)==expected
 base='CB 8 0\nCOBSTATE 1\nCSTATE 8 35\n'
 extras=[(False,base,True),(True,base,False),(False,base+'COBCOUNT 1\nCCNT 8 500\n',False),
         (True,base+'COBCOUNT 1\nCCNT 9 500\n',False),(True,base+'COBCOUNT 2\nCCNT 8 500\nCCNT 8 499\n',False)]
 for flag,body,expected in extras:
  env=dict(os.environ,PVZ_AVZ2_COB_STATE='1',PVZ_AVZ2_COBS='1');env.pop('PVZ_AVZ2_COB_COUNTDOWN',None)
  if flag:env['PVZ_AVZ2_COB_COUNTDOWN']='1'
  r=subprocess.run([str(exe)],input=pre+body+'END\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env);assert (r.returncode==0)==expected
 print('PASS 17 C++ native-wire negotiation and current count visibility cases')
