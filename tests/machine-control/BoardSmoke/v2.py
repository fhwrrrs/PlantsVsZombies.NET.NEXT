"""End-to-end: launch actual Board, advance first-run tutorial with legal input, run C++ plan."""
from pathlib import Path
import sys,tempfile,time
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"tools/avz-next"))
from host import Client,read_plan,drive
def run(game_dir,driver,dotnet,plan_file):
    d=Path(game_dir).resolve();plan=read_plan(plan_file)
    with tempfile.TemporaryDirectory() as tmp:
        c=Client([dotnet,"exec","--runtimeconfig",str(d/"Lawn.runtimeconfig.json"),"--depsfile",str(d/"Lawn.deps.json"),
                  str(Path(driver).resolve()),str(Path(tmp)/"saves"),"v2"],cwd=d,version=2)
        try:
            def wait(pred,limit=100):
                deadline=time.monotonic()+limit
                while time.monotonic()<deadline:
                    s=c.ask("snapshot")
                    if pred(s):return s
                    time.sleep(.06)
                raise RuntimeError("timeout: "+str(s))
            def planted(s,col):
                q=c.ask("nowcard",s["epoch"],s["tick"],160,0,3,col); assert q["ok"],q
                n=wait(lambda n:any(p["col"]==col for p in n["state"].get("plants",[])))
                r=c.ask("ack",q["id"]);assert r["result"]=="planted" and r["observedTick"]==q["scheduledTick"],r
                return n
            s=wait(lambda s:s["active"] and s["state"].get("level")==1 and s["state"]["seeds"][0]["ready"])
            assert s["state"]["sun"]==150,s
            s=planted(s,1)
            assert s["state"]["sun"]==50,s
            print("FIRST: legal R3C1 confirmed, sun 150->50",flush=True)
            # First-run 1-1 holds zombie spawning until two Peashooters have been planted.
            # Stockpile sky sun using ordinary clicks before placing the second plant.
            deadline=time.monotonic()+135
            while time.monotonic()<deadline:
                s=c.ask("snapshot"); b=s["state"]
                if b["sun"]>=200 and b["seeds"][0]["ready"]:break
                coin=next((v for v in b["coins"] if v["type"]=="Sun" and v["y"]>120),None)
                if coin:
                    q=c.ask("v1","at",s["epoch"],s["tick"]+65,"collect",coin["id"])
                    assert q["ok"],q
                    time.sleep(.7)
                else:time.sleep(.15)
            else: raise RuntimeError("sky sun time-out: "+str(s))
            s=planted(s,3)
            print("SECOND: legal R3C3 confirmed, wave at",s["wave"],"sun",s["state"]["sun"],flush=True)
            receipts,last=drive(c,plan,90)
            assert any(p["type"]=="Peashooter" and (p["row"],p["col"])==(3,2) for p in last["state"]["plants"]),last
            assert len(receipts)==1 and receipts[0]["wave"]==plan[0][0]
            assert not last["state"]["seeds"][0]["ready"] and last["state"]["sun"]==s["state"]["sun"]-100
            ev=c.ask("events",0);assert any(e["kind"]=="wave" and e["wave"]==plan[0][0] and e["tick"]+plan[0][1]==receipts[0]["observedTick"] for e in ev["events"])
            print("PASS C++ plan:",receipts,"anchor",last["waveStart"],"sun",last["state"]["sun"],flush=True)
        finally:
            c.close()
            c.process.terminate()
            c.process.wait(timeout=12)
if __name__=="__main__":run(*sys.argv[1:])
