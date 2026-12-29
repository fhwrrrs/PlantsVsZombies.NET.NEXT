"""Native software-GL pool test using the existing authorized disposable fixture."""
import argparse,importlib.util,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
pool=ROOT/"tests/machine-control/PoolSmoke"
sys.path.insert(0,str(pool))
from check import setup_pool,Client,wait
rt=ROOT/"tools/avz-next/v2rt"
spec=importlib.util.spec_from_file_location("_plantreject_rt",rt/"host.py")
host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
class StartupClient(Client):
    def ask(self,*fields,timeout=180):
        return super().ask(*fields,timeout=timeout)

def raw_live(c):
    expected=[(0,3,5,11,"illegal-cell:NotOnWater"),(16,1,5,3,"illegal-cell:OnlyInPool"),
              (16,3,5,0,"planted"),(0,3,5,0,"planted"),(1,3,5,1,"illegal-cell:NotHere")]
    expired=0
    for kind,row,col,reason,result in expected:
        for retry in range(9):
            f=wait(lambda:c.ask("frame-reject"),lambda r:r.get("complete") and r.get("plantReject",{}).get("available"))
            selected={r["type"]:r["cells"] for r in f["plantReject"]["rows"]}
            got=selected[kind][(row-1)*9+col-1]
            assert got=="0123456789ABCD"[reason],(kind,row,col,got,reason)
            q=c.ask("nowop",f["epoch"],f["tick"],256,"card",kind,row,col)
            if not q.get("ok"):
                assert q.get("error")=="expired-observation",q
                expired+=1;continue
            a=wait(lambda:c.ask("ack",q["id"]),lambda r:r.get("ok") and r.get("result")!="pending")
            assert a["result"]==result,(kind,row,col,got,a)
            print("NATIVE RAW",json.dumps({"type":kind,"row":row,"col":col,"prediction":reason,"observedTick":f["tick"],"ack":a}),flush=True)
            break
        else:raise RuntimeError("too many explicitly expired observations")
    print("PASS raw-v2 independent live terrain/occupancy prediction and actual ACK; expired retries",expired,flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("game");p.add_argument("driver");p.add_argument("--dotnet",default="dotnet");p.add_argument("--raw",action="store_true")
    a=p.parse_args();game=pathlib.Path(a.game).resolve()
    with tempfile.TemporaryDirectory(prefix="plantreject-native-") as tmp:
        d=pathlib.Path(tmp);exe=d/"probe"
        if not a.raw:subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(rt/"include"),str(rt/"entry.cpp"),str(pathlib.Path(__file__).with_name("live.cpp")),"-o",str(exe)],check=True)
        driver=pathlib.Path(a.driver).resolve()
        c=StartupClient([a.dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(d/"saves"),"--isolated-pool-fixture"],cwd=game,version=2)
        try:
            setup_pool(c)
            if a.raw:raw_live(c);result={"mode":"raw-v2"}
            else:
                report=[]
                def trace(ev):
                    report.append(ev)
                    if ev["kind"]=="ack":print("HOST",ev,flush=True)
                result=host.run_live(c,exe,timeout=90,poll_interval=.01,trace=trace,plant_reject=True)
                all_acks=[e["result"] for e in report if e["kind"]=="ack" and e.get("op")=="card"]
                acks=[r for r in all_acks if r!="expired-observation"]
                print("Explicitly expired native observations:",all_acks.count("expired-observation"),flush=True)
                assert acks==["illegal-cell:NotOnWater","illegal-cell:OnlyInPool","planted","planted","illegal-cell:NotHere"],acks
            f=wait(lambda:c.ask("frame"),lambda r:r.get("complete") is True)
            assert f.get("plantReject") is None,"nonopt-in frame must not include table"
            assert f["sun"]==1375 and any(x["type"]==0 and x["row"]==3 and x["col"]==5 for x in f["plants"])
            print("PASS actual paired native terrain/occupancy rejection and planted results",result,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":main()
