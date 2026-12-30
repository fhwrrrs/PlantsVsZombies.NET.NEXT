"""First-party synthetic worker protocol only; not a native game timing claim."""
from pathlib import Path
import subprocess,os,json,tempfile,sys
R=Path(__file__).parent
SDK=R.parents[2]/'tools/avz-next/v2rt'
base={k:v for k,v in os.environ.items() if not k.startswith(('PVZ_AVZ2_','QA_'))}
base.update(PVZ_AVZ2_PLANT_EFFECTS='1',PVZ_AVZ2_ORIGINAL_ASH_TIMING='1')
I=(40,14,1,1,300,0); D=(41,15,6,9,300,0)
def f(t,plants=(),acks=(),effects=(),w=None,a=None):
 w=(1 if t<150 else 2) if w is None else w
 a=(100 if w==1 else 150) if a is None else a
 x=[f'FRAME 9 {t} {w} {a} -1 500 6 3 0 2 {len(plants)} 0 {len(acks)}','S 1 14 1 0','S 2 15 1 0']
 x += ['P '+' '.join(map(str,p)) for p in plants]
 x += ['R '+' '.join(map(str,p)) for p in acks]
 x += [f'EFFECTS {len(effects)}']+['EF '+' '.join(map(str,p)) for p in effects]
 return '\n'.join(x+['END',''])
def reg(t,r=1):return f'ASH_TIMING_RESULT {t} {r} registered {100-(t-100)} {100-(t-100)}\n'
def apply(t,r=1,before=9):return f'ASH_TIMING_RESULT {t} {r} corrected {before} 10\n'
first=f(100); ack=(1,'planted',100)
e={}
for std in ('c++20','c++23'):
 with tempfile.TemporaryDirectory() as tmp:
  exe=Path(tmp)/'q'
  subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(R/'wire.cpp'),'-o',str(exe)],check=True)
  def run(mode,data,diag=None,regs=1,applies=1):
   p=subprocess.run([str(exe)],input=data,env=dict(base,QA_ASH_DEEP=mode),text=True,capture_output=True,timeout=8)
   assert p.stdout.count('ASH_TIMING_REGISTER ')==regs and p.stdout.count('ASH_TIMING_APPLY ')==applies,(mode,p)
   if diag is None:assert p.returncode==0 and 'DONE' in p.stdout and 'ASH_DEEP_OK' in p.stderr,(mode,p)
   else:assert p.returncode==2 and 'DONE' not in p.stdout and diag in p.stderr,(mode,p)
   return dict(exit=p.returncode,stdout=p.stdout,stderr=p.stderr)
  results={};e[std]=results
  two=f(101,[I,D],[ack,(2,'planted',100)])+reg(101)+reg(101,2)
  results['dual-across-wave-duplicate-frame']=run('dual',first+two+f(101,[I,D])+f(102,[I,D])+f(150,[I,D])+f(191,[I,D])+apply(191)+apply(191,2)+f(201,[],effects=[(1,40,14,1,1,200),(2,41,15,6,9,200)])+f(205),regs=2,applies=2)
  b=f(101,[I],[ack])+f(102,[I])+f(103,[I])
  results['edge-three']=run('edge3',first+b+reg(103)+f(193,[I])+apply(193,1,7)+f(203,[],effects=[(1,40,14,1,1,202)])+f(205))
  results['edge-four']=run('edge4',first+b+f(104,[I]),'one recent unambiguous',regs=0,applies=0)
  results['stop-with-unfinished']=run('early-stop',first+f(101,[I],[ack])+reg(101)+f(102,[I]),'script stopped before actual plant effect verification',applies=0)
  results['changed-wave-anchor']=run('normal',first+f(101,[I],[ack])+reg(101)+f(102,[I],a=99),'changed wave anchor',applies=0)
 print(std,len(results),'PASSED',flush=True)
Path(sys.argv[1]).write_text(json.dumps(e,indent=2))
