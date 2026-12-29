"""Verify native high-stage visible Giga hammer animation using a disposable ordinary checkpoint."""
import importlib.util, pathlib, shutil, tempfile, subprocess, sys, os
ROOT=pathlib.Path(__file__).resolve().parents[3]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
late=load("late",ROOT/"tests/machine-control/LatePool2000/check.py")
host=load("host",ROOT/"tools/avz-next/v2rt/host.py")
def run(game,driver,dotnet,kind):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
 with tempfile.TemporaryDirectory(prefix="pvz-wave2000-giga-") as root:
  root=pathlib.Path(root);writer=root/"source"/"isolated";reader=root/"run"/"isolated";exe=root/"worker"
  sdk=ROOT/"tools/avz-next/v2rt"
  subprocess.run(["g++","-std=c++23","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(sdk/"include"),str(sdk/"entry.cpp"),str(pathlib.Path(__file__).with_suffix(".cpp")),"-o",str(exe)],check=True)
  def launch(mode,path):return late.Trace([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),mode,kind,str(path)],cwd=game,version=2)
  c=launch("create",writer)
  try:
   ready=lambda:late.wait(lambda:(s if (s:=c.ask("deckstate")).get("ready") else None))
   assert ready()["slots"]==len(late.DECK)
   for seed in late.DECK:
    ready();r=c.ask("deckpick",seed)
    if r.get("error")=="deck-modal" and seed==14:ready();r=c.ask("deckpick",seed)
    assert r.get("ok"),r
   assert [s["seed"] for s in ready()["selected"]]==late.DECK
   r=c.ask("deckstart");assert r.get("result")=="deck-started" or r.get("error")=="deck-modal",r
   c.process.wait(100);c.ended.wait(2);assert c.process.returncode==0 and any(" CREATED " in t for t in c.traces)
  finally:
   c.close()
   if c.process.poll() is None:c.process.terminate();c.process.wait(15)
  shutil.copytree(writer,reader)
  os.environ["PVZ_LATE_HAMMER_QA"]="1"
  c=launch("play",reader);frames={}
  try:
   def trace(r):
    if r["kind"]!="frame":return
    f=r["frame"]
    for z in f["zombies"]:
     if z["type"]==32 and z.get("state")==70 and z.get("circulationRate") is not None:
      frames[(f["tick"],z["id"])]=(z["row"],z["circulationRate"])
   try:info=host.run_live(c,exe,timeout=210,max_frames=10000,poll_interval=.01,trace=trace,zombie_state=True)
   except (EOFError,BrokenPipeError):
    c.ended.wait(2)
    terminal=[t for t in c.traces if "TERMINAL " in t]
    if not terminal:raise
    info={"confirmedNativeTerminal":terminal[-1],"workerCompleted":False}
   raw={}
   for line in c.traces:
    parts=line.split()
    if parts[:2]==["LATEQA","HAMMER"]:raw[(int(parts[2]),int(parts[3]))]=(int(parts[4]),float(parts[5]))
   common=raw.keys()&frames.keys()
   if len(common)<10:
    print("INCONCLUSIVE no adequate actual visible hammer sample",kind,len(common),"native",len(raw),info,flush=True)
    raise SystemExit(2)
   mismatches=[(k,raw[k],frames[k]) for k in common if raw[k][0]!=frames[k][0] or abs(raw[k][1]-frames[k][1])>1e-6];assert not mismatches,mismatches[:10]
   values=[raw[k][1] for k in common];assert max(values)-min(values)>.05,values
   print("PASS actual high-stage visible Giga hammer",kind,"matched",len(common),"range",min(values),max(values),"max_delta",max(abs(raw[k][1]-frames[k][1]) for k in common),"stats",info,flush=True)
  finally:
   c.close()
   if c.process.poll() is None:c.process.terminate();c.process.wait(15)
if __name__=="__main__":run(*sys.argv[1:])
