"""Actual C++ runner against synthetic observed frames, no engine claims."""
from pathlib import Path
import subprocess,tempfile
HERE=Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
def main():
    with tempfile.TemporaryDirectory(prefix="avz2-events-") as t:
        exe=Path(t)/"events"
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror",
                        "-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"events.cpp"),"-o",str(exe)],check=True)
        wire="".join(f"FRAME 1 {tick} 1 10 -1 50 6 2 0 0 0 0 0\nEND\n" for tick in (10,10,11,12,14,15,16,17))
        result=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,timeout=10)
        assert result.returncode==0,(result.stderr,result.stdout)
        assert result.stdout=="READY 1\n"+"END\n"*7+"DONE\n",result.stdout
        print("PASS actual C++20 timed bool session: exact due, repeated distinct samples, false completion, stop-before-due, skipped time count; ACoFunctor copy; cooperative runner Pause/GoOn/Stop and lease.")
if __name__=="__main__":main()
