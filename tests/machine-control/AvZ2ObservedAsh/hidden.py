"""Original private fogless observer, genuine hidden ash and ordinary stream contrast."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from live import HERE,SDK,host,trace,wait
def run(game,driver,dotnet,out):
 game=Path(game).resolve();driver=Path(driver).resolve()
 for k in list(os.environ):
  if k.startswith("PVZ_AVZ2_") or k=="PVZ_REPLAY_CHECKPOINT_QA":del os.environ[k]
 os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_DSL_ASH_QA="1",PVZ_AVZ_PRIVATE_FIXTURE="1",PVZ_AVZ_PRIVATE_MODS_FIXTURE="1")
 with tempfile.TemporaryDirectory(prefix="avz-original-hidden-ash-") as d:
  tmp=Path(d);exe=tmp/"trusted"
  subprocess.run(["g++","-std=c++23","-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"hidden.cpp"),"-o",str(exe)],check=True)
  c=trace.TraceClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(tmp/"saves"),"--isolated-fog-fixture"],cwd=game,version=2)
  try:
   wait(lambda:c.ask("deckstate"),lambda r:r.get("ok") and r.get("ready"))
   rejected=c.ask("effects","enable-original");assert not rejected.get("ok"),rejected
   ev=[];acts=[];acks=[];effects=[];delivery=[];scope=[];hidden=[];ordinaryOwnerIds=[]
   original_ask=c.ask
   def checking(*parts,**kwargs):
    ans=original_ask(*parts,**kwargs)
    if parts==("effects","enable-original"):scope.append(ans)
    return ans
   c.ask=checking
   def record(r):
    if r["kind"]=="queued":acts.append(r);print("HIDDENASH",r,flush=True)
    elif r["kind"]=="ack":acks.append(r);print("HIDDENASH",r,flush=True)
    elif r["kind"]=="plant-effects":effects.extend(r["effects"]);delivery.extend([r["tick"]]*len(r["effects"]));print("HIDDENASH",r,flush=True)
    elif r["kind"]=="private-scenario-mods":ev.append(r)
    elif r["kind"]=="frame" and not hidden:
     f=r["frame"];owner=[p for p in f["plants"] if (p["type"],p["row"],p["col"]) in ((15,1,8),(14,6,8))]
     if len(owner)==2:
      ordinary=original_ask("frame-public")
      ids={p["id"] for p in owner};public={p["id"] for p in ordinary.get("plants",[])}
      assert ordinary.get("ok") and ordinary["epoch"]==f["epoch"] and ordinary["tick"]==f["tick"],(owner,ordinary)
      rows=ordinary["plantReject"]["rows"]
      # Own plants may be ordinarily known, but the actual fog-covered
      # terrain queries are hidden: both cells must be unknown.
      assert rows and all(x["cells"][7]=="?" and x["cells"][5*9+7]=="?" for x in rows),ordinary
      ordinaryOwnerIds.extend(sorted(ids&public));hidden.extend(sorted(ids))
   stats=host.run_live(c,exe,timeout=230,max_frames=9000,poll_interval=.001,trace=record,exact_sync=True,plant_effects=True,private_avz=True,private_scenario=2,preview_roster=True,select_cards=True,deck_warning_wait=30,original_ash_effects=True)
   assert stats["requests"]==stats["receipts"]==2 and all(a["result"]=="planted" for a in acks),stats
   assert ev and ev[0]["mask"]==2 and len(scope)==1 and scope[0]["scope"]=="original-fogless",scope
   assert {e["id"] for e in effects}==set(hidden), (effects,hidden)
   assert {(e["type"],e["row"],e["col"]) for e in effects}=={(15,1,8),(14,6,8)},effects
   target=acts[0]["tick"]+101
   assert all(abs(e["tick"]-target)<=3 for e in effects),effects
   after=c.ask("effects","enable-original");assert not after.get("ok"),after
   result=dict(self_authored=True,scope=scope,mods=ev,fogCoveredOwnerIdentities=hidden,ordinaryOwnerIdentities=ordinaryOwnerIds,actions=acts,acks=acks,events=effects,delivery=delivery,target=target,unheldRejected=rejected,afterEndRejected=after,noTimerWrite=True,stats=stats)
   Path(out).write_text(json.dumps(result,indent=2));print("HIDDENASH_NATIVE_PASS",result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":run(*sys.argv[1:])
