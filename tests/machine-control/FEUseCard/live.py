"""Run the three bounded reviewed FE excerpts through native normal Pool QA."""
import argparse, importlib.util, json, pathlib, sys, tempfile, threading
from check import build, SDK, ROOT
pool=ROOT/"tests/machine-control/PoolSmoke"
spec=importlib.util.spec_from_file_location("_pool_fixture",pool/"check.py")
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
spec=importlib.util.spec_from_file_location("_fe_rt",SDK/"host.py")
host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)

class StartupClient(fixture.Client):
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
        finally:
            self._answers.put(None)
            self.chooser.set()
    def ask(self,*fields,timeout=180):
        return super().ask(*fields,timeout=timeout)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("reference");p.add_argument("game");p.add_argument("driver")
    p.add_argument("--dotnet",default="dotnet")
    a=p.parse_args();game=pathlib.Path(a.game).resolve()
    driver=pathlib.Path(a.driver).resolve()
    if driver.parent!=game or not (game/"Content"/"resources.xml").is_file():
        raise ValueError("put the built NativePool.dll beside Lawn + authorized Content")
    with tempfile.TemporaryDirectory(prefix="fe-usecard-native-") as tmp:
        d=pathlib.Path(tmp);exe=build(a.reference,d,"live.cpp")
        c=StartupClient([a.dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
            "--depsfile",str(game/"Lawn.deps.json"),str(driver),
            str(d/"saves"),"--isolated-pool-fixture"],cwd=game,version=2)
        try:
            if not c.chooser.wait(90) or c.process.poll() is not None:
                raise RuntimeError("native chooser marker unavailable; no battle started")
            print("Native chooser readiness observed",flush=True)
            # Use only ordinary initially ready lower-cost seed types, and put
            # target seeds in earlier slots to avoid the native UI occlusion.
            fixture.setup_pool(c,deck=[1,16,0,34,47,35,14,62,3])
            receipts=[]
            def trace(e):
                if e["kind"] in ("queued","ack"):
                    print("HOST",e,flush=True)
                if e["kind"]=="ack" and e.get("op")!="collectcfg":receipts.append((e["op"],e["result"]))
            result=host.run_live(c,exe,timeout=90,poll_interval=.005,trace=trace,plant_reject=True,grid_cooldown=True)
            assert receipts==[("card","planted"),("card","planted"),("shovel","shoveled"),("card","planted")],receipts
            frame=fixture.wait(lambda:c.ask("frame"),lambda f:f.get("complete") is True)
            assert frame["sun"]==1325
            assert {(p["type"],p["row"],p["col"]) for p in frame["plants"]}>={(1,3,5),(16,3,5)}
            assert not any(p["type"]==0 and p["row"]==3 and p["col"]==5 for p in frame["plants"])
            print("PASS actual native Pool reviewed FE original helper",result,"sun",frame["sun"],flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":main()
