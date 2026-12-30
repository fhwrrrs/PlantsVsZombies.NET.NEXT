"""Real SDK repair lifecycle; synthetic board observations, no game mutation."""
import os,sys,json,subprocess,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;SDK=Path(os.environ.get('PVZ_COB_REPAIR_SDK',D.parents[2]/'tools/avz-next/v2rt'))
def frame(t,cob=10,ready=1,cd=0,acks=()):
    p=[] if cob is None else [f'P {cob} 47 1 3 300 0']
    ob=[] if cob is None else [f'CB {cob} {ready}']
    cc=[] if cob is None else [f'CC {cob} {cd}']
    return '\n'.join([f'FRAME 2 {t} 1 10 -1 1500 5 0 0 2 {len(p)} 0 {len(acks)}','S 1 34 1 0','S 2 47 1 0',*p,*[f'R {i} {s} {at}' for i,s,at in acks],f'COBS {len(p)}',*ob,f'COBCD {len(p)}',*cc,'COST 2','CS 1 100','CS 2 500','END'])+'\n'
def main(out):
    base=frame(10)
    w={'stopped-before-launch':base+frame(11)+frame(12),
       'shot-refused':base+frame(11,acks=[(1,'cursor-busy',10)])+frame(12)+frame(13),
       'replaced':base+frame(11,11,acks=[(1,'fired',10)])+frame(12,11)+frame(13,11),
       'lost':base+frame(11,None,acks=[(1,'fired',10)])+frame(12,None)+frame(13,None),
       'cancel':base+frame(11,ready=0,cd=500,acks=[(1,'fired',10)])+frame(12)+frame(13),
       'unknown-cooldown':base+frame(11,ready=0,cd=-1,acks=[(1,'fired',10)])+frame(12,ready=0,cd=-1)+frame(215,ready=0,cd=-1)+frame(216,ready=0,cd=-1)+frame(217,11)+frame(218,11)+frame(219,11)}
    result={}
    for std in ('c++20','c++23'):
      with tempfile.TemporaryDirectory() as t:
        exe=Path(t)/'trusted';subprocess.run([os.environ.get('CXX','g++'),'-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
        env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')};env.update(PVZ_AVZ2_COBS='1',PVZ_AVZ2_COB_CD='1',PVZ_AVZ2_COB_REPAIR='1');result[std]={}
        for mode,wire in w.items():
          p=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,env=dict(env,QA_REPAIR_MODE=mode),timeout=10)
          ops=[l for l in p.stdout.splitlines() if l.startswith('OP ')]
          expect=[] if mode=='stopped-before-launch' else ['OP 1 rawcob 1 3 2 800']
          ok=p.returncode==0 and 'DONE'in p.stdout and ops==expect
          if mode=='unknown-cooldown':ok=ok and 'UNKNOWN_COOLDOWN_NO_SHOVEL'in p.stderr
          result[std][mode]={'exit':p.returncode,'ops':ops,'done':'DONE'in p.stdout,'stderr':p.stderr,'pass':ok}
          print(std,mode,result[std][mode],flush=True)
    Path(out).write_text(json.dumps(result,indent=2))
    if not all(t['pass'] for m in result.values() for t in m.values()):raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1])
