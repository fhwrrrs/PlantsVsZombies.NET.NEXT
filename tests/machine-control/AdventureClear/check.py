"""Complete ordinary 1-1 adventure in a fresh save. No preset board or state edits."""
import json,queue,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2].parent
sys.path.insert(0,str(ROOT/"tools/machine-control"))
from client import Client

class ClearClient(Client):
    def __init__(self,*args,**kwargs):
        self.trace=queue.SimpleQueue();super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"ADVENTUREQA "):
                    s=line.decode("ascii","replace").strip();self.trace.put(s);print(s,flush=True)
        finally:self._answers.put(None)
def run(game,driver,dotnet):
    game=Path(game).resolve();driver=Path(driver).resolve()
    dotnet=str(Path(dotnet).resolve()) if Path(dotnet).exists() else dotnet
    with tempfile.TemporaryDirectory(prefix="avz-adventure-clear-") as tmp:
        c=ClearClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
                       "--depsfile",str(game/"Lawn.deps.json"),str(driver),str(Path(tmp)/"saves")],
                       cwd=game,version=2)
        start=time.monotonic();deadline=start+245
        initialized=False;pending=None;wave=-1;epoch=None;last=None;traces=[];receipts=[];attempts=0;plantRotate=0
        def traces_now():
            while True:
                try:traces.append(c.trace.get_nowait())
                except queue.Empty:return
        try:
            while time.monotonic()<deadline:
                traces_now()
                if any("AWARD_SCREEN" in x for x in traces):
                    assert any("REWARD_VISIBLE seed=Sunflower" in x for x in traces),traces
                    assert any("AWARD_SCREEN level=2 sunflower=True nativeAwardClick=True" in x for x in traces),traces
                    planted=sum(r.get("result")=="planted" for r in receipts)
                    sunClicks=sum(r.get("result")=="dispatched" for r in receipts)
                    print("PASS full native Adventure 1-1, winner reward collected through normal mouse click, Sunflower unlocked and level advanced to 2.",
                          {"elapsedSeconds":round(time.monotonic()-start,2),"confirmedPlants":planted,"sunClickDispatched":sunClicks,"attempts":attempts},flush=True)
                    return
                if any("LOST" in x for x in traces):raise RuntimeError("native ZombiesWon")
                s=c.ask("snapshot",timeout=55);b=s.get("state",{});last=s
                if not s.get("active"):
                    if initialized and b.get("scene")!="Playing":time.sleep(.1);continue
                    time.sleep(.08);continue
                if not initialized:
                    if b.get("level")!=1 or not b.get("seeds"):time.sleep(.08);continue
                    assert b["sun"]==150 and not b["plants"] and b["wavesSpawned"]==0,b
                    initialized=True;epoch=s["epoch"]
                    print("NATURAL START",s,flush=True)
                if s["epoch"]!=epoch:raise RuntimeError("unexpected epoch before victory")
                if wave!=s["wave"]:
                    wave=s["wave"]
                    print("NATURAL WAVE",{"tick":s["tick"],"wave":wave,"total":b["totalWaves"],"sun":b["sun"],
                          "plants":[(p["row"],p["col"],p["type"]) for p in b["plants"]],
                          "visibleZombies":len(b["zombies"])},flush=True)
                if pending:
                    typ,id,desc=pending
                    r=c.ask("ack",id) if typ=="plant" else c.ask("v1","result",id)
                    if r.get("result")=="pending":time.sleep(.04);continue
                    receipts.append(r);print("ORDINARY RECEIPT",typ,desc,r,flush=True);pending=None
                # Always prioritize available falling sun. Do not claim that a
                # dispatched click actually credited it until a subsequent snapshot.
                coin=next((v for v in b.get("coins",[]) if v["type"] in ("Sun","Smallsun","Largesun") and v["y"]>120),None)
                if coin:
                    q=c.ask("v1","at",epoch,s["tick"]+45,"collect",coin["id"]);attempts+=1
                    if q.get("ok"):pending=("collect",q["id"],coin["id"])
                    else:print("REQUEST REJECT",q,flush=True)
                    time.sleep(.04);continue
                ready=any(p["type"]=="Peashooter" and p["ready"] for p in b["seeds"])
                occupied={p["col"] for p in b["plants"] if p["row"]==3}
                # Tutorial accepts only the center lane. Occupy safe rear tiles first;
                # if a genuine hit-test rejects a candidate, the next observation tries
                # another vacant rear tile rather than altering occupancy/clock.
                candidates=[col for col in (1,2,3,4,5,6,7) if col not in occupied]
                if ready and b["sun"]>=100 and candidates and len(occupied)<6:
                    col=candidates[plantRotate%len(candidates)];plantRotate+=1
                    q=c.ask("nowcard",epoch,s["tick"],64,0,3,col);attempts+=1
                    if q.get("ok"):pending=("plant",q["id"],(3,col))
                    else:print("REQUEST REJECT",q,flush=True)
                time.sleep(.06)
            raise TimeoutError("full ordinary Adventure tutorial did not reach reward within QA time limit")
        except Exception:
            traces_now()
            print("PARTIAL",{"wallSeconds":round(time.monotonic()-start,2),"wave":wave,"last":last,"traces":traces,"receipts":receipts},flush=True)
            raise
        finally:
            c.close();c.process.terminate();c.process.wait(timeout=15)
if __name__=="__main__":run(*sys.argv[1:])
