"""Real ordinary game, first-party PoolSmoke fixture only; new disposable profile."""
import argparse,hashlib,importlib.util,json,os,queue,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2];SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(ROOT/"tests/machine-control/PoolSmoke"))
from check import setup_pool
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);sys.modules[name]=obj;spec.loader.exec_module(obj);return obj
trace=load("native_lifecycle_trace",ROOT/"tests/machine-control/CobSmoke/check.py")
host=load("native_lifecycle_host",SDK/"host.py")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def wait(fn,pred,max_s):
    end=time.monotonic()+max_s
    while time.monotonic()<end:
        value=fn()
        if pred(value):return value
        time.sleep(.02)
    raise TimeoutError("native wait exhausted")
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument("game",type=Path);ap.add_argument("dotnet");ap.add_argument("output",type=Path)
    ap.add_argument("--mode",choices=("cross-wave","worker-error","epoch-pause","parent-disconnect"),default="cross-wave")
    ap.add_argument("--driver",default="PoolSmoke.dll")
    ap.add_argument("--sdk",type=Path,default=SDK,help="optional immutable SDK build snapshot")
    args=ap.parse_args();game=args.game.resolve();output=args.output.resolve();driver=game/args.driver;sdk=args.sdk.resolve()
    if output.exists() or not output.parent.is_dir():ap.error("output must be a new file in an existing directory")
    if not (game/"Content/resources.xml").is_file() or not driver.is_file():ap.error("native driver/resources required")
    for k in tuple(os.environ):
        if k.startswith("PVZ_"):os.environ.pop(k)
    os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_QA_COB_LIFECYCLE=args.mode)
    fields=dict(mode=args.mode,gameSha=sha(game/"Lawn.dll"),driverSha=sha(driver),hostSha=sha(SDK/"host.py"),sdkSha=sha(sdk/"include/avz.h"))
    records=[];wave_frames={};state={"first":None,"last":None}
    with tempfile.TemporaryDirectory(prefix="cob-lifecycle-") as tmp:
        d=Path(tmp);exe=d/"worker"
        subprocess.run(["g++","-std=c++23","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(sdk/"include"),str(sdk/"entry.cpp"),str(HERE/"lifecycle.cpp"),"-o",str(exe)],check=True)
        fields["workerSha"]=sha(exe)
        c=trace.TraceClient([args.dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(d/"saves"),"--isolated-pool-fixture"],cwd=game,version=2)
        try:
            init=setup_pool(c,deck=[3,0,1,16,34,47,35,14,62])
            fields["initial"]={k:init[k] for k in ("tick","wave","epoch","eventSequence")}
            fields["initialCobs"]=[p for p in init["state"]["plants"] if p["type"]=="Cobcannon"]
            def record(r):
                if r.get("kind") in ("ack","queued","cob-impacts","fight-exit"):
                    records.append(r);print(r,flush=True)
                elif r.get("kind")=="frame":
                    f=r["frame"]
                    wave_frames.setdefault(f["wave"],dict(tick=f["tick"],anchor=f.get("waveStart"),epoch=f["epoch"]))
                    state["last"]={k:f[k] for k in ("epoch","tick","wave")}
                    if not state["first"]:state["first"]=state["last"].copy()
            try:
                stats=host.run_live(c,exe,timeout=350,max_frames=6000,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=True,cob_impacts=True,fight_hooks=True)
                fields["result"]=stats
            except Exception as e:
                fields["hostError"]={"type":type(e).__name__,"message":str(e)}
                if args.mode=="cross-wave":raise
            wave_q=[r for r in records if r["kind"]=="queued" and r["op"]=="wavecob"]
            wave_a=[r for r in records if r["kind"]=="ack" and r["op"]=="wavecob"]
            if args.mode=="cross-wave":
                assert len(wave_q)==len(wave_a)==3,(wave_q,wave_a)
                expected={(q["args"][0],q["args"][1]):(q,a) for q in wave_q for a in wave_a if q["rid"]==a["rid"]}
                first,second=expected[1,20],expected[2,-95]
                assert first[1]["result"]==second[1]["result"]=="fired",expected
                failed=[a for a in wave_a if a["result"]=="cob-not-ready"];assert len(failed)==1,wave_a
                ev=c.ask("events",init["eventSequence"])
                assert ev["ok"],ev
                anchors={e["wave"]:e["tick"] for e in ev["events"] if e["kind"]=="wave"}
                fields["anchors"]=anchors
                assert first[1]["observedTick"]==anchors[1]+20 and second[1]["observedTick"]==anchors[2]-95,(wave_a,anchors)
                fq=next(q for q in wave_q if q["rid"]==failed[0]["rid"])
                assert failed[0]["observedTick"]==anchors[1]+fq["args"][1]
                impacts=[e for r in records if r["kind"]=="cob-impacts" for e in r["impacts"]]
                assert len(impacts)==2 and sorted(e["row"] for e in impacts)==[2,4],impacts
                assert stats["requests"]==stats["receipts"]
            else:
                assert len(wave_q)==1 and not wave_a,(wave_q,wave_a)
                assert "hostError" in fields,fields
                q=wave_q[0]
                status=c.ask("sync","status");fields["afterHostSync"]=status
                assert not status["armed"],status
                if args.mode=="worker-error":
                    assert fields["hostError"]["type"]=="EOFError",fields
                    initialAck=c.ask("ack",q["gameId"]);fields["afterHostAck"]=initialAck
                    final=wait(lambda:c.ask("ack",q["gameId"]),lambda a:a["result"]!="pending",10)
                    fields["laterAck"]=final
                    # The current API only releases sync, it does not revoke accepted future orders.
                    assert initialAck["result"]=="pending" and final["result"]=="fired",fields
                    ev=c.ask("events",init["eventSequence"]);fields["events"]=ev
                    target=next(e["tick"] for e in ev["events"] if e["kind"]=="wave" and e["wave"]==q["args"][0])+q["args"][1]
                    assert final["observedTick"]==target
                elif args.mode=="epoch-pause":
                    final=wait(lambda:c.ask("ack",q["gameId"]),lambda a:a["result"]!="pending",7);fields["cancelAck"]=final
                    assert final["result"]=="cancelled-state-changed",fields
                    resumed=wait(lambda:c.ask("snapshot"),lambda s:s["active"] and s["epoch"]!=init["epoch"],7)
                    fields["resumed"]={k:resumed[k] for k in ("tick","epoch","wave","active")}
                    stale=c.ask("waveop",init["epoch"],1,1000,"rawcob",1,3,2,770)
                    fields["staleEpochRefused"]=stale
                    assert stale.get("error")=="stale-epoch",stale
                    again=c.ask("ack",q["gameId"]);assert again==final
                else:
                    assert fields["hostError"]["type"]=="EOFError",fields
                    pending=c.ask("ack",q["gameId"]);assert pending["result"]=="pending",pending
                    ev=c.ask("events",init["eventSequence"])
                    anchor=next(e["tick"] for e in ev["events"] if e["kind"]=="wave" and e["wave"]==q["args"][0])
                    deadline=anchor+q["args"][1]
                    fields["closedWhilePending"]=pending
                    fields["nativeDeadline"]=deadline
                    c.close()
                    # Control channel is closed. Only read the QA driver's
                    # independent stdout clock/projectile observations.
                    observed=[]
                    def observe():
                        while True:
                            try:observed.append(c.traces.get_nowait())
                            except queue.Empty:break
                        return observed
                    def advanced(rows):
                        return any(int(r.split()[2])>deadline+450 for r in rows if r.startswith("POOLQA lifecycle-clock ") and r.split()[4]=="False")
                    tail=wait(observe,advanced,15)
                    assert c.process.poll() is None,"game unexpectedly stopped"
                    assert not any(r.startswith(("POOLQA projectile ","POOLQA impact ")) or
                                   (r.startswith("POOLQA state ") and "CobcannonFiring" in r) for r in tail),tail
                    fields["disconnectedNativeProgress"]=tail
            fields["pass"]=True
        except Exception as e:
            fields["pass"]=False;fields["failure"]=repr(e);print("LAST",list(c.recent_output),flush=True);raise
        finally:
            fields["records"]=records;fields["frameBounds"]=state;fields["firstWaveFrames"]=wave_frames
            observed_tail=[]
            while True:
                try:observed_tail.append(c.traces.get_nowait())
                except queue.Empty:break
            fields["nativeTrace"]=observed_tail
            with output.open("x",encoding="utf-8") as f:json.dump(fields,f,indent=2)
            c.close()
            if c.process.poll() is None:c.process.terminate()
            c.process.wait(15)
    print("LIFECYCLE PASS",fields["mode"],fields.get("result"),fields.get("hostError"),flush=True)
if __name__=="__main__":run()
