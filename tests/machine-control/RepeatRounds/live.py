"""Real GL survival stage0→stage1 repeat-cannon proof, fresh synthetic legal formation."""
import argparse,json,pathlib,re,sys,tempfile,threading
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"tools/avz-next"))
import host
from client import Client
class Trace(Client):
    def __init__(self,*a,**kw):
        self.trace=[];self.ended=threading.Event();super().__init__(*a,**kw)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"RPTQA "):
                    v=line.decode().strip();self.trace.append(v);print(v,flush=True)
                elif b"Error" in line:print(line.decode("utf-8","replace").strip(),flush=True)
        finally:self._answers.put(None);self.ended.set()
def main():
    a=argparse.ArgumentParser();a.add_argument("game");a.add_argument("driver");a.add_argument("dotnet");a.add_argument("plan");o=a.parse_args()
    game=pathlib.Path(o.game).resolve();driver=pathlib.Path(o.driver).resolve();dotnet=pathlib.Path(o.dotnet).resolve()
    with tempfile.TemporaryDirectory(prefix="pvz-repeat-") as base:
        path=pathlib.Path(base)/"fresh"
        c=Trace([str(dotnet),"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(path)],cwd=game,version=2)
        try:
            def after(read,r):
                print("RPTQA receipt "+json.dumps({"round":r["round"],"boardSession":r["boardSession"],"receipts":r["receipts"]}),flush=True)
            results=host.drive_rounds(c,host.read_plan(o.plan),2,timeout=470,after_round=after)
            assert [r["round"] for r in results]==[0,1] and len({r["boardSession"] for r in results})==1
            assert [r["receipts"][0]["result"] for r in results]==["fired","fired"]
            assert len({r["receipts"][0]["id"] for r in results})==2
            c.close()
            c.process.wait(timeout=25);c.ended.wait(2)
            assert c.process.returncode==0
            assert sum("native-shot" in t for t in c.trace)==2
            assert any("RPTQA life round=1 wave=0 scene=LevelIntro" in t for t in c.trace)
            assert any(re.match(r"RPTQA end round=1 wave=[1-9][0-9]* shots=2 ",t) for t in c.trace),c.trace
            print("PASS native same-board stage0→1, two distinct fired receipts and native projectiles; second stage not completed")
        finally:
            if not c._closed:c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(timeout=10)
if __name__=="__main__":main()
