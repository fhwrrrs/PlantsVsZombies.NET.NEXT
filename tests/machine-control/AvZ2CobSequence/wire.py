"""Independent actual C++ worker sequence/capacity/lifecycle boundary regression."""
import os,subprocess,tempfile,sys,json
from pathlib import Path
D=Path(__file__).resolve().parent; SDK=D.parents[2]/"tools/avz-next/v2rt"
def frame(t,plants,acks=()):
    return "\n".join([f'FRAME 2 {t} 1 10 -1 1500 6 2 0 0 {len(plants)} 0 {len(acks)}',
        *[f'P {i} 47 {r} {c} 300 0' for i,r,c,_ in plants],*[f'R {i} {res} {at}' for i,res,at in acks],
        f'COBS {len(plants)}',*[f'CB {i} {ready}' for i,_,__,ready in plants],'END'])+'\n'
def main(out):
    rows=[(30,5,3,1),(10,1,3,1),(20,3,3,1)]
    replacement=[(40,2,6,1),(11,1,3,1),(20,3,3,0)]
    wires={
      'sequence':frame(10,rows)+frame(11,rows)+frame(12,replacement,[(1,'cursor-busy',10),(2,'fired',10),(3,'cancelled',10)])+frame(13,[],[(4,'fired',12)]),
      'unknown_ack':frame(10,rows)+frame(11,rows,[(7,'fired',10)]),
      'repeat_ack':frame(10,rows)+frame(11,rows)+frame(12,replacement,[(1,'fired',10),(1,'fired',10)]),
      'pending_ack':frame(10,rows)+frame(11,rows,[(1,'pending',10)]),
      'disconnect':frame(10,rows)
    }
    result={}
    for std in ('c++20','c++23'):
      with tempfile.TemporaryDirectory() as t:
        exe=Path(t)/"worker"
        subprocess.run([os.environ.get("CXX","g++"),"-std="+std,"-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(D/"wire.cpp"),"-o",str(exe)],check=True)
        env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")};env["PVZ_AVZ2_COBS"]="1"
        result[std]={}
        for name,data in wires.items():
          p=subprocess.run([str(exe)],input=data,env=env,capture_output=True,text=True,timeout=10)
          ops=[x for x in p.stdout.splitlines() if x.startswith("OP ")]
          expected=(name=="sequence")
          passed=p.returncode==(0 if expected else 2) and ('DONE' in p.stdout)==expected
          expected_ops=['OP 1 rawcob 1 3 1 50','OP 2 rawcob 3 3 2 950','OP 3 rawcob 5 3 3 200','OP 4 rawcob 2 6 1 886']
          passed=passed and ops==expected_ops[:4 if expected else 3]
          result[std][name]={"exit":p.returncode,"ops":ops,"done":"DONE" in p.stdout,"stderr":p.stderr,"pass":passed}
          print(std,name,result[std][name],flush=True)
    Path(out).write_text(json.dumps(result,indent=2))
    if not all(c["pass"] for r in result.values() for c in r.values()):raise SystemExit(1)
if __name__=="__main__":main(sys.argv[1])
