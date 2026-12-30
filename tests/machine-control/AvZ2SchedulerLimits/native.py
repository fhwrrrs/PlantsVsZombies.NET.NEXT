"""Real NEXT ordinary profile, existing QA-only driver, separate new saves; no user game."""
import argparse,hashlib,importlib.util,json,os,sys,tempfile,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
s=ROOT/"tests/machine-control/AvZ2Events/live.py"
spec=importlib.util.spec_from_file_location("limits_native_existing_fixture",s)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("game",type=Path)
    p.add_argument("dotnet")
    p.add_argument("--sdk",type=Path,default=ROOT/"tools/avz-next/v2rt")
    p.add_argument("--output",type=Path,required=True,help="new JSON evidence file")
    p.add_argument("--label",default="candidate")
    p.add_argument("--expect-legacy-refusal",action="store_true")
    a=p.parse_args()
    game=a.game.resolve()
    a.output=a.output.resolve()
    if a.output.exists() or not a.output.parent.is_dir():
        p.error("--output must be a new file in an existing directory")
    a.sdk=a.sdk.resolve()
    drv=game/"PoolSmoke.dll"
    assert drv.is_file() and (game/"Lawn.dll").is_file() and (game/"Content/resources.xml").is_file()
    os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
    for key in tuple(os.environ):
        if key.startswith("PVZ_"):os.environ.pop(key,None)
    traces=[]
    result=None
    report={"gameSha":sha(game/"Lawn.dll"),"driverSha":sha(drv),"sdkHeaderSha":sha(a.sdk/"include/avz.h"),
            "sdkEntrySha":sha(a.sdk/"entry.cpp"),"hostSha":sha(ROOT/"tools/avz-next/v2rt/host.py"),
            "fixture":"ordinary PoolSmoke QA initial seeded cobs + 1500 sun; no later edits",
            "nativeGame":True,"privateProfile":False,"exactSync":True}
    with tempfile.TemporaryDirectory(prefix="limits-native-"+a.label+"-") as tmp:
        d=Path(tmp)
        exe=d/"strategy"
        subprocess.run(["g++","-std=c++23","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(a.sdk/"include"),
                        str(a.sdk/"entry.cpp"),str(HERE/"native.cpp"),"-o",str(exe)],check=True)
        report["workerSha"]=sha(exe)
        c=m.module.ObservedClient([a.dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
           "--depsfile",str(game/"Lawn.deps.json"),str(drv),str(d/"saves"),"--isolated-pool-fixture"],cwd=game,version=2)
        try:
            initial=m.module.pool.setup_pool(c,deck=[1,16,0,34,47,35,14,62,3])
            report["before"]=dict(tick=initial["tick"],sun=initial["state"]["sun"])
            assert initial["state"]["sun"]==1500
            assert ("Sunflower",2,5) not in {(q["type"],q["row"],q["col"]) for q in initial["state"]["plants"]}
            c.recording=True
            try:
                result=m.module.runtime.run_live(c,str(exe),timeout=60,poll_interval=.04,max_frames=30,fight_hooks=True,exact_sync=True,trace=traces.append)
            except Exception as e:
                report["errorType"]=type(e).__name__
                report["errorMessage"]=str(e)
                if not a.expect_legacy_refusal:raise
                assert isinstance(e,EOFError) and not any(x.get("kind")=="queued" for x in traces),str(e)
            final=c.ask("snapshot")
            acts=[e for e in traces if e.get("kind")=="queued"]
            acks=[e for e in traces if e.get("kind")=="ack"]
            plants=[q for q in final["state"]["plants"] if (q["type"],q["row"],q["col"])==("Sunflower",2,5)]
            report["after"]=dict(tick=final["tick"],sun=final["state"]["sun"],target=plants)
            report["actions"]=acts;report["receipts"]=acks
            report["framesObserved"]=[e["frame"]["tick"] for e in traces if e.get("kind")=="frame"]
            report["result"]=result
            report["nativeAckQueries"]=[r for f,r in c.requests if f[0]=="ack" and r.get("result")=="planted"]
            if a.expect_legacy_refusal:
                assert result is None and not plants and not acts and not acks
            else:
                assert result["requests"]==result["receipts"]==len(acts)==len(acks)==1,result
                assert acks[0]["result"]=="planted" and acks[0]["observedTick"]==acts[0]["tick"],acks
                assert len(plants)==1 and final["state"]["sun"]==1450,report["after"]
                assert report["nativeAckQueries"],"no real native ack query"
            report["pass"]=True
        except Exception as e:
            report["pass"]=False
            report["errorType"]=type(e).__name__;report["errorMessage"]=str(e)
            report["recentOutput"]=list(c.recent_output)
            print("Recent native output",list(c.recent_output),flush=True)
            raise
        finally:
            with a.output.open("x",encoding="utf-8") as f:
                json.dump(report,f,ensure_ascii=False,indent=2)
            c.close()
            if c.process.poll() is None:c.process.terminate()
            c.process.wait(15)
    print("LIMITS NATIVE VERIFIED",json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
