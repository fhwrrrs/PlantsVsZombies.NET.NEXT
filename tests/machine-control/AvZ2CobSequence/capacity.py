"""Real C++ worker: seventeen distinct source cells, no seventeenth OP."""
import os,sys,json,tempfile,subprocess
from pathlib import Path
from wire import frame,SDK,D
rows=[(i+1,1+i//4,1+2*(i%4),1) for i in range(17)]
def main(out):
  result={}
  for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory() as t:
      exe=Path(t)/'trusted';subprocess.run([os.environ.get('CXX','g++'),'-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'capacity.cpp'),'-o',str(exe)],check=True)
      env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and k!='QA_CAPACITY_DRAIN'};env['PVZ_AVZ2_COBS']='1';result[std]={}
      for mode in ('reject','drain'):
        current=frame(10,rows)
        if mode=='drain':
          current+=frame(11,[(i,r,c,0) for i,r,c,_ in rows],[(i,'fired',10) for i in range(1,17)])
        p=subprocess.run([str(exe)],input=current,capture_output=True,text=True,timeout=10,env=dict(env,**({'QA_CAPACITY_DRAIN':'1'}if mode=='drain'else {})))
        ops=[l for l in p.stdout.splitlines() if l.startswith('OP ')]
        exp=[f'OP {i} rawcob {r} {c} 2 900' for i,r,c,_ in rows[:16]]
        passed=ops==exp and p.returncode==(2 if mode=='reject'else 0) and ('DONE' in p.stdout)==(mode=='drain')
        if mode=='reject':passed=passed and 'frame operation/pending limit' in p.stderr
        result[std][mode]={'exit':p.returncode,'ops':ops,'stderr':p.stderr,'done':'DONE' in p.stdout,'pass':passed}
        print(std,mode,len(ops),'PASS' if passed else 'FAIL',flush=True)
  Path(out).write_text(json.dumps(result,indent=2))
  if not all(x['pass'] for m in result.values() for x in m.values()):raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1])
