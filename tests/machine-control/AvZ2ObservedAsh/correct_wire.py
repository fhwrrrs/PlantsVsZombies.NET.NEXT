"""Synthetic protocol checks of explicitly negotiated original correction."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from wire import f,doom,ok
HERE=Path(__file__).resolve().parent;SDK=HERE.parents[2]/"tools/avz-next/v2rt";sys.path.insert(0,str(SDK))
import host
def main(out):
 # Host refuses even to launch a worker unless all private flags are explicit.
 for kw in ({},{"plant_effects":True},{"original_ash_effects":True},{"plant_effects":True,"private_avz":True,"private_scenario":2}):
  try:host.run_live(None,None,original_ash_timing=True,**kw)
  except ValueError:pass
  else:raise AssertionError(kw)
 evidence={}
 for std in ("c++20","c++23"):
  with tempfile.TemporaryDirectory(prefix="avz-correct-wire-") as d:
   exe=Path(d)/"self"
   subprocess.run(["g++","-std="+std,"-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"correct_wire.cpp"),"-o",str(exe)],check=True)
   def run(wire,diag=None,flag=True):
    env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")};env["PVZ_AVZ2_PLANT_EFFECTS"]="1"
    if flag:env["PVZ_AVZ2_ORIGINAL_ASH_TIMING"]="1"
    p=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,env=env,timeout=10)
    if diag is None:assert p.returncode==0 and "CORRECT_WIRE_OK" in p.stderr and "DONE" in p.stdout,p
    else:assert p.returncode!=0 and diag in p.stderr and "DONE" not in p.stdout,p
    return dict(exit=p.returncode,stdout=p.stdout,stderr=p.stderr)
   initial=f(100)+f(101,[doom],[ok]);reg="ASH_TIMING_RESULT 101 1 registered 99 99\n"
   before=initial+reg+f(191,[doom]);apply="ASH_TIMING_RESULT 191 1 corrected 8 10\n"
   result={}
   result["accepted"]=run(before+apply+f(201,events=[(1,40,15,1,1,200)])+f(205))
   assert "ASH_TIMING_REGISTER 1 15 1 1 40 201" in result["accepted"]["stdout"]
   assert "ASH_TIMING_APPLY 1 15 1 1 40 201" in result["accepted"]["stdout"]
   result["disabled"]=run(initial,"requires explicit dedicated host",False)
   result["wrong_register_id"]=run(initial+"ASH_TIMING_RESULT 101 2 registered 99 99\n","invalid original ash timing result")
   result["wrong_register_countdown"]=run(initial+"ASH_TIMING_RESULT 101 1 registered 99 98\n","registration refused")
   result["outside"]=run(before+"ASH_TIMING_RESULT 191 1 outside-tolerance 6 6\n","outside 3cs, unchanged")
   result["invalid_write"]=run(before+"ASH_TIMING_RESULT 191 1 corrected 8 11\n","invalid native original ash timer correction proof")
   result["wrong_apply_tick"]=run(before+"ASH_TIMING_RESULT 192 1 corrected 8 10\n","invalid original ash timing result")
   result["wrong_effect_tick"]=run(before+apply+f(202,events=[(1,40,15,1,1,201)])+f(205),"not observed on actual target frame")
   evidence[std]=result;print(std,len(result),"correction scenarios PASS",flush=True)
 Path(out).write_text(json.dumps(evidence,indent=2))
if __name__=="__main__":main(sys.argv[1])
