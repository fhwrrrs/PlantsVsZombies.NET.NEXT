"""Independent bounded legacy scheduler wire checks. No third-party code."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
LEGACY=ROOT/"tools/avz-next/legacy-runtime"

def frame(t,acks=(),anchor=100):
    wave=0 if t<anchor else 1
    lead=anchor-t if wave==0 else -1
    a=-1 if not wave else anchor
    return f"FRAME 9 {t} {wave} {a} {lead} 300 6 2 0 3 0 0 {len(acks)}\nS 1 1 1 0\nS 2 0 1 0\nS 3 8 1 0\n"+"".join(f"R {i} {status} {when}\n" for i,status,when in acks)+"END\n"
def observed(t,wave,anchor,lead):
    return f"FRAME 9 {t} {wave} {anchor} {lead} 300 6 2 0 3 0 0 0\nS 1 1 1 0\nS 2 0 1 0\nS 3 8 1 0\nEND\n"
def main(out):
    result={}
    for standard in ("c++20","c++23"):
        with tempfile.TemporaryDirectory(prefix="avz-scoped-queue-") as tmp:
            exe=Path(tmp)/"fixture"
            subprocess.run(["g++","-std="+standard,"-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(LEGACY),"-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"fixture.cpp"),"-o",str(exe)],check=True)
            def run(mode,data="",hooks=True):
                env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
                env["PVZ_QA_QUEUE_MODE"]=mode
                if hooks:env["PVZ_AVZ2_FIGHT_HOOKS"]="1"
                p=subprocess.run([str(exe)],input=data,text=True,capture_output=True,env=env,timeout=10)
                return dict(exit=p.returncode,stdout=p.stdout,stderr=p.stderr)
            frames=frame(98)+frame(99)+frame(100,[(1,"planted",99)])+frame(100)+frame(101,[(2,"planted",100),(3,"shoveled",100)])+frame(102)+frame(103,[(4,"planted",102)])
            normal=run("normal",frames)
            expected=("READY 1\nHOOKS 1\nEND\nOP 1 card 1 1 1\nEND\nOP 2 card 0 1 2\nOP 3 shovel 1 1\nEND\nEND\nEND\nOP 4 card 8 1 1\nEND\nDONE\n")
            assert normal["exit"]==0 and normal["stdout"]==expected and "SCOPED_QUEUE_OK" in normal["stderr"],normal
            nohooks=run("no-hooks",hooks=False)
            assert nohooks["exit"]!=0 and "--fight-hooks option" in nohooks["stderr"],nohooks
            missed=run("miss",frame(100))
            assert missed["exit"]!=0 and "missed its actual observed tick" in missed["stderr"] and "OP " not in missed["stdout"],missed
            departed=run("depart",frame(100)+"EXIT survival-transition 0\nEND\n")
            assert departed["exit"]==0 and "SCOPED_QUEUE_DEPART_OK" in departed["stderr"] and "OP " not in departed["stdout"],departed
            limit=run("limit",frame(100))
            assert limit["exit"]==0 and "OP " not in limit["stdout"],limit
            budget=run("budget",frame(100))
            assert budget["exit"]!=0 and "per-tick callback limit" in budget["stderr"] and "OP " not in budget["stdout"],budget
            cross=run("cross",observed(100,1,100,-1)+observed(400,1,100,200)+observed(600,2,600,-1)+observed(10000,9,9500,750))
            assert cross["exit"]==0 and "SCOPED_QUEUE_CROSS_OK" in cross["stderr"] and "OP " not in cross["stdout"],cross
            unknown=run("unknown-anchor",observed(100,1,100,-1)+observed(400,3,400,-1))
            assert unknown["exit"]!=0 and "missed its actual observed tick" in unknown["stderr"] and "OP " not in unknown["stdout"],unknown
            result[standard]=dict(normal=normal,nohooks=nohooks,missed=missed,departed=departed,capacity=limit,budget=budget,cross=cross,unknown_anchor=unknown)
            print(standard,"8 scenarios PASS",flush=True)
    Path(out).write_text(json.dumps(result,indent=2))
if __name__=="__main__":main(sys.argv[1])
