"""Smoke the real desktop executable command line (not a fixture / reflection launch).
Manual gameplay is covered separately. Always use a newly created QA save directory.
"""
from pathlib import Path
import sys,tempfile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"tools/machine-control"))
from client import Client

def main(game):
    exe=Path(game).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="avz2-public-cli-") as tmp:
        c=Client([str(exe),"-machine-control=stdio-v2","-storage="+str(Path(tmp)/"fresh")],cwd=exe.parent,version=2)
        try:
            cap=c.ask("capabilities",timeout=60)
            assert cap.get("ok") and cap.get("protocol")==2 and cap.get("ordinaryOnly") is True,cap
            assert set(cap["capabilities"])>={"frame.visible.delta","runtime.now","shovel.ordinary"},cap
            pacing=c.ask("sync","pacing");assert pacing["profile"]=="cooperative-v2" and pacing["defaultUs"]==10000,pacing
            assert c.ask("sync","arm").get("error")=="sync-unavailable"
            initial=c.ask("snapshot");assert initial["ok"] and not initial["active"],initial
            noframe=c.ask("frame");assert not noframe["ok"] and noframe["error"]=="inactive",noframe
            print("PASS real game executable -machine-control=stdio-v2; declared runtime capabilities; cooperative-v2; pre-game arm/frame refused",pacing,noframe)
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate()
            c.process.wait(15)
if __name__=="__main__":main(sys.argv[1])
