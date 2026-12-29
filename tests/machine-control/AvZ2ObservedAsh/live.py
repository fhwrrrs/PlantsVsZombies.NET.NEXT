"""Self-authored actual ordinary fog/night pool ash verification; no timer writes."""
import importlib.util,json,os,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(ROOT/"tests/machine-control/PoolSmoke"))
from check import wait
def load(n,p):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
host=load("observed_ash_host",SDK/"host.py")
trace=load("observed_ash_trace",ROOT/"tests/machine-control/CobSmoke/check.py")
def run(game,driver,dotnet,out):
 game=Path(game).resolve();driver=Path(driver).resolve()
 for k in list(os.environ):
  if k.startswith("PVZ_AVZ2_") or k in ("PVZ_AVZ_PRIVATE_FIXTURE","PVZ_REPLAY_CHECKPOINT_QA"):del os.environ[k]
 os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_DSL_ASH_QA="1",PVZ_OBS_ASH_QA="native")
 with tempfile.TemporaryDirectory(prefix="avz-observed-ash-native-") as d:
  tmp=Path(d);exe=tmp/"trusted"
  subprocess.run(["g++","-std=c++23","-Wall","-Wextra","-Werror","-pedantic-errors","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"fixture.cpp"),"-o",str(exe)],check=True)
  c=trace.TraceClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(tmp/"saves"),"--isolated-fog-fixture"],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,15,35,36,0]
   ready=lambda:wait(lambda:c.ask("deckstate"),lambda r:r.get("ok") and r.get("ready"))
   assert ready()["slots"]==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask("deckpick",s)
    if r.get("error")=="deck-modal":ready();r=c.ask("deckpick",s)
    assert r.get("result")=="card-picked" and r.get("slot")==i,r
   ready();assert c.ask("deckstart").get("result")=="deck-started"
   actions=[];acks=[];effects=[];delivery=[]
   def record(r):
    if r["kind"]=="queued":actions.append(r);print("OBSERVEDASH",r,flush=True)
    elif r["kind"]=="ack":acks.append(r);print("OBSERVEDASH",r,flush=True)
    elif r["kind"]=="plant-effects":effects.extend(r["effects"]);delivery.extend([r["tick"]]*len(r["effects"]));print("OBSERVEDASH",r,flush=True)
   stats=host.run_live(c,exe,timeout=230,max_frames=9000,poll_interval=.001,trace=record,exact_sync=True,plant_effects=True)
   assert stats["requests"]==stats["receipts"]==2 and all(a["result"]=="planted" for a in acks),stats
   assert len(actions)==2 and actions[0]["tick"]==actions[1]["tick"],actions
   t=actions[0]["tick"]+1
   assert {(e["type"],e["row"],e["col"]) for e in effects}=={(15,1,1),(14,6,1)},effects
   assert len({e["id"] for e in effects})==2 and all(abs(e["tick"]-(t+100))<=3 for e in effects),effects
   assert all(delivered==e["tick"]+1 for delivered,e in zip(delivery,effects)),delivery
   proof=dict(self_authored=True,mode="ordinary night pool fog, truly visible cells",stats=stats,actions=actions,acks=acks,events=effects,deliveryTicks=delivery,called=t,target=t+100,noTimerWrite=True)
   Path(out).write_text(json.dumps(proof,indent=2));print("OBSERVEDASH_NATIVE_PASS",proof,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":run(*sys.argv[1:])
