"""One ordinary visible-state observation on a new copy of a synthetic slow high-wave fixture."""
import argparse,hashlib,importlib.util,json,os,pathlib,shutil,subprocess,sys,time
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2];SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(ROOT/"tests/machine-control/LatePool2000"))
from check import Trace,wait
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
runtime=load("zstate_runtime",SDK/"host.py")
def main(a):
    base=pathlib.Path(a.base).resolve()
    if base.parent!=pathlib.Path("/tmp") or not base.name.startswith("pvz-wave2000-"):raise ValueError("isolated fixture only")
    src=base/"slow-source"/"isolated";dst=base/"state-run"/"isolated"
    save=src/"docs/userdata/game1_13.dat"
    assert (src/"qa-generated-checkpoint-slow").is_file() and save.is_file() and not dst.exists()
    before=hashlib.sha256(save.read_bytes()).hexdigest()
    shutil.copytree(src,dst)
    game=pathlib.Path(a.game).resolve();drv=pathlib.Path(a.driver).resolve()
    exe=base/"observer"
    subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"live.cpp"),"-o",str(exe)],check=True)
    c=Trace([a.dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(drv),"play","slow",str(dst)],cwd=game,version=2)
    traces=[]
    try:
        snap=wait(lambda:s if (s:=c.ask("snapshot")).get("active") and s.get("wave")==19 else None)
        print("START",snap["tick"],"source",before,flush=True)
        stats=runtime.run_live(c,str(exe),timeout=80,poll_interval=.035,max_frames=2500,trace=traces.append,zombie_state=True)
        pairs={16:[],70:[]}
        for e in traces:
            if e.get("kind")!="frame":continue
            f=e["frame"]
            for z in f["zombies"]:
                k=z.get("state")
                if k in pairs:pairs[k].append((f["tick"],z))
        results={}
        for k,rows in pairs.items():
            for t1,z1 in rows:
                for t2,z2 in rows:
                    if z1["id"]!=z2["id"] or t2-t1<5:continue
                    if k==16 and z1["stateCountdown"]-z2["stateCountdown"]!=t2-t1:continue
                    if k==70 and not z1["circulationRate"]<z2["circulationRate"]:continue
                    results[k]=[t1,z1,t2,z2];break
                if k in results:break
        assert set(results)=={16,70},results
        ops=[x for x in traces if x.get("kind")=="queued"]
        configs=[x for x in traces if x.get("kind")=="ack" and x.get("op")=="collectcfg"]
        assert not ops and len(configs)==1 and configs[0]["result"]=="configured", (ops,configs)
        assert stats["requests"]==stats["receipts"]==1,stats
        print("PASS native visible state",json.dumps(results),"host",stats,flush=True)
    finally:
        if c.process.poll() is None:c.process.terminate()
        c.process.wait(15);c.ended.wait(2);c.close()
        assert hashlib.sha256(save.read_bytes()).hexdigest()==before
        print("SOURCE SHA unchanged",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("game","driver","dotnet","base"):p.add_argument(n)
    main(p.parse_args())
