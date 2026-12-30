"""Self-authored exact frame protocol tests; fake frames only, no native claims."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;SDK=HERE.parents[2]/"tools/avz-next/v2rt"
def f(t,plants=(),acks=(),events=()):
 return (f"FRAME 9 {t} 0 -1 -1 1500 6 3 0 2 {len(plants)} 0 {len(acks)}\nS 1 15 1 0\nS 2 14 1 0\n"+
         "".join(f"P {i} {ty} {r} {c} {hp} {sleep}\n" for i,ty,r,c,hp,sleep in plants)+
         "".join(f"R {i} {result} {when}\n" for i,result,when in acks)+f"EFFECTS {len(events)}\n"+
         "".join(f"EF {n} {i} {ty} {r} {c} {when}\n" for n,i,ty,r,c,when in events)+"END\n")
doom=(40,15,1,1,300,0);ice=(41,14,6,1,300,0);ok=(1,"planted",100);ok2=(2,"planted",100)
def main(out):
 evidence={}
 for std in ("c++20","c++23"):
  with tempfile.TemporaryDirectory(prefix="avz-observed-ash-") as d:
   exe=Path(d)/"fixture";subprocess.run(["g++","-std="+std,"-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"fixture.cpp"),"-o",str(exe)],check=True)
   def run(mode,data,diagnostic=None,flag=True):
    env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")};env["PVZ_OBS_ASH_QA"]=mode
    if flag:env["PVZ_AVZ2_PLANT_EFFECTS"]="1"
    p=subprocess.run([str(exe)],input=data,text=True,capture_output=True,env=env,timeout=10)
    if diagnostic is None:assert p.returncode==0 and "OBSERVED_ASH_OK" in p.stderr,p
    else:assert p.returncode!=0 and diagnostic in p.stderr and "DONE" not in p.stdout,p
    return dict(exit=p.returncode,stdout=p.stdout,stderr=p.stderr)
   first=f(100);bind=f(101,[doom],[ok]);both=f(101,[doom,ice],[ok,ok2])
   result={}
   result["accepted"]=run("normal",first+both+f(199,[ice],events=[(1,40,15,1,1,198)])+f(205,events=[(2,41,14,6,1,204)])+f(206))
   assert result["accepted"]["stdout"].count("OP ")==2 and "expected 201 actual 198 delta -3" in result["accepted"]["stderr"] and "expected 201 actual 204 delta 3" in result["accepted"]["stderr"]
   result["stale"]=run("stale",first+bind+f(104,[doom]),"one recent unambiguous")
   result["missing_ack"]=run("missing-ack",first+f(101,[doom]),"identity is unverified")
   result["rejected_ack"]=run("rejected-ack",first+f(101,[doom],[(1,"seed-not-ready",100)]),"identity is unverified")
   result["wrong_ack_tick"]=run("wrong-ack-tick",first+f(101,[doom],[(1,"planted",101)]),"identity is unverified")
   result["ambiguous_plant"]=run("ambiguous",first+f(101,[doom,(42,15,1,1,300,0)],[ok]),"identity is unverified")
   result["prior_plant"]=run("prior",f(100,[doom])+f(101,[doom],[ok]),"identity is unverified")
   result["sleeping"]=run("sleeping",first+f(101,[(40,15,1,1,300,1)],[ok]),"identity is unverified")
   result["dup_intent"]=run("dup-intent",first+f(101,[doom],[ok,ok2]),"one recent unambiguous")
   # Narrow original correction handling must not change the ordinary verifier.
   result["dup_refused_ordinary"]=run("dup-intent",first+f(101,[doom],[ok,(2,"seed-not-ready",100)]),"one recent unambiguous")
   result["replaced"]=run("replaced",first+bind+f(102,[(42,15,1,1,300,0)]),"identity no longer uniquely present")
   result["missing_effect"]=run("missing-effect",first+bind+f(205),"identity effect missing by deadline")
   result["wrong_effect_id"]=run("wrong-effect-id",first+bind+f(203,events=[(1,42,15,1,1,202)])+f(205),"identity effect missing by deadline")
   result["early"]=run("early",first+bind+f(198,events=[(1,40,15,1,1,197)]),"outside original correction tolerance")
   result["late"]=run("late",first+bind+f(206,events=[(1,40,15,1,1,205)]),"outside original correction tolerance")
   result["disabled"]=run("disabled",first.replace("EFFECTS 0\n","")+f(101,[doom],[ok]).replace("EFFECTS 0\n",""),"requires native --plant-effects",flag=False)
   evidence[std]=result
   print(std,len(result),"scenarios PASS",flush=True)
 Path(out).write_text(json.dumps(evidence,indent=2))
if __name__=="__main__":main(sys.argv[1])
