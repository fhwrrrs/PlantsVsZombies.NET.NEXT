"""Diagnostic only. No synthetic coins. Reuse the existing disposable PoolSmoke setup."""
import argparse, json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"PoolSmoke"))
from check import setup_pool, wait, Client
def main():
    p=argparse.ArgumentParser()
    p.add_argument("game");p.add_argument("driver");p.add_argument("evidence");p.add_argument("--dotnet",default="dotnet")
    p.add_argument("--expect",choices=["baseline","fixed"],required=True)
    a=p.parse_args(); d=Path(a.game).resolve(); out=Path(a.evidence).resolve()
    if out.exists(): raise RuntimeError("Use a new evidence path")
    os.environ["DOTNET_PROCESSOR_COUNT"]="2";os.environ["LP_NUM_THREADS"]="2"
    with tempfile.TemporaryDirectory(prefix="cob-hit-diagnostic-") as tmp:
        c=Client([a.dotnet,"exec","--runtimeconfig",str(d/"Lawn.runtimeconfig.json"),"--depsfile",str(d/"Lawn.deps.json"),str(Path(a.driver).resolve()),str(Path(tmp)/"saves"),"--isolated-pool-fixture",str(out)],cwd=d,version=2)
        try:
            setup_pool(c)
            def read():
                if not out.exists():return []
                return [json.loads(l) for l in out.read_text().splitlines() if l.strip()]
            events=wait(read,lambda r:{"complete","native-projectile"}<={x["phase"] for x in r} and len([e for e in r if e["phase"]=="native-projectile"])>=(2 if a.expect=="fixed" else 1),timeout=150)
            for e in events: print(json.dumps(e,ensure_ascii=False),flush=True)
            parts={e["phase"]:e["data"] for e in events}
            assert parts["normal-mouse-hit"]["hit"]=="Coin"
            assert parts["normal-mouse-press-hit"]["hit"]=="Coin"
            assert parts["selected-mouse-hit"]["hit"]=="Coin", "public hover must remain unchanged"
            pressed=parts["selected-mouse-press-hit"]
            mouse=parts["selected-mouse-click"]
            touch=parts["selected-touch-click"]
            assert pressed["pressHelper"]==(a.expect=="fixed"),pressed
            assert pressed["hit"]==("None" if a.expect=="fixed" else "Coin"),pressed
            assert mouse["source"]["state"]==("CobcannonFiring" if a.expect=="fixed" else "CobcannonReady"),mouse
            assert not mouse["coin"]["collected"],mouse
            assert parts["selected-touch-dispatch-hit"]["hit"]=="Coin"
            assert parts["selected-touch-dispatch-hit"]["pressHelper"]==(a.expect=="fixed")
            assert touch["coin"]["collected"] and touch["source"]["state"]=="CobcannonReady",touch
            if a.expect=="fixed":
                assert mouse["source"]["id"]!=touch["source"]["id"], (mouse,touch)
                assert mouse["source"]["targetX"]>=0 and mouse["source"]["targetY"]>=0
            assert parts["selected-mouse-hit"]["tick"]==parts["selected-touch-click"]["tick"]
            assert parts["normal-mouse-hit"]["obj"]["id"]==parts["selected-touch-click"]["coin"]["id"]
            assert parts["nearby-none-hit"]["hit"]=="None"
            assert parts["nearby-none-press-hit"]["hit"]=="None"
            assert parts["normal-click-control-press-hit"]["hit"]=="Coin"
            assert parts["nearby-none-click"]["source"]["state"]=="CobcannonFiring"
            assert parts["normal-click-control"]["coin"]["collected"]
            print("PASS",a.expect,"ordinary hover / press dispatch / real desktop and touch / near-empty firing / normal collection",flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":main()
