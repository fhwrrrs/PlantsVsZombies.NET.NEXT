"""Actual CLI -> unchanged first-party cannon fixture -> compiled worker wire."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SDK = ROOT / "tools/avz-next/v2rt"
fixture = HERE.parent / "AvZ2Cob/policy.cpp"
spec = importlib.util.spec_from_file_location("cob_fixture", fixture.with_name("check.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def main():
    original = fixture.read_bytes()
    with tempfile.TemporaryDirectory(prefix="cob-map-") as td:
        p = Path(td)
        inputs = p / "input"
        inputs.mkdir()
        src = inputs / fixture.name
        src.write_bytes(original)
        out = p / "port"
        manifest = p / "report.json"
        cli = subprocess.run([sys.executable, str(SDK/"source_map.py"), str(src),
                              "--adapt-observations", "--write-partial", "--out", str(out),
                              "--report", str(manifest)], capture_output=True, text=True)
        report = json.loads(manifest.read_text())
        assert cli.returncode == 2 and report["output_written"]
        row = report["files"][0]
        generated = out / fixture.name
        sha = hashlib.sha256(original).hexdigest()
        assert generated.read_bytes() == src.read_bytes() == fixture.read_bytes()
        assert row["input_sha256"] == row["output_sha256"] == sha
        assert row["findings"] and all(f["code"]=="native-cannon-contract" for f in row["findings"])
        for std in ("c++20", "c++23"):
            exe = p / std
            subprocess.run([os.environ.get("CXX", "g++"), "-std="+std, "-Wall", "-Wextra", "-Werror",
                            "-pedantic-errors", "-I"+str(SDK/"include"), str(SDK/"entry.cpp"), str(generated),
                            "-o", str(exe)], check=True)
            frames = [m.frame(20,(1,1)), m.frame(22,(0,0),[(1,"fired",21),(2,"fired",21)]),
                      m.frame(24,(1,0),[(3,"fired",23)]), m.frame(26,(0,0),[(4,"fired",25)])]
            lines = m.run(exe, frames)
            assert lines[-1]=="DONE"
            assert [s for s in lines if s.startswith("OP ")] == [
                "OP 1 rawcob 1 3 2 770", "OP 2 rawcob 5 3 5 880",
                "OP 3 rawrecover 5 3 4 880 12", "OP 4 rawcob 1 3 2 770"]
            print(std, "source_map CLI emitted reviewed copy; actual C++ cannon worker 4/4 simulated receipts; DONE")

if __name__ == "__main__":
    if not __debug__: raise SystemExit("QA must not disable assertions")
    main()
