"""Actual native isolated correction, true terminal ACKs and refusal proofs."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from live import HERE,SDK,host,trace,wait
def run(game,driver,dotnet,out,mode="positive"):
 assert mode in ("positive","late")
 game=Path(game).resolve();driver=Path(driver).resolve()
 for k in list(os.environ):
  if k.startswith("PVZ_AVZ2_") or k=="PVZ_REPLAY_CHECKPOINT_QA":del os.environ[k]
 os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_DSL_ASH_QA="1",PVZ_AVZ_PRIVATE_FIXTURE="1",PVZ_AVZ_PRIVATE_MODS_FIXTURE="1",PVZ_ORIGINAL_ASH_TEST=mode)
 with tempfile.TemporaryDirectory(prefix="avz-native-ash-correct-") as d:
  tmp=Path(d);exe=tmp/"trusted"
  subprocess.run(["g++","-std=c++23","-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"correct.cpp"),"-o",str(exe)],check=True)
  c=trace.TraceClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(tmp/"saves"),"--isolated-fog-fixture"],cwd=game,version=2)
  try:
   wait(lambda:c.ask("deckstate"),lambda r:r.get("ok") and r.get("ready"))
   early=c.ask("avz-debug-ash-timing","enable");assert not early.get("ok"),early
   acts=[];acks=[];effects=[];delivery=[];correction=[];negative=[]
   def record(r):
    if r["kind"]=="queued":acts.append(r);print("CORRECTASH",r,flush=True)
    elif r["kind"]=="ack":acks.append(r);print("CORRECTASH",r,flush=True)
    elif r["kind"]=="plant-effects":effects.extend(r["effects"]);delivery.extend([r["tick"]]*len(r["effects"]));print("CORRECTASH",r,flush=True)
    elif r["kind"]=="frame" and mode=="late" and acts:
     f=r["frame"];t=f["tick"];start=acts[0]["tick"]
     # Deliberate raw native negative at +4, outside the SDK's 1..3-tick
     # registration window. Keep simulating so normal effect time is verified.
     if t==start+4:
      owner=[p for p in f["plants"] if (p["type"],p["row"],p["col"])==(15,1,8)]
      assert len(owner)==1,owner
      n=c.ask("avz-debug-ash-timing","register",f["epoch"],t,15,1,8,owner[0]["id"],t+100)
      assert n.get("ok") and n["status"]=="registered",n
      correction.append(dict(command="register",native=n));print("LATE_RAW_REGISTER",n,flush=True)
     if t==start+94:
      reg=correction[0]["native"]
      n=c.ask("avz-debug-ash-timing","apply",f["epoch"],t,15,1,8,reg["id"],reg["target"])
      assert n.get("ok") and n["status"]=="outside-tolerance" and n["before"]==n["after"],n
      correction.append(dict(command="apply",native=n));print("LATE_RAW_REFUSED",n,flush=True)
    elif r["kind"]=="original-ash-timing":
     correction.append(r);n=r["native"];print("CORRECTASH",r,flush=True)
     ep,tick,typ,row,col,i,target=[n[k] for k in ("epoch","tick","type","row","col","id","target")]
     if r["command"]=="register":
      for cmd,args in [
        ("early-apply",("apply",ep,tick,typ,row,col,i,target)),
        ("wrong-id",("register",ep,tick,typ,row,col,i+1000000,target)),
        ("stale-tick",("register",ep,tick+1,typ,row,col,i,target)),
        ("duplicate",("register",ep,tick,typ,row,col,i,target))]:
       bad=c.ask("avz-debug-ash-timing",*args);assert not bad.get("ok"),(cmd,bad);negative.append(dict(case=cmd,native=bad))
     if r["command"]=="apply":
      bad=c.ask("avz-debug-ash-timing","apply",ep,tick,typ,row,col,i,target)
      assert not bad.get("ok"),bad;negative.append(dict(case="duplicate-apply",native=bad))
   failed=False
   try:
    stats=host.run_live(c,exe,timeout=250,max_frames=9000,poll_interval=.001,trace=record,exact_sync=True,plant_effects=True,private_avz=True,private_scenario=2,preview_roster=True,select_cards=True,deck_warning_wait=30,original_ash_effects=True,original_ash_timing=True)
   except EOFError:
    if mode!="late":raise
    failed=True;stats=None
   reg=[r["native"] for r in correction if r["command"]=="register"]
   applied=[r["native"] for r in correction if r["command"]=="apply"]
   if mode=="positive":
    assert not failed and stats["requests"]==stats["receipts"]==2 and all(a["result"]=="planted" for a in acks),stats
    assert len(reg)==len(applied)==len(effects)==2,(reg,applied,effects)
    assert {e["id"] for e in effects}=={a["id"] for a in applied},(applied,effects)
    target=acts[0]["tick"]+101
    assert all(a["status"]=="corrected" and a["tick"]==target-10 and 7<=a["before"]<=13 and a["after"]==10 for a in applied),applied
    assert all(e["tick"]==target-1 for e in effects) and delivery==[target,target],(effects,delivery)
   else:
    assert not failed and len(reg)==len(applied)==1 and applied[0]["status"]=="outside-tolerance" and applied[0]["before"]==applied[0]["after"] and not 7<=applied[0]["before"]<=13,correction
    assert len(acks)==1 and acks[0]["result"]=="planted",acks
    assert len(effects)==1 and effects[0]["id"]==reg[0]["id"] and effects[0]["tick"]==acts[0]["tick"]+99 and delivery==[acts[0]["tick"]+100],(effects,delivery)
   proof=dict(mode=mode,stats=stats,actions=acts,acks=acks,registration=reg,applied=applied,effects=effects,delivery=delivery,negative=negative,earlyRefusal=early,failed=failed,selfAuthored=True)
   Path(out).write_text(json.dumps(proof,indent=2));print("CORRECTASH_NATIVE_PASS",proof,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":run(*sys.argv[1:])
