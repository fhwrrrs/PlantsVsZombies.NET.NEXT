"""Real runner parser + host encoding regression; fabricated frame is explicitly unit data."""
import os, pathlib, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"tools/avz-next/v2rt"))
import host as h
import research_replay as rr
base={"ok":True,"kind":"full","complete":True,"epoch":1,"tick":10,"wave":1,"waveStart":10,
      "rows":6,"scene":2,"sun":0,"enemiesHidden":False,"plants":[],"zombies":[],"seeds":[
          {"slot":1,"type":0,"ready":False,"cooldown":0,"active":True,"initialCd":750,"elapsedCd":0},
          {"slot":2,"type":62,"ready":False,"cooldown":0,"active":False,"initialCd":5000,"elapsedCd":5000},
          {"slot":3,"type":-1,"ready":False,"cooldown":0,"active":None,"initialCd":None,"elapsedCd":None},
          {"slot":4,"type":1,"ready":True,"cooldown":0,"active":None,"initialCd":None,"elapsedCd":None}],
      "placeItemsHidden":False,"placeItems":[]}
legacy=list(h._encode(base,[])); items=list(h._encode(base,[],True));extended=list(h._encode(base,[],True,True))
assert legacy[1:5]==extended[1:5] and all(x.startswith("S ") for x in legacy[1:5])
assert items[-2:]==["ITEMS 1 0","END"]
assert extended[-7:]==["ITEMS 1 0","SEEDCD 4","CD 1 1 750 0","CD 2 0 5000 5000","CD 3 -1 -1 -1","CD 4 -1 -1 -1","END"]
for changes in ({"active":None},{"elapsedCd":751},{"initialCd":2147483647},{"active":1},{"elapsedCd":-1}):
    f=dict(base);f["seeds"]=[dict(x) for x in base["seeds"]];f["seeds"][0].update(changes)
    try:list(h._encode(f,[],False,True));raise AssertionError("invalid accepted")
    except ValueError:pass
f=dict(base);f["seeds"]=[dict(x) for x in base["seeds"]];del f["seeds"][0]["initialCd"]
try:h.Frames().apply(f);raise AssertionError("partial accepted")
except ValueError:pass
old=dict(base);old["seeds"]=[{k:v for k,v in x.items() if k not in {"active","initialCd","elapsedCd"}} for x in base["seeds"]]
assert all(x.endswith("-1 -1 -1") for x in list(h._encode(old,[],False,True))[-5:-1])
assert rr.Sequence().input(legacy)==(1,10)
assert rr.Sequence().input(extended)==(1,10)
for bad in ("CD 2 0 5000 5001","CD 2 -1 5000 5000","CD 3 1 0 0"):
    malformed=[bad if x.startswith("CD "+bad.split()[1]+" ") else x for x in extended]
    try:rr.Sequence().input(malformed);raise AssertionError("replay accepted invalid CD")
    except ValueError:pass
with tempfile.TemporaryDirectory(prefix="seedcd-check-") as tmp:
    exe=pathlib.Path(tmp)/"runner";rt=ROOT/"tools/avz-next/v2rt"
    subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(rt/"include"),str(rt/"entry.cpp"),str(pathlib.Path(__file__).with_name("runner.cpp")),"-o",str(exe)],check=True)
    def run(records,ver,expect=0):
        env=dict(os.environ)
        for key in ("PVZ_AVZ2_PLACE_ITEMS","PVZ_AVZ2_SEED_CD","TEST_SEEDCD"):env.pop(key,None)
        if ver>=2:env["PVZ_AVZ2_PLACE_ITEMS"]="1"
        if ver==3:env.update(PVZ_AVZ2_SEED_CD="1",TEST_SEEDCD="1")
        p=subprocess.run([str(exe)],input="\n".join(records)+"\n",text=True,capture_output=True,env=env)
        assert p.returncode==expect,(p.returncode,p.stderr,p.stdout)
        if expect==0:assert p.stdout==f"READY {ver}\nDONE\n",p.stdout
    run(legacy,1);run(items,2);run(extended,3)
    for original,replacement in [("SEEDCD 4","SEEDCD 3"),("CD 1 1 750 0","CD 9 1 750 0"),("CD 1 1 750 0","CD 2 1 750 0"),("CD 2 0 5000 5000","CD 2 0 5000 5001"),("CD 3 -1 -1 -1","CD 3 1 0 0"),("CD 4 -1 -1 -1","CD 4 -1 0 -1")]:
        run([replacement if x==original else x for x in extended],3,2)
print("PASS seed cooldown legacy READY1/2, negotiated READY3, true active/elapsed semantics, invalid fields and parser rejection")
