"""Actual isolated daytime PoolSmoke. Natural zombie, legal Ice + Coffee;
then real AvZ2 worker observes age and countdown progression, no injections."""
import argparse,importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
spec=importlib.util.spec_from_file_location("real_fixture",HERE.parent/"AvZ2Live/check.py")
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
def now(c,*op):
    s=c.ask("snapshot")
    q=c.ask("nowop",s["epoch"],s["tick"],100,*op)
    assert q.get("ok"),q
    return fixture.pool.wait(lambda:c.ask("ack",q["id"]),lambda r:r.get("result")!="pending",timeout=12)
def main(a):
    os.environ.setdefault("DOTNET_PROCESSOR_COUNT","2")
    os.environ.setdefault("LP_NUM_THREADS","2")
    with tempfile.TemporaryDirectory(prefix="pvz-zdetail-live-") as t:
        t=pathlib.Path(t);exe=t/"observe"
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"live.cpp"),"-o",str(exe)],check=True)
        g=pathlib.Path(a.game).resolve();d=pathlib.Path(a.driver).resolve()
        c=fixture.ObservedClient([a.dotnet,"exec","--runtimeconfig",str(g/"Lawn.runtimeconfig.json"),
            "--depsfile",str(g/"Lawn.deps.json"),str(d),str(t/"saves"),"--isolated-pool-fixture"],cwd=g,version=2)
        try:
            fixture.pool.setup_pool(c)
            # Ice first, waiting until a naturally appearing visible enemy
            # before waking it through the actual ordinary coffee card.
            ready=fixture.pool.wait(lambda:c.ask("frame"),lambda f:f.get("ok") and any(x["type"]==14 and x["ready"] for x in f["seeds"]),timeout=85)
            print("NATIVE ICE READY",ready["tick"],flush=True)
            ice=now(c,"card",14,1,1)
            assert ice["result"]=="planted",ice
            visible=fixture.pool.wait(lambda:c.ask("frame"),lambda f:f.get("ok") and any(z.get("existTime",0)>0 for z in f["zombies"]),timeout=90)
            before={z["id"]:z for z in visible["zombies"]}
            assert all(z["freezeCountdown"]==0 and z["slowCountdown"]==0 for z in before.values()),before
            print("BEFORE",visible["tick"],before,flush=True)
            coffee=now(c,"card",35,1,1)
            assert coffee["result"]=="planted",coffee
            print("LEGAL",ice,coffee,flush=True)
            trace=[]
            result=fixture.runtime.run_live(c,str(exe),timeout=40,poll_interval=.035,max_frames=1000,trace=trace.append)
            assert result["requests"]==0 and result["receipts"]==0,result
            pairs=[]
            for event in trace:
                if event.get("kind")!="frame":continue
                f=event["frame"]
                for z in f["zombies"]:
                    if z["id"] in before and z["freezeCountdown"]>0 and z["slowCountdown"]>0:
                        pairs.append((f["tick"],z))
            found=None
            for t1,z1 in pairs:
                for t2,z2 in pairs:
                    if z1["id"]==z2["id"] and t2-t1>=15 and z2["existTime"]-z1["existTime"]==t2-t1 and z1["slowCountdown"]-z2["slowCountdown"]==t2-t1 and z1["freezeCountdown"]-z2["freezeCountdown"]==t2-t1:
                        found=(t1,z1,t2,z2);break
                if found:break
            assert found,("no same visible before/after progression",pairs[:5])
            print("PASS live real zombie detail",json.dumps(found),"host",result,flush=True)
        except Exception:
            print("recent native output",list(c.recent_output),flush=True);raise
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("game");p.add_argument("driver");p.add_argument("dotnet")
    main(p.parse_args())
