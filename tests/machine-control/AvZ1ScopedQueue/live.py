"""Self-authored legacy time queue through actual isolated ordinary PCGL."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
LEGACY=ROOT/"tools/avz-next/legacy-runtime"
spec=importlib.util.spec_from_file_location("scoped_queue_fixture_shared",ROOT/"tests/machine-control/AvZ2ReplayCheckpoint/live.py")
shared=importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)

def run(game,driver,dotnet,output):
    game=Path(game).resolve()
    driver=Path(driver).resolve()
    for k in list(os.environ):
        if k.startswith("PVZ_AVZ2_") or k in ("PVZ_AVZ_PRIVATE_FIXTURE","PVZ_REPLAY_CHECKPOINT_QA"):
            del os.environ[k]
    os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",
        LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_QA_QUEUE_MODE="native")
    with tempfile.TemporaryDirectory(prefix="avz-scoped-queue-native-") as directory:
        tmp=Path(directory)
        exe=tmp/"self"
        subprocess.run(["g++","-std=c++23","-Wall","-Wextra","-Werror","-pedantic-errors",
            "-I"+str(LEGACY),"-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"fixture.cpp"),"-o",str(exe)],check=True)
        c=shared.trace.TraceClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
            "--depsfile",str(game/"Lawn.deps.json"),str(driver),str(tmp/"saves"),
            "--isolated-maintenance-fixture"],cwd=game,version=2)
        try:
            shared.wait(lambda:c.ask("deckstate"),lambda r:r.get("ok") and r.get("ready"))
            events=[];anchor=[]
            def record(e):
                if e["kind"] in ("queued","ack"):
                    events.append(e);print(e,flush=True)
                if e["kind"]=="frame" and e["frame"]["wave"]==1 and e["frame"].get("waveStart") is not None:
                    a=e["frame"]["waveStart"]
                    if not anchor:anchor.append(a)
                    else:assert a==anchor[0]
            stats=shared.host.run_live(c,exe,timeout=130,poll_interval=.001,max_frames=2500,
                exact_sync=True,fight_hooks=True,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            queued=[e for e in events if e["kind"]=="queued"]
            ack=[e for e in events if e["kind"]=="ack"]
            assert len(anchor)==1 and stats["requests"]==stats["receipts"]==4,stats
            assert [e["op"] for e in queued]==["card","card","shovel","card"],queued
            assert [e["result"] for e in ack]==["planted","planted","shoveled","planted"],ack
            assert [e["tick"]-anchor[0] for e in queued]==[-1,0,0,2],(anchor,queued)
            proof=dict(self_authored=True,ordinary_game=True,actual_ack=ack,queued=queued,anchor=anchor[0],stats=stats,
                expected_native_relative_ticks=[-1,0,0,2],no_third_party_execution=True)
            Path(output).write_text(json.dumps(proof,indent=2))
            print("SCOPED_QUEUE_NATIVE_PASS",proof,flush=True)
        finally:
            c.close()
            c.process.terminate()
            c.process.wait(15)
if __name__=="__main__":run(*sys.argv[1:])
