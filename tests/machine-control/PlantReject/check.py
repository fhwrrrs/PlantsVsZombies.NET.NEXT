"""Strict host/actual C++ runner and replay wire tests using policy-only fixture data."""
import os,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"tools/avz-next/v2rt"))
import host as h
import research_replay as rr
base={"ok":True,"kind":"full","complete":True,"epoch":1,"tick":10,"wave":1,"waveStart":10,
      "rows":6,"scene":3,"sun":100,"enemiesHidden":True,"plants":[],"zombies":[],"seeds":[
          {"slot":1,"type":0,"ready":True,"cooldown":0,"active":True,"initialCd":0,"elapsedCd":0},
          {"slot":2,"type":16,"ready":True,"cooldown":0,"active":True,"initialCd":0,"elapsedCd":0}],
      "placeItemsHidden":True,"placeItems":[],"plantReject":{"available":True,"rows":[
          {"type":0,"cells":"0000?????"*2+"BBBB?????"*2+"0000?????"*2},
          {"type":16,"cells":"3333?????"*2+"0000?????"*2+"3333?????"*2}]}}
old=list(h._encode(base,[]));new=list(h._encode(base,[],True,True,True,plant_reject=True))
assert new[-4]=="REJECT 2" and old[-1]=="END"
assert rr.Sequence().input(old)==(1,10) and rr.Sequence().input(new)==(1,10)
for item in [{"type":35,"cells":"0"*54},{"type":0,"cells":"0"*53},{"type":0,"cells":"X"*54}]:
    b=dict(base);b["plantReject"]={"available":True,"rows":[item]}
    try:list(h._encode(b,[],False,False,False,plant_reject=True));raise AssertionError("invalid accepted")
    except ValueError:pass
with tempfile.TemporaryDirectory(prefix="plant-reject-check-") as tmp:
    exe=pathlib.Path(tmp)/"runner";rt=ROOT/"tools/avz-next/v2rt"
    subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(rt/"include"),str(rt/"entry.cpp"),str(pathlib.Path(__file__).with_name("runner.cpp")),"-o",str(exe)],check=True)
    def run(records,version,expected=0):
        env=dict(os.environ)
        for key in ("PVZ_AVZ2_PLANT_REJECT","PVZ_AVZ2_PLACE_ITEMS","PVZ_AVZ2_SEED_CD","PVZ_AVZ2_ZOMBIE_DETAIL","PVZ_AVZ2_ROSTER","PVZ_AVZ2_SELECT_CARDS","TEST_REJECT"):env.pop(key,None)
        if version==9:env.update(PVZ_AVZ2_PLANT_REJECT="1",TEST_REJECT="1")
        p=subprocess.run([str(exe)],input="\n".join(records)+"\n",text=True,capture_output=True,env=env)
        assert p.returncode==expected,(p.returncode,p.stderr,p.stdout)
        if not expected:assert p.stdout==f"READY {version}\nDONE\n",p.stdout
    run(old,1);run(new,9)
    tape=pathlib.Path(tmp)/"reject.jsonl"
    rec=rr.Recorder(tape)
    rec(dict(kind="input-wire",records=new));rec(dict(kind="output-wire",records=["DONE"]))
    rec.close(success=True)
    replay=rr.replay(tape,exe,timeout=10)
    assert replay["ok"] and replay["framesCompared"]==1,replay
    for invalid in (["REJECT 3",*new[-3:]],
                    ["REJECT 2","PR 35 "+"0"*54,new[-2],"END"],
                    ["REJECT 2","PR 0 "+"G"*54,new[-2],"END"],
                    ["REJECT 2",new[-2],new[-2],"END"]):
        malformed=new[:-4]+invalid
        run(malformed,9,2)
        try:rr.Sequence().input(malformed);raise AssertionError("replay accepted invalid")
        except ValueError:pass
print("PASS PlantReject legacy READY1 / negotiated READY9 / actual C++ enum query and strict wire/replay rejection")
