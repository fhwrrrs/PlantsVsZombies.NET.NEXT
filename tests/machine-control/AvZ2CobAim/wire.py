"""Verify real C++ worker target coordinate encoding in independent synthetic frames."""
import os,subprocess,tempfile,sys,json
from pathlib import Path
D=Path(__file__).resolve().parent; SDK=Path(os.getenv("PVZ_COB_AIM_SDK",D.parents[2]/"tools/avz-next/v2rt"))
def frame(t,acks=()):
    return '\n'.join([f'FRAME 2 {t} 1 10 -1 1500 6 2 0 0 2 0 {len(acks)}',
        'P 11 47 1 3 300 0','P 12 47 5 3 300 0',
        *[f'R {i} {res} {at}' for i,res,at in acks],'COBS 2','CB 11 1','CB 12 1','END'])+'\n'
def main(out):
    result={}
    for std in ('c++20','c++23'):
        with tempfile.TemporaryDirectory() as t:
            exe=Path(t)/'trusted';subprocess.run([os.getenv('CXX','g++'),'-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
            env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')};env['PVZ_AVZ2_COBS']='1'
            p=subprocess.run([str(exe)],input=frame(10)+frame(111,[(1,'fired',10),(2,'fired',110)]),text=True,capture_output=True,env=env,timeout=10)
            ops=[l for l in p.stdout.splitlines() if l.startswith('OP ')]
            expected=['OP 1 rawcob 1 3 2 200','OP 2 wavecob 1 100 5 3 2 200']
            result[std]={'exit':p.returncode,'ops':ops,'done':'DONE' in p.stdout,'diagnostic':p.stderr,'expected':expected,'pass':ops==expected and p.returncode==0 and 'DONE' in p.stdout}
            print(std,result[std],flush=True)
    Path(out).write_text(json.dumps(result,indent=2))
    if not all(r['pass'] for r in result.values()):raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1])
