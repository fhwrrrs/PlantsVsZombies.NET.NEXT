"""Strict C++ host and replay tests for the opt-in visible entity health extension."""
from pathlib import Path
import sys, tempfile, subprocess, os, copy
HERE=Path(__file__).resolve().parent; SDK=HERE.parents[2]/"tools/avz-next/v2rt";sys.path.insert(0,str(SDK))
import host as h, research_replay as rr
f=dict(ok=True,kind="full",epoch=1,tick=100,wave=1,waveStart=10,confirmedNextWaveIn=None,sun=50,rows=6,scene=2,complete=True,enemiesHidden=False,entityHealth=True,
       seeds=[dict(slot=1,type=0,ready=True,cooldown=0,active=True,initialCd=0,elapsedCd=0)],
       plants=[dict(id=5,type=0,row=1,col=1,hp=200,asleep=False,maxHp=300)],
       zombies=[dict(id=7,type=23,row=5,x=500,hp=250,oneHp=1000,twoHp=200,existTime=17,slowCountdown=0,freezeCountdown=3,fixationCountdown=0,ordinate=420,state=70,stateCountdown=None,circulationRate=.5,geometry=dict(attackAbscissa=-29,attackWidth=70,bulletAbscissa=36,hurtWidth=42,effectiveAttackLeft=471,effectiveAttackWidth=70,effectiveHurtLeft=536,effectiveHurtWidth=42))],
       placeItemsHidden=False,placeItems=[],plantReject=dict(available=True,rows=[dict(type=0,cells='0'+'?'*53)]),gridCooldown=dict(columns='100000000',cells=[dict(row=1,col=1,ice=220,crater=100)]))
old=list(h._encode(f,[]))
wire=list(h._encode(f,[],entity_health=True))
assert wire[:-4]==old[:-1] and wire[-4:]==["ENTITYHP 1 1","PH 5 300","ZH 7 1000 200","END"]
for w in (old,wire):rr.Sequence().input(w)
combined=list(h._encode(f,[],True,True,True,grid_cooldown=True,zombie_state=True,zombie_geometry=True,plant_reject=True,entity_health=True))
assert combined[-4:]==wire[-4:];rr.Sequence().input(combined)
bad=[]
for change in (lambda q:q["plants"][0].update(maxHp=199),lambda q:q["zombies"][0].update(oneHp=-1),lambda q:q.update(entityHealth=False),lambda q:q.update(enemiesHidden=True),lambda q:q.update(scene=3),lambda q:q["plants"][0].pop("maxHp"),lambda q:q["zombies"][0].pop("oneHp")):
    q=copy.deepcopy(f);change(q)
    try:list(h._encode(q,[],entity_health=True));raise AssertionError("bad host field accepted")
    except ValueError:pass
for k,line in ((-4,"ENTITYHP 2 1"),(-3,"PH 6 300"),(-3,"PH 5 100"),(-2,"ZH 8 1000 200"),(-2,"ZH 7 -2 200")):
    w=wire.copy();w[k]=line;bad.append(w)
    try:rr.Sequence().input(w);raise AssertionError("bad replay accepted")
    except ValueError:pass
frames=h.Frames();frames.apply(copy.deepcopy(f))
d=copy.deepcopy(f);d.update(kind="delta",tick=101,baseTick=100,plants=[]);d["zombies"][0]["oneHp"]=800
g=frames.apply(d);assert g["plants"][0]["maxHp"]==300 and g["zombies"][0]["oneHp"]==800
u=copy.deepcopy(f);u.update(scene=3,enemiesHidden=True,zombies=[]);u["plants"][0]["maxHp"]=None
assert list(h._encode(u,[],entity_health=True))[-3:]==["ENTITYHP 1 0","PH 5 -1","END"]
rr.Sequence().input(list(h._encode(u,[],entity_health=True)))
with tempfile.TemporaryDirectory() as t:
    exe=Path(t)/"runner"
    subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"query.cpp"),"-o",str(exe)],check=True)
    for roster,chooser,combo,version in ((False,False,False,16),(False,False,True,17),(True,False,True,18),(True,True,True,19)):
        e={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
        e.update(PVZ_AVZ2_ENTITY_HEALTH="1")
        if combo:e.update(PVZ_AVZ2_ZOMBIE_DETAIL="1",PVZ_AVZ2_ZSTATE="1",PVZ_AVZ2_ZOMBIE_GEOMETRY="1",PVZ_AVZ2_PLANT_REJECT="1",PVZ_AVZ2_GRID_COOLDOWN="1",QA_COMBINED="1")
        else:e.pop("QA_COMBINED",None)
        if roster:e["PVZ_AVZ2_ROSTER"]="1"
        if chooser:e["PVZ_AVZ2_SELECT_CARDS"]="1"
        w=(["ROSTER "+"1"+"0"*32] if roster else [])+(combined if combo else wire)
        p=subprocess.run([str(exe)],input="\n".join(w)+"\n",text=True,capture_output=True,env=e,timeout=8)
        assert p.returncode==0 and p.stdout==f"READY {version}\n"+("DECK 0\n" if chooser else "")+"DONE\n",(p.stdout,p.stderr)
    e={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_") and k!="QA_COMBINED"};e["PVZ_AVZ2_ENTITY_HEALTH"]="1"
    for w in [old,*bad,wire[:-3]+["PH 5 -1",wire[-2],"END"]]:
        r=subprocess.run([str(exe)],input="\n".join(w)+"\n",text=True,capture_output=True,env=e,timeout=8)
        assert r.returncode==2,(r.stdout,r.stderr)
    file=Path(t)/"record.jsonl";rec=rr.Recorder(file);rec(dict(kind="input-wire",records=wire));rec(dict(kind="output-wire",records=["DONE"]));assert rec.close(success=True)
    assert rr.replay(file,exe)["ok"]
print("PASS visible HP host/strict malformed wire/delta/no hidden data, old protocol unavailable, READY16/17/18/19, exact replay")
