"""Five-row flat and roof DSL runtime; malformed packed target must emit no operation."""
import os,sys,json,tempfile,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent; SDK=Path(os.environ.get("PVZ_COB_DSL_SDK",D.parents[2]/"tools/avz-next/v2rt"))
def frame(t,scene,acks=()):
    return '\n'.join([f'FRAME 2 {t} 1 10 -1 1500 5 {scene} 0 0 2 0 {len(acks)}','P 11 47 5 6 300 0','P 12 47 1 2 300 0',
        *[f'R {i} {res} {at}' for i,res,at in acks],'COBS 2','CB 11 1','CB 12 1','END'])+'\n'
def main(out):
  result={}
  for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory() as t:
      exe=Path(t)/'trusted';subprocess.run([os.environ.get("CXX","g++"),"-std="+std,"-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(D/"wire.cpp"),"-o",str(exe)],check=True)
      env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")};env['PVZ_AVZ2_COBS']='1'
      result[std]={}
      for mode in ('invalid','flat','roof'):
        scene=4 if mode=='roof' else 0
        native_ack_tick=35
        wire=frame(23,scene)+frame(35,scene)+frame(420,scene,[(1,'fired',native_ack_tick),(2,'fired',native_ack_tick)])
        if mode=='invalid':wire=frame(23,scene)+frame(35,scene)
        p=subprocess.run([str(exe)],input=wire,capture_output=True,text=True,env=dict(env,QA_COB_DSL=mode),timeout=10)
        ops=[x for x in p.stdout.splitlines() if x.startswith('OP ')]
        expected={'invalid':[],'flat':['OP 1 rawcob 1 2 1 886','OP 2 rawcob 5 6 2 886'],'roof':['OP 1 roofcob 35 1 2 2 886 12','OP 2 roofcob 35 5 6 4 886 11']}[mode]
        passed=ops==expected and p.returncode==(2 if mode=='invalid' else 0) and ('DONE' in p.stdout)==(mode!='invalid')
        if mode=='invalid':passed=passed and 'outside native board' in p.stderr
        result[std][mode]={'exit':p.returncode,'ops':ops,'stderr':p.stderr,'done':'DONE' in p.stdout,'pass':passed}
        print(std,mode,result[std][mode],flush=True)
  Path(out).write_text(json.dumps(result,indent=2))
  if not all(x['pass'] for v in result.values() for x in v.values()):raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1])
