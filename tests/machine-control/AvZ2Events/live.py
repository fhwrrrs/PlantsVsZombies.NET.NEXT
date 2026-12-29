"""Actual native PoolSmoke checkout, two ordinary ACK-confirmed plant actions."""
from pathlib import Path
import argparse,importlib.util,json,os,subprocess,tempfile,sys,threading
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
spec=importlib.util.spec_from_file_location("phase6_event_fixtures",HERE.parent/"AvZ2Live/check.py")
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
class MarkerClient(module.ObservedClient):
    # No initial requests before the independent native chooser marker.
    # Do not parse a game-log line containing command-like substrings.
    def __init__(self,*args,**kwargs):
        self.chooser=threading.Event()
        super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
                elif line.strip()==b"FEQA_CHOOSER_READY":
                    self.chooser.set()
                elif line.startswith(b"POOLQA "):
                    message=line.decode("ascii","replace").strip().split()
                    self.qa.append(message);print(" ".join(message),flush=True)
                else:self.recent_output.append(line.decode("utf-8","replace").strip())
        finally:self._answers.put(None);self.chooser.set()
    def ask(self,*fields,timeout=120):
        return super().ask(*fields,timeout=timeout)

def main():
    p=argparse.ArgumentParser();p.add_argument("game_dir",type=Path);p.add_argument("driver",type=Path);p.add_argument("dotnet");p.add_argument("--chooser-marker",action="store_true");a=p.parse_args()
    g=a.game_dir.resolve();d=a.driver.resolve()
    # Main.Initialize changes cwd to AppContext.BaseDirectory of the driver.
    # Require it alongside authorized Content, not a detached test/bin folder.
    if d.parent!=g or not (g/"Content"/"resources.xml").is_file():
        raise ValueError("driver must be copied alongside the resource-backed isolated game")
    os.environ.setdefault("DOTNET_PROCESSOR_COUNT","2");os.environ.setdefault("LP_NUM_THREADS","2")
    with tempfile.TemporaryDirectory(prefix="avz6-events-native-") as tmp:
        exe=Path(tmp)/"event-test"
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
                        str(SDK/"entry.cpp"),str(HERE/"live.cpp"),"-o",str(exe)],check=True)
        client_type=MarkerClient if a.chooser_marker else module.ObservedClient
        c=client_type([a.dotnet,"exec","--runtimeconfig",str(g/"Lawn.runtimeconfig.json"),
             "--depsfile",str(g/"Lawn.deps.json"),str(d),str(Path(tmp)/"saves"),"--isolated-pool-fixture"],cwd=g,version=2)
        try:
            if a.chooser_marker:
                if not c.chooser.wait(90) or c.process.poll() is not None:
                    raise RuntimeError("native chooser marker unavailable; battle not started")
                print("Native chooser readiness observed",flush=True)
            before=module.pool.setup_pool(c,deck=[1,16,0,34,47,35,14,62,3])
            assert before["state"]["sun"]==1500
            trace=[]
            result=module.runtime.run_live(c,str(exe),timeout=80,poll_interval=.04,max_frames=2000,trace=trace.append)
            final=c.ask("snapshot")
            expected={("Sunflower",2,5),("Peashooter",2,6)}
            assert expected<=set((x["type"],x["row"],x["col"]) for x in final["state"]["plants"])
            assert final["state"]["sun"]==1350
            assert result["requests"]==2 and result["receipts"]==2,result
            acts=[e for e in trace if e.get("kind")=="queued"]
            acks=[e for e in trace if e.get("kind")=="ack"]
            assert len(acts)==len(acks)==2 and all(x["result"]=="planted" for x in acks)
            assert acks[0]["observedTick"]<acks[1]["observedTick"]
            print("PASS true native Pool GL timed-return-bool then scoped coroutine:",result,acts,acks,"sun 1500 -> 1350; plants",sorted(expected))
        except Exception:
            print("Recent native output",list(c.recent_output),flush=True);raise
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":main()
