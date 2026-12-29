"""Pinned official full tutorial examples, extracted byte-exact from fences.
The state-hook source is safe logging-only; the runner source only issues
ordinary Blover when it observes a visible balloon. No upstream project,
downloaded executable, memory hooks, copied code in NEXT, or private state.
"""
import hashlib,pathlib,re,zipfile,subprocess,tempfile,os,argparse
ROOT=pathlib.Path(__file__).resolve().parents[3]
SDK=ROOT/"tools/avz-next/v2rt"
PREFIX="AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f/tutorial/"
SOURCES={
 "logger":("25state_hook.md","2cd157f4d7604d674056c94235bbff6faee8b61668ff367f566ee4ff0f8fc855",
    b'AOnEnterFight(logger.Info(',112,"6e68024828d9d516f450028f646afd2856cec1131267392fb57de49b8b12d480"),
 "coroutine":("19coroutine.md","9409328b8bea695b303bb7b4a936762597b9588deac208531de5271301ad41d9",
    b'ACoroutine Func1()',639,"3715bf9d8d8d6d2e61de6251afd6d8f2a5e13d84c4845a931be15d526c44adf7"),
 "blover":("22tick_runner.md","e436bc85361a9df3073f3dfcb0a8226a6391082f7654a8a858421af36c93f9d9",
    b'void UseBlover()',760,"cb41757b3726a2d78cef1beaba88bbee0c15f9aa50b6ab2382382cd5c19df76b")
}
def source(archive,kind):
    name,file_sha,marker,length,digest=SOURCES[kind]
    with zipfile.ZipFile(archive) as z:raw=z.read(PREFIX+name)
    assert hashlib.sha256(raw).hexdigest()==file_sha
    matches=[m.group(1) for m in re.finditer(rb"`\x60\x60(?:cpp|c\+\+|C\+\+)?[ \t]*\r?\n(.*?)\x60\x60\x60",raw,re.S)
             if marker in m.group(1) and b"void AScript()" in m.group(1)]
    assert len(matches)==1 and len(matches[0])==length and hashlib.sha256(matches[0]).hexdigest()==digest
    return matches[0]
def main():
    p=argparse.ArgumentParser();p.add_argument("reference",type=pathlib.Path);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="avz7-original-tutorial-") as tmp:
        for kind in SOURCES:
            data=source(a.reference,kind);f=pathlib.Path(tmp)/(kind+".cpp");f.write_bytes(data)
            exe=pathlib.Path(tmp)/kind
            subprocess.run(["g++","-std=c++20","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(f),"-o",str(exe)],check=True)
            if kind=="logger":
                env=os.environ.copy();env["PVZ_AVZ2_FIGHT_HOOKS"]="1"
                wire="FRAME 5 10 0 -1 -1 100 5 0 0 1 0 0 0\nS 1 0 1 0\nEND\nEXIT completed 0\nEND\n"
                r=subprocess.run([str(exe)],input=wire,text=True,env=env,capture_output=True,timeout=5)
                assert r.returncode==0 and r.stdout=="READY 1\nHOOKS 1\nEND\nDONE\n" and r.stderr.count("游戏开始了")==1,r
            elif kind=="coroutine":
                env=os.environ.copy()
                env["PVZ_AVZ2_FIGHT_HOOKS"]=env["PVZ_AVZ2_ACTIVE_SCRIPT"]="1"
                wire="".join(f"FRAME 5 {t} 0 -1 -1 100 5 0 0 1 0 0 0\nS 1 0 1 0\nEND\n" for t in (0,100,200,400,600))+"EXIT completed 0\nEND\n"
                r=subprocess.run([str(exe)],input=wire,text=True,env=env,capture_output=True,timeout=5)
                assert r.returncode==0 and r.stdout=="READY 1\nHOOKS 1\nACTIVE 1\n"+"END\n"*5+"DONE\n",r
                assert [x.removeprefix("NEXT [INFO] ") for x in r.stderr.splitlines()]==["Func1() 100","Func2() 200","Func1() 300","Func2() 400"],r
                old=dict(env);old.pop("PVZ_AVZ2_ACTIVE_SCRIPT")
                rejected=subprocess.run([str(exe)],input="",text=True,env=old,capture_output=True,timeout=5)
                assert rejected.returncode==2 and "--active-script" in rejected.stderr,rejected
            else:
                # Visible balloon at 49, not hidden, selected ordinary Blover
                # active and ready. Exact original code, synthetic wire only.
                wire=("FRAME 5 10 0 -1 -1 100 5 0 0 1 0 1 0\nS 1 27 1 0\nZ 7 16 1 51 200\nSEEDCD 1\nCD 1 1 750 0\nEND\n"
                      "FRAME 5 11 0 -1 -1 100 5 0 0 1 0 1 0\nS 1 27 1 0\nZ 7 16 1 49 200\nSEEDCD 1\nCD 1 1 750 0\nEND\n"
                      "FRAME 5 13 0 -1 -1 0 5 0 0 1 1 0 1\nS 1 27 0 750\nP 2 27 1 1 300 0\nR 1 planted 12\nSEEDCD 1\nCD 1 0 750 0\nEND\n")
                r=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,timeout=5)
                assert r.returncode==2 and r.stdout=="READY 1\nEND\nOP 1 card 27 1 1\nEND\nEND\n" and "host disconnected without stop" in r.stderr,r
            print("PASS exact complete original tutorial",kind,"bytes",len(data),"SHA256",hashlib.sha256(data).hexdigest(),"synthetic wire only",flush=True)
if __name__=="__main__":main()
