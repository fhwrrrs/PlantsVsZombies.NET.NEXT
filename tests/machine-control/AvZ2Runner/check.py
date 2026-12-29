"""Run actual separately compiled observed-frame SDK executable; synthetic wire,
not native game timing. Duplicate wire ticks are intentionally injected."""
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"

def frame(t):
    return f"FRAME 2 {t} 1 10 -1 50 6 2 0 0 0 0 0\nEND\n"

def main():
    with tempfile.TemporaryDirectory(prefix="avz2-runner-qa-") as d:
        exe=Path(d)/"runner-check"
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror",
                        "-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"runner.cpp"),
                        "-o",str(exe)],check=True)
        wire="".join(frame(t) for t in (10,10,11,11,12,13,14))
        p=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,timeout=10)
        assert p.returncode==0,(p.stderr,p.stdout)
        assert p.stdout=="READY 1\n"+"END\n"*6+"DONE\n",p.stdout
        assert "Start rejected; operation already registered" in p.stderr,p.stderr
        assert p.stderr.count("stopped; GoOn rejected")==2,p.stderr
        print("PASS actual C++20 wire runner: timed phase first; [-20,20] asc; -1, tie ordering; duplicate observation suppression; Start registration only; timed-created runner this frame, battle-created runner next frame; pause/resume/restart/stop/lifetime and capacity")
if __name__=="__main__":main()
