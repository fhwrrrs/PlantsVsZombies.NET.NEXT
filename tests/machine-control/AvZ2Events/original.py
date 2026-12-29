"""Compile a bounded actual official 241030 public timed-bool example.

The official example is comment text; remove only leading '// ' and preserve
each remaining byte. No upstream project or remote binary is executed. The
optional live demonstration executes ONLY this reviewed six/seven-line
ordinary plant example in a purpose-built local callback shell and QA game.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,os,subprocess,sys,tempfile,zipfile
HERE=Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
MEMBER="AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_connector.h"
HASH="1d2d19f7ae80c9cc19a2f9aa6a137b93e041922d10030d025526ab8fce0cac82"
SPAN_HASH="4a16890adeec0fa9dbfdd85bc6e9a3e5f39eeca1168efdf4b32ba705eae4713f"
PREFIX=b"""#include <avz.h>
#include <cassert>
namespace {
void official_example() {
"""
SUFFIX=b"""
}
bool registered=false;
void sentinel(){
    auto id=AvZNext::LastRequestId();
    if(id==0)return;
    auto* ack=AvZNext::Ack(id);
    if(!ack)return;
    assert(id==1&&ack->result=="planted");
    if(AGetPlantIndex(1,1,AXPG_8)<0)return;
    assert(AGetMainObject()->Sun()==50);
    AvZNext::RequestStop();
}
}
void AScript(){
    AConnect([]{return !registered;},[]{registered=true;official_example();});
    AConnect([]{return registered;},sentinel);
}
"""
def main():
    p=argparse.ArgumentParser();p.add_argument("reference",type=Path);p.add_argument("--live",nargs=3,metavar=("GAME_DIR","DRIVER","DOTNET"));a=p.parse_args()
    with zipfile.ZipFile(a.reference) as z:raw=z.read(MEMBER)
    assert hashlib.sha256(raw).hexdigest()==HASH
    source=raw.splitlines(keepends=True)[46:53]
    assert hashlib.sha256(b"".join(source)).hexdigest()==SPAN_HASH and all(x.startswith(b"// ") for x in source)
    body=b"".join(x[3:] for x in source)
    with tempfile.TemporaryDirectory(prefix="avz6-official-excerpt-") as tmp:
        src=Path(tmp)/"official.cpp";src.write_bytes(PREFIX+body+SUFFIX)
        command=["g++","-std=c++20","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(SDK/"include")]
        subprocess.run([*command,"-fsyntax-only",str(src)],check=True)
        print("PASS official pinned 241030 connector example lines 47–53; source span SHA256",SPAN_HASH,"decommented bytes SHA256",hashlib.sha256(body).hexdigest(),flush=True)
        if not a.live:return
        exe=Path(tmp)/"official"
        subprocess.run([*command,str(SDK/"entry.cpp"),str(src),"-o",str(exe)],check=True)
        spec=importlib.util.spec_from_file_location("avz6_official_fixtures",HERE.parent/"AvZ2Live/check.py")
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        g,d=map(lambda x:Path(x).resolve(),a.live[:2]);dotnet=a.live[2]
        if d.parent!=g or not (g/"Content"/"resources.xml").is_file():
            raise ValueError("driver must be copied alongside the resource-backed isolated game")
        os.environ.setdefault("DOTNET_PROCESSOR_COUNT","2");os.environ.setdefault("LP_NUM_THREADS","2")
        c=module.ObservedClient([dotnet,"exec","--runtimeconfig",str(g/"Lawn.runtimeconfig.json"),"--depsfile",str(g/"Lawn.deps.json"),
             str(d),str(Path(tmp)/"saves"),"--isolated-fog-fixture"],cwd=g,version=2)
        try:
            before=module.setup_fog(c);trace=[]
            assert before["state"]["sun"]==50
            result=module.runtime.run_live(c,str(exe),timeout=80,poll_interval=.04,max_frames=2000,trace=trace.append)
            final=c.ask("snapshot")
            assert ["Puffshroom",1,1] in [[x["type"],x["row"],x["col"]] for x in final["state"]["plants"]]
            assert final["state"]["sun"]==50 and result["requests"]==result["receipts"]==1
            acts=[e for e in trace if e.get("kind")=="queued"]
            acks=[e for e in trace if e.get("kind")=="ack"]
            frames=[e["frame"] for e in trace if e.get("kind")=="frame"]
            assert len(acts)==len(acks)==1 and acks[0]["result"]=="planted"
            assert acts[0]["tick"]>=frames[0]["tick"]+100
            print("PASS actual native fog: official ordinary timed-session example produces one real Puff-shroom ACK",result,acts,acks,"sun 50 -> 50",flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":main()
