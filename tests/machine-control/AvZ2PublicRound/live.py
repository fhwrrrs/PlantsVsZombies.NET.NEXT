import importlib.util,pathlib,tempfile,subprocess,sys,time,os
ROOT=pathlib.Path(__file__).resolve().parents[3]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load("round_trace",ROOT/"tests/machine-control/RepeatRounds/live.py")
host=load("avz2_host",ROOT/"tools/avz-next/v2rt/host.py")
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/"tools/avz-next/v2rt"
 with tempfile.TemporaryDirectory(prefix="pvz-repeat-") as base:
  base=pathlib.Path(base);exe=base/"worker"
  subprocess.run(["g++","-std=c++23","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(sdk/"include"),str(sdk/"entry.cpp"),str(pathlib.Path(__file__).with_name("reload.cpp")),"-o",str(exe)],check=True)
  # Non-NONE fails before gameplay if host negotiation has not enabled it.
  env=dict(os.environ,PVZ_AVZ2_FIGHT_HOOKS="1");env.pop("PVZ_AVZ2_RELOAD_METADATA",None)
  fail=subprocess.run([str(exe)],input=b"",stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
  assert fail.returncode!=0 and b"reload mode requires host" in fail.stderr,fail
  c=old.Trace([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(base/"fresh")],cwd=game,version=2)
  acks=[];enters=[];metadata=[]
  try:
   def before(index,expected):
    d=time.monotonic()+90
    while True:
     r=c.ask("deckstate")
     if r.get("ok") and r.get("ready"):break
     if time.monotonic()>=d:raise TimeoutError("ordinary chooser unavailable")
     time.sleep(.05)
    if expected is not None:assert expected["phase"]=="chooser" and expected["round"]==1
    old.host._prepare_deck(c,d,(1,0,2,3,4,7,16,17,18,23),r)
    r=c.ask("deckstart");assert r.get("ok") and r.get("result")=="deck-started",r
    print("RELOADQA ordinary chooser",index,flush=True)
   def trace(r):
    if r["kind"]=="fight-enter":enters.append(r["native"])
    if r["kind"]=="input-wire":
     row=[x for x in r["records"] if x.startswith("SURVROUND ")];assert len(row)==1 and int(row[0].split()[1])==enters[-1]["round"];metadata.append(int(row[0].split()[1]))
    if r["kind"]=="ack" and r["op"]=="wavecob":acks.append(r);print("RELOADQA actual ACK",r,flush=True)
   result=host.run_reloading(c,exe,timeout=470,poll_interval=.01,max_rounds=2,before_round=before,fight_hooks=True,cobs=True,trace=trace,exact_sync=True,survival_round=True)
   assert result["stopped"]=="round-budget" and len(result["runs"])==2,result
   assert len(enters)==2 and [r["round"] for r in enters]==[0,1] and enters[0]["boardSession"]==enters[1]["boardSession"]
   assert metadata and set(metadata)=={0,1};print("ROUNDQA exact current metadata frames",len(metadata),"first",metadata.count(0),"second",metadata.count(1),flush=True)
   assert len(acks)==2 and all(a["result"]=="fired" for a in acks) and len({a["gameId"] for a in acks})==2,acks
   print("RELOADQA result",result,flush=True)
   c.close();c.process.wait(25);c.ended.wait(2)
   assert c.process.returncode==0 and sum("native-shot" in t for t in c.trace)==2
   assert any("RPTQA life round=1 wave=0 scene=LevelIntro" in t for t in c.trace)
   print("PASS current public same-board survival round0→round1, original reload mode, distinct actual cannon projectiles",flush=True)
  finally:
   if not c._closed:c.close()
   if c.process.poll() is None:c.process.terminate();c.process.wait(15)
if __name__=="__main__":run(*sys.argv[1:])
