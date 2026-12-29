"""Negative original FE runner integration check. No original plugin/build/execution."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"AvZ2Audit"))
from audit import read_pinned
from compile_subsets import PREAMBLE, exact_span

SDK=HERE.parents[2]/"tools/avz-next/v2rt"
# Native FE class delimiters + its original actual state fields + full hooks.
# We do not fabricate AStateHook, the unimplemented observation/move helpers,
# or a dummy Processor; omitted strategy dependencies remain compile errors.
SPANS=[("util.h",40,54),("processor.h",38,39),("processor.h",490,490),
       ("processor.h",498,501),("processor.h",506,509),("processor.h",522,524),
       ("processor.h",528,561),("processor.h",855,855)]

def main(checkout):
    files=read_pinned(Path(checkout))
    header=(SDK/"include/avz.h").read_bytes()
    local_utils=(SDK/"include/avz_local_utils.h").read_bytes()
    with tempfile.TemporaryDirectory(prefix="avz2-fe-runner-negative-") as d:
        tmp=Path(d); inc=tmp/"include"; inc.mkdir(); (inc/"avz.h").write_bytes(header); (inc/"avz_local_utils.h").write_bytes(local_utils)
        source=tmp/"fe_runner_fragment.cpp"
        data=bytearray(PREAMBLE)
        for span in SPANS:
            raw=exact_span(files,span);data.extend(raw)
            if not raw.endswith(b"\n"):data.extend(b"\n")
            print("original span",span,hashlib.sha256(raw).hexdigest())
        source.write_bytes(data)
        command=[shutil.which("g++"),"-std=c++23","-pedantic-errors","-fsyntax-only",
                 "-fno-diagnostics-show-caret","-fmax-errors=15","-I"+str(inc),str(source)]
        p=subprocess.run(command,capture_output=True,text=True,timeout=45,
                         env={"PATH":"/usr/bin:/bin","LC_ALL":"C","LANG":"C"})
        print("SDK header SHA256",hashlib.sha256(header).hexdigest(),"compiler exit",p.returncode)
        if "fatal error:" in p.stderr:
            raise RuntimeError("invalid dependency audit compiler setup: "+p.stderr)
        if p.returncode==0:
            print("This original hook excerpt compiled; that would still not be full Processor/FE compilation.")
        else:
            print("BLOCKED: original FE _EnterFight/_ExitFight (complete methods; partial class) NOT compiled")
            print("\n".join(x.replace(str(tmp)+"/","") for x in p.stderr.splitlines() if "error:" in x))
if __name__=="__main__":main(sys.argv[1])
