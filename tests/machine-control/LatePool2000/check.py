"""One ordinary game per naturally generated roster, from disposable saved late-stage checkpoints.
This trusted driver projects only the reviewed classic12 W20 actions; it never executes an external script."""
import argparse,hashlib,json,os,queue,shutil,sys,tempfile,time,threading
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"tools/machine-control"))
from client import Client
CELLS=[(1,5),(2,5),(3,1),(4,1),(3,3),(4,3),(3,5),(4,5),(3,7),(4,7),(5,5),(6,5)]
DECK=[14,35,62,15,13,2,8,9,33,37]
class Trace(Client):
    def __init__(self,*a,**kw):
        self.traces=[];self.ended=threading.Event()
        super().__init__(*a,**kw)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"LATEQA "):
                    t=line.decode("utf-8","replace").strip();self.traces.append(t);print(t,flush=True)
                elif b"Error" in line or b"failed" in line.lower():print(line.decode("utf-8","replace").strip(),flush=True)
        finally:self._answers.put(None);self.ended.set()
def wait(fn,timeout=80):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        r=fn()
        if r:return r
        time.sleep(.06)
    raise TimeoutError("wait timed out")
def run(a):
    game=ROOT/"Lawn_PCGL/bin/Release/net10.0";drv=Path(a.driver).resolve() if a.driver else HERE/"bin/Release/net10.0/LatePool.dll"
    dotnet=ROOT.parent/"pvznet-pcgl-tools/dotnet/dotnet"
    def start(mode,path):return Trace([str(dotnet),"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(drv),mode,a.kind,str(path)],cwd=game,version=2)
    base=Path(a.base).resolve()
    if not base.name.startswith("pvz-wave2000-") or base.parent!=Path(tempfile.gettempdir()):raise ValueError("isolated test only")
    writer=base/(a.kind+"-source")/"isolated";reader=base/(a.kind+"-run")/"isolated"
    if a.mode=="create":
        if writer.exists():raise FileExistsError(writer)
        c=start("create",writer)
        try:
            state=lambda:c.ask("deckstate")
            ready=lambda:wait(lambda:(s if (s:=state()).get("ready") else None))
            s=ready()
            print("DECK",s["slots"],flush=True)
            assert s["slots"]==len(DECK),(s["slots"],DECK)
            for seed in DECK:
                s=ready();r=c.ask("deckpick",seed);print("CHOOSE",seed,r,flush=True)
                if r.get("error")=="deck-modal" and seed==14:
                    ready();r=c.ask("deckpick",seed);print("CHOOSE after native info",seed,r,flush=True)
                assert r.get("ok"),r
            s=ready();assert [s["seed"] for s in s["selected"]]==DECK
            r=c.ask("deckstart");assert r.get("result")=="deck-started" or r.get("error")=="deck-modal",r
            c.process.wait(100);c.ended.wait(2)
            assert c.process.returncode==0 and any(" CREATED " in t for t in c.traces),c.traces
            for p in writer.rglob("game*_13.dat"):print("SOURCE",p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
        return
    if reader.exists():raise FileExistsError("one gameplay attempt per category")
    shutil.copytree(writer,reader)
    c=start("play",reader);active=None;ids={};receipts={};events=0;egg=False
    try:
        active=wait(lambda:(s if (s:=c.ask("snapshot")).get("active") and s.get("wave")==19 else None))
        print("START",active["epoch"],active["tick"],"wave",active["wave"],flush=True)
        q=c.ask("nowop",active["epoch"],active["tick"],64,"list",1,*sum((list(p) for p in CELLS),[]))
        print("QUEUE list",q,flush=True)
        if q.get("ok"):ids[q["id"]]="list"
        for at,verb,row,col in [(-150,"fire",4,7),(-95,"fire",2,9),(-95,"fire",5,9),(278,"recover",2,9),(278,"recover",5,9),(278,"recover",2,9),(278,"recover",5,9)]:
            r=c.ask("waveop",active["epoch"],20,at,verb,1,row,col*100)
            print("QUEUE",at,verb,row,col,r,flush=True)
            if r.get("ok"):ids[r["id"]]=[at,verb,row,col]
        end=time.monotonic()+230
        while time.monotonic()<end and c.process.poll() is None:
            for id,desc in ids.items():
                if id in receipts:continue
                r=c.ask("ack",id)
                if r.get("result")!="pending":receipts[id]=r;print("ACK",desc,r,flush=True)
            time.sleep(.12)
        if c.process.poll() is None:print("WALL TIME LIMIT (not victory/loss)",flush=True)
    except (BrokenPipeError,EOFError):
        if not any(" TERMINAL " in t for t in c.traces):raise
    finally:
        if c.process.poll() is None:c.process.terminate()
        c.process.wait(15);c.ended.wait(2)
        print("END-RECEIPTS",a.kind,json.dumps(receipts),"unresolved",[v for k,v in ids.items() if k not in receipts],flush=True)
        try:c.close()
        except BrokenPipeError:pass
    if not any(" TERMINAL " in t for t in c.traces):raise RuntimeError("no confirmed terminal")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--driver");ap.add_argument("mode",choices=["create","play"]);ap.add_argument("base");ap.add_argument("kind",choices=["slow","variable","top","fast"]);run(ap.parse_args())
