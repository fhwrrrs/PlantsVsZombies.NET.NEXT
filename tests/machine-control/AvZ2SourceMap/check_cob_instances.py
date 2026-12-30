"""Second pass: explicit manager instances and member scopes, via real CLI+worker."""
import hashlib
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
fixture=HERE.parent/"AvZ2Cob/policy.cpp"
spec=importlib.util.spec_from_file_location("policy_check",fixture.with_name("check.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def main():
    original=fixture.read_text()
    # First-party fixture, same policy with explicit scoped member state.
    # Same-named unrelated member method must not be treated as legacy AvZ.
    code=original.replace("void AScript(){","""
namespace {
  struct Group { ACobManager manager; } group;
  struct Unrelated { void pao(int,int){} };
  struct Other { Unrelated pao_operator; } unrelated;
}
#define MANAGER group.manager
void AScript(){
  unrelated.pao_operator.pao(2,9);
""").replace("aCobManager","MANAGER")
    with tempfile.TemporaryDirectory(prefix="cob-instance-map-") as t:
        root=Path(t);inp=root/"input";inp.mkdir()
        src=inp/"policy.cpp";src.write_text(code)
        rows=[]
        for index in range(2):
            dest=root/f"port-{index}";manifest=root/f"map-{index}.json"
            q=subprocess.run([sys.executable,str(SDK/"source_map.py"),str(src),"--write-partial",
                              "--out",str(dest),"--report",str(manifest)],text=True,capture_output=True)
            assert q.returncode==2,(q.returncode,q.stderr)
            report=json.loads(manifest.read_text());row=report["files"][0]
            assert row["status"]=="requires-review" and {x["code"] for x in row["findings"]}=={"native-cannon-contract"}
            assert (dest/"policy.cpp").read_bytes()==src.read_bytes()
            assert row["input_sha256"]==row["output_sha256"]==hashlib.sha256(src.read_bytes()).hexdigest()
            rows.append(report)
        assert rows[0]==rows[1]
        for std in ("c++20","c++23"):
            exe=root/std
            subprocess.run([os.environ.get("CXX","g++"),"-std="+std,"-pedantic-errors","-Wall","-Wextra","-Werror",
                            "-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(root/"port-0/policy.cpp"),"-o",str(exe)],check=True)
            out=m.run(exe,[m.frame(20,(1,1)),m.frame(22,(0,0),[(1,"fired",21),(2,"fired",21)]),
                           m.frame(24,(1,0),[(3,"fired",23)]),m.frame(26,(0,0),[(4,"fired",25)])])
            assert out[-1]=="DONE"
            assert [s for s in out if s.startswith("OP ")]==["OP 1 rawcob 1 3 2 770","OP 2 rawcob 5 3 5 880",
                                                           "OP 3 rawrecover 5 3 4 880 12","OP 4 rawcob 1 3 2 770"]
            print(std,"scope/macro fixture: deterministic CLI, bytes unchanged; 4/4 simulated receipts, DONE")

if __name__=="__main__":
    if not __debug__:raise SystemExit("QA assertions must be enabled")
    main()
