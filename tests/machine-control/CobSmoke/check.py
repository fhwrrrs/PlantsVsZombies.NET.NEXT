"""Real PoolSmoke fixture, exercising v2 raw/managed cob actions over stdio.
No untrusted legacy script is executed; no direct board writes by the client."""
import collections,json,queue,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"PoolSmoke"))
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"tools/machine-control"))
from client import Client
from check import setup_pool

class TraceClient(Client):
    def __init__(self,*args,**kwargs):
        self.traces=queue.SimpleQueue()
        self.recent_output=collections.deque(maxlen=20)
        super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"POOLQA "):
                    msg=line.decode("ascii",errors="replace").strip()
                    self.traces.put(msg)
                    print(msg,flush=True)
                else:
                    self.recent_output.append(line.decode("utf-8",errors="replace").strip())
        finally:
            self._answers.put(None)

def run(game_dir,driver,dotnet,mode=None):
    if mode not in (None,"--cursor-only"): raise ValueError("unsupported test mode")
    d=Path(game_dir).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        c=TraceClient([dotnet,"exec","--runtimeconfig",str(d/"Lawn.runtimeconfig.json"),
            "--depsfile",str(d/"Lawn.deps.json"),str(Path(driver).resolve()),
            str(Path(tmp)/"saves"),"--isolated-pool-fixture"],cwd=d,version=2)
        try:
            setup_pool(c)
            def wait(pred,limit=50):
                end=time.monotonic()+limit
                while time.monotonic()<end:
                    r=pred()
                    if r:return r
                    time.sleep(.05)
                raise TimeoutError("condition did not arrive")
            def cobs():
                r=c.ask("cobs");assert r.get("ok"),r
                return {(p["row"],p["col"]):p for p in r["cobs"]}
            def mature():
                r=cobs()
                if all(r.get(k,{}).get("ready") for k in [(1,3),(5,3)]):return r
            matured=wait(mature,70)
            print("Matured via actual ticks:", matured,flush=True)
            def op(*words):
                s=c.ask("snapshot")
                r=c.ask("nowop",s["epoch"],s["tick"],160,*words)
                if not r.get("ok"):raise AssertionError(r)
                def ack():
                    a=c.ask("ack",r["id"])
                    return a if a.get("result")!="pending" else None
                a=wait(ack,10)
                assert a.get("observedTick")==r["scheduledTick"],(r,a)
                print("ACK:",a,flush=True)
                return a["result"]
            if mode=="--cursor-only":
                # A live player's selected packet must not be silently dropped
                # for an unrelated cannon action. Exit this disposable fixture
                # with its cursor still held rather than alter the board.
                s=c.ask("snapshot")
                q=c.ask("v1","at",s["epoch"],s["tick"]+80,"seed",1)
                assert q.get("ok"),q
                a=wait(lambda:(x if (x:=c.ask("v1","result",q["id"])).get("result")!="pending" else None),16)
                assert a["result"]=="dispatched",a
                assert c.ask("snapshot")["state"]["cursor"]=="PlantFromBank"
                assert op("rawcob",1,3,2,770)=="cursor-busy"
                assert c.ask("snapshot")["state"]["cursor"]=="PlantFromBank"
                assert cobs()[(1,3)]["ready"]
                print("PASS: existing real seed cursor preserved, ordinary cob remains ready",flush=True)
                return
            assert op("rawcob",1,2,2,770)=="no-such-cob"
            # At the desktop 0.8 layout all candidate hits on this cob are
            # within the native 50px immediate-fire guard for this crosshair.
            assert op("rawcob",1,3,1,350)=="cob-target-too-close"
            assert cobs()[(1,3)]["ready"]
            assert op("rawcob",1,3,2,770)=="fired"
            assert op("rawcob",1,3,2,770)=="cob-not-ready"
            assert op("rawcob",5,3,4,880)=="fired"
            assert not cobs()[(1,3)]["ready"] and not cobs()[(5,3)]["ready"]
            # Wait for the stock game to spawn, fly, and dispose the two real
            # projectiles, and finish the ordinary loading/rearming ticks.
            # The driver emits test-only POOLQA traces; no native state is
            # modified by this client.
            traces=[]
            def drain():
                while True:
                    try:traces.append(c.traces.get_nowait())
                    except queue.Empty:break
            def both_reloaded():
                drain()
                return mature()
            wait(both_reloaded,80);drain()
            projectiles=[p.split() for p in traces if p.startswith("POOLQA projectile ")]
            impacts=[p.split() for p in traces if p.startswith("POOLQA impact ")]
            # Standard NEXT logical coordinate mCobTargetX = original crosshair
            # translated by +100, less 87 due to game sprite position offsets.
            # Account only for small integer widget scaling rounding.
            target1=[p for p in projectiles if int(p[3])==2 and abs(float(p[4])-629)<=2]
            target2=[p for p in projectiles if int(p[3])==4 and abs(float(p[4])-717)<=2]
            assert target1 and target2,projectiles
            assert {target1[0][2],target2[0][2]}<=set(p[2] for p in impacts),impacts
            print("PASS: real fractional aim rows 2/4, projectile X≈629/717, impact/disposal, same-plant reload naturally completed.",flush=True)

            # Also schedule the list, two ordinary fires and a recovery as
            # wave-relative queue operations. Recover must remain pending
            # while both cobs are genuinely reloading, then fire naturally.
            s=wait(lambda:(x if (x:=c.ask("snapshot")).get("active") and isinstance(x.get("waveStart"),int) else None))
            w=s["wave"]; base=s["tick"]-s["waveStart"]+220
            scheduled=[]
            for delta,cmd in enumerate([("list",1,1,3,5,3),("fire",1,2,770),("fire",1,4,880),("recover",1,2,770)]):
                r=c.ask("waveop",s["epoch"],w,base+delta,*cmd)
                assert r.get("ok"),r
                scheduled.append(r)
            def finished(r,limit=17):
                return wait(lambda:(a if (a:=c.ask("ack",r["id"])).get("result")!="pending" else None),limit)
            receipts=[finished(r) for r in scheduled[:3]]
            assert [r["result"] for r in receipts]==["configured","fired","fired"],receipts
            assert all(r["observedTick"]==q["scheduledTick"] for r,q in zip(receipts,scheduled)),receipts
            assert c.ask("ack",scheduled[3]["id"])["result"]=="pending"
            recovery=finished(scheduled[3],85)
            assert recovery["result"]=="fired" and recovery["observedTick"]>scheduled[3]["scheduledTick"]+2900,recovery
            drain()
            print("PASS: list+fire+fire exactly at queued wave ticks; recovery stayed pending then actually fired after stock reload:",receipts,recovery,flush=True)
        except Exception:
            print("recent game output:",list(c.recent_output),flush=True)
            raise
        finally:
            c.close();c.process.terminate();c.process.wait(timeout=12)
if __name__=="__main__":
    run(*sys.argv[1:])
