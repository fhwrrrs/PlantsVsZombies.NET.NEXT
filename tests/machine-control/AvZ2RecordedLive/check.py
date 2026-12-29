"""Real ordinary fog decision tape -> disconnected offline C++ replay.

Reuses the native fog fixture test driver, which does not seed plants, sun,
enemies or clocks. Only the owner-reviewed, self-written fog.cpp is compiled.
The new temporary save, executable and decision tape are disposed after test.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK))
spec=importlib.util.spec_from_file_location("_recorded_live_setup",HERE.parent/"AvZ2Live/check.py")
live=importlib.util.module_from_spec(spec);sys.modules[spec.name]=live;spec.loader.exec_module(live)
from research_replay import Recorder,load,replay

def run(game_dir,driver,dotnet,cxx):
    with tempfile.TemporaryDirectory(prefix="avz2-true-fog-recorded-") as tmpname:
        tmp=Path(tmpname)
        exe=tmp/("fog-own.exe" if os.name=="nt" else "fog-own")
        subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
            str(SDK/"entry.cpp"),str(HERE.parent/"AvZ2Live/fog.cpp"),"-o",str(exe)],check=True)
        tape=tmp/"visible-decisions.jsonl"
        c=live.ObservedClient([dotnet,"exec","--runtimeconfig",str(game_dir/"Lawn.runtimeconfig.json"),
            "--depsfile",str(game_dir/"Lawn.deps.json"),str(driver),str(tmp/"saves"),
            "--isolated-fog-fixture"], cwd=game_dir,version=2)
        try:
            before=live.setup_fog(c)
            assert before["state"]["sun"]==50 and not before["state"]["plants"],before
            initial=live.pool.wait(lambda:next((q for q in c.qa if q[:2]==["FOGQA","initial"]),None),lambda q:q is not None,timeout=10)
            assert int(initial[3])==50 and int(initial[4])==0,initial
            rec=Recorder(tape)
            successful=False
            try:
                stats=live.runtime.run_live(c,str(exe),timeout=120,poll_interval=.05,max_frames=1800,trace=rec)
                assert stats["requests"]==1 and stats["receipts"]==1,stats
                final=c.ask("snapshot")
                assert final["active"] and final["state"]["mode"]=="SurvivalEndlessStage4",final
                assert final["state"]["sun"]==50 and len(final["state"]["plants"])==1,final
                target=final["state"]["plants"][0]
                assert (target["type"],target["row"],target["col"])==("Puffshroom",1,4),final
                packet=next(p for p in final["state"]["seeds"] if p["type"]=="Puffshroom")
                assert not packet["ready"] and packet["cooldown"]>0,packet
                assert final["state"]["enemiesHidden"] and not final["state"]["zombies"],final
                spawn=next(q for q in c.qa if q[:2]==["FOGQA","spawn"])
                assert int(spawn[3])>0,spawn
                successful=True
            finally:
                valid=rec.close(success=successful)
                if successful:assert valid,"complete game session must have a complete decision tape"
            print("REAL game: native fog wave spawned",int(spawn[3]),"enemy/enemies; public view hides all.",
                  "R1C4 Puffshroom, sun 50->50, cooldown",packet["cooldown"],"native stats",stats,flush=True)
        except BaseException:
            print("Recent game diagnostics:",list(c.recent_output),flush=True)
            raise
        finally:
            c.close()
            c.process.terminate()
            c.process.wait(15)
        # This is the explicit process boundary. Nothing from the real game is
        # reachable by the offline decision worker; only the captured native wire.
        assert c.process.poll() is not None
        frames=load(tape)
        assert len(frames)==stats["frames"] and len(frames)>7
        headers=[f["input"][0].split() for f in frames]
        assert all(h[0]=="FRAME" and h[8]=="3" and h[9]=="1" and h[12]=="0" for h in headers),headers[-1]
        assert all(not any(line.startswith("Z ") for line in f["input"]) for f in frames)
        ops=[line for f in frames for line in f["output"] if line.startswith("OP ")]
        ack=[line for f in frames for line in f["input"] if line.startswith("R ")]
        assert ops==["OP 1 card 8 1 4"] and len(ack)==1 and ack[0].startswith("R 1 planted "), (ops,ack)
        assert frames[-1]["output"]==["DONE"]
        assert any(int(h[3])>=1 for h in headers) # actual first wave in the recorded public framing
        epoch=frames[0]["epoch"];first,last=frames[0]["tick"],frames[-1]["tick"]
        assert all(f["epoch"]==epoch for f in frames)
        assert all(a["tick"]<b["tick"] for a,b in zip(frames,frames[1:]))
        digest=hashlib.sha256(tape.read_bytes()).hexdigest()
        counts=(sum(len(f["input"]) for f in frames),sum(len(f["output"]) for f in frames))
        print("TAPE verified: complete",len(frames),"frames","epoch",epoch,"ticks",first,last,
              "wire records",counts,"bytes",tape.stat().st_size,"sha256",digest,"ack",ack[0],flush=True)
        report=replay(tape,exe,timeout=30)
        assert report=={"ok":True,"framesCompared":len(frames),"firstMismatch":None},report
        print("PASS real native fog decision replay after game process termination:",
              "framesCompared",report["framesCompared"],"differences 0","tick range",first,last,
              "input/output records",counts,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("game_dir",type=Path);p.add_argument("driver",type=Path);p.add_argument("dotnet")
    p.add_argument("--cxx",default="g++")
    a=p.parse_args()
    os.environ.setdefault("DOTNET_PROCESSOR_COUNT","2")
    os.environ.setdefault("LP_NUM_THREADS","2")
    dotnet=str(Path(a.dotnet).resolve()) if Path(a.dotnet).exists() else a.dotnet
    run(a.game_dir.resolve(),a.driver.resolve(),dotnet,a.cxx)
if __name__=="__main__":main()
