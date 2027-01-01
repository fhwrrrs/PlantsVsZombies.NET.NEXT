
from pathlib import Path
import os,json,subprocess,sys
D=Path(__file__).resolve().parents[3]
build=Path(sys.argv[1]).resolve(strict=True) if len(sys.argv)>1 else D/'build'
def frame(t,*,sun=500,seeds=(),plants=(),acks=(),cost=True):
 # Synthetic protocol fixture exercises actual MSVC native worker; not gameplay.
 rows=[f"FRAME 1 {t} 1 100 -1 {sun} 6 2 0 {len(seeds)} {len(plants)} 0 {len(acks)}"]
 rows += [f"S {i} {typ} {ready} {0 if ready else 100}" for i,typ,ready,c in seeds]
 rows += ["P %d %d %d %d %d %d"%v for v in plants]
 rows += [f"R {i} {result} {when}" for i,result,when in acks]
 types=sorted({typ if typ<48 else typ-48 for _,typ,_,_ in seeds})
 rows += [f"REJECT {len(types)}"]
 rows += [f"PR {typ} "+"0"*54 for typ in types]
 if cost:rows += [f"COST {len(seeds)}"]+[f"CS {i} {v}" for i,typ,ready,v in seeds]
 return "\n".join(rows+["END",""])
I=[(1,14,1,75),(2,62,1,75),(3,35,1,75)]
W=[(1,3,1,50)]
P=[(1,3,1,1,100,0),(2,3,1,2,50,0),(3,3,1,3,150,0)]
def off(seeds):return [(i,t,0,v) for i,t,_,v in seeds]
def case_frames(mode):
 if mode in ("dual","low","no-price"):
  cost=mode!="no-price";sun=100 if mode=="low" else 150
  f0=frame(100,sun=sun,seeds=I,cost=cost)
  if mode=="dual":
   a=[(1,"planted",100),(2,"planted",100)]
   plant=[(11,14,5,1,300,1),(12,48,1,1,300,0)]
   rest=[frame(t,sun=0,seeds=off(I),plants=plant,acks=a if t==101 else (),cost=cost) for t in range(101,106)]
   return f0+"".join(rest),["OP 1 card 14 5 1","OP 2 card 62 1 1"]
  if mode=="low":
   plant=[(11,14,5,1,300,1)]
   rest=[frame(t,sun=25,seeds=off(I),plants=plant,acks=[(1,"planted",100)] if t==101 else (),cost=True) for t in range(101,106)]
   return f0+"".join(rest),["OP 1 card 14 5 1"]
  later=[(1,14,0,75),(2,62,1,75),(3,35,1,75)]
  plant=[(11,14,5,1,300,1)]
  rest=[frame(101,sun=75,seeds=later,plants=plant,acks=[(1,"planted",100)],cost=False),frame(102,sun=75,seeds=later,plants=plant,cost=False)]
  rest += [frame(t,sun=0,seeds=off(I),plants=plant+[(12,48,1,1,300,0)],acks=[(2,"planted",102)] if t==103 else (),cost=False) for t in range(103,106)]
  return f0+"".join(rest),["OP 1 card 14 5 1","OP 2 card 62 1 1"]
 if mode in ("reject","compete"):
  f0=frame(100,seeds=I)
  g=(1,1) if mode=="reject" else (2,1)
  f1=frame(101,seeds=I,acks=[(1,"plant-rejected",100)])
  rest=[frame(t,seeds=off(I),plants=[(11,14,*g,300,1)],acks=[(2,"planted",101)] if t==102 else ()) for t in range(102,106)]
  return f0+f1+"".join(rest),["OP 1 card 14 "+("3 1" if mode=="reject" else "1 1"),f"OP 2 card 14 {g[0]} {g[1]}"]
 if mode in ("missing","lowest","equal"):
  f0=frame(100,seeds=W,plants=P)
  if mode=="equal":return f0+"".join(frame(t,seeds=W,plants=P) for t in range(101,106)),[]
  col=4 if mode=="missing" else 2
  plants=[a for a in P if a[3]!=col]+[(20,3,1,col,4000,0)]
  return f0+"".join(frame(t,seeds=off(W),plants=plants,acks=[(1,"planted",100)] if t==101 else ()) for t in range(101,106)),[f"OP 1 card 3 1 {col}"]
 if mode=="coffee-low":
  S=[(1,13,1,25),(2,35,1,75)]
  return "".join(frame(t,sun=75,seeds=S) for t in range(100,106)),[]
 if mode=="coffee-live":
  S=[(1,8,1,0),(2,35,1,75)]
  f0=frame(100,seeds=S)
  f1=frame(101,seeds=[(1,8,0,0),(2,35,1,75)],plants=[(23,8,1,1,300,1)],acks=[(1,"planted",100)])
  rest=[frame(t,seeds=off(S),plants=[(23,8,1,1,300,1)],acks=[(2,"planted",101)] if t==102 else ()) for t in range(102,106)]
  return f0+f1+"".join(rest),["OP 1 card 8 1 1","OP 2 coffeeid 1 1 8 23"]
 if mode in ("coffee-conflict-accept","coffee-conflict-reject"):
  success=mode.endswith("accept")
  S=[(1,8,1,0),(2,35,1,75)]
  ready=[(1,8,0,0),(2,35,1,75)]
  P0=[(42,14,1,2,300,1)]
  P1=[(23,8,1,1,300,1)]+P0
  f0=frame(100,seeds=S,plants=P0)
  f1=frame(101,seeds=ready,plants=P1,acks=[(1,"planted",100)])
  if success:
   later=[frame(102,seeds=off(S),plants=P1,acks=[(2,"planted",101)]),frame(103,seeds=off(S),plants=P1),frame(104,seeds=ready,plants=P1),frame(105,seeds=off(S),plants=P1,acks=[(3,"planted",104)])]
  else:
   later=[frame(102,seeds=ready,plants=P1,acks=[(2,"plant-rejected",101)]),frame(103,seeds=off(S),plants=P1,acks=[(3,"planted",102)]),frame(104,seeds=off(S),plants=P1),frame(105,seeds=off(S),plants=P1)]
  return f0+f1+"".join(later),["OP 1 card 8 1 1","OP 2 card 35 1 2","OP 3 coffeeid 1 1 8 23"]
 if mode=="coffee-explicit":
  S=[(1,14,0,75),(2,35,1,75)]
  P2=[(41,14,1,1,300,1),(42,14,1,2,300,1)]
  return frame(100,seeds=S,plants=P2)+"".join(frame(t,seeds=off(S),plants=P2,acks=[(1,"planted",100)] if t==101 else ()) for t in range(101,106)),["OP 1 coffeeid 1 2 14 42"]
 if mode=="coffee-after-ack":
  S=[(1,14,1,75),(2,35,1,75)]
  f0=frame(100,seeds=S)
  f1=frame(101,seeds=[(1,14,0,75),(2,35,1,75)],plants=[(41,14,1,1,300,1)],acks=[(1,"planted",100)])
  rest=[frame(t,seeds=off(S),plants=[(41,14,1,1,300,1)],acks=[(2,"planted",101)] if t==102 else ()) for t in range(102,106)]
  return f0+f1+"".join(rest),["OP 1 card 14 1 1","OP 2 coffeeid 1 1 14 41"]
 raise ValueError(mode)
modes=["dual","low","no-price","reject","compete","missing","lowest","equal","coffee-low","coffee-live","coffee-explicit","coffee-after-ack","coffee-conflict-accept","coffee-conflict-reject"]
def groups(stdout):
 result=[];ops=[]
 for line in stdout.splitlines():
  if line.startswith("OP "):ops.append(line)
  elif line in ("END","DONE"):result.append(ops);ops=[]
 return result
# These exact per-frame operation groups matter more than an untimed list:
# no speculative seed consumption, suppressed same-tick competition,
# native rejection releases reservation on the next observation.
expected_frames={
 "dual":[2,0,0,0,0,0],
 "low":[1,0,0,0,0,0],
 "no-price":[1,0,1,0,0,0],
 "reject":[1,1,0,0,0,0],
 "compete":[1,1,0,0,0,0],
 "missing":[1,0,0,0,0,0],
 "lowest":[1,0,0,0,0,0],
 "equal":[0,0,0,0,0,0],
 "coffee-low":[0,0,0,0,0,0],
 "coffee-live":[1,1,0,0,0,0],
 "coffee-explicit":[1,0,0,0,0,0],
 "coffee-conflict-accept":[1,1,0,0,1,0],
 "coffee-conflict-reject":[1,1,1,0,0,0],
 "coffee-after-ack":[1,1,0,0,0,0],
}
result=[]
for m in modes:
 wire,expected=case_frames(m)
 env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
 env.update(PVZ_AVZ2_FIGHT_HOOKS="1",PVZ_AVZ2_PLANT_REJECT="1",R57_CASE=m)
 if m!="no-price":env["PVZ_AVZ2_SEED_COST"]="1"
 out=subprocess.run([str(build/'maintenance57.exe')],input=wire,capture_output=True,text=True,env=env,timeout=10)
 ops=[l for l in out.stdout.splitlines() if l.startswith("OP ")]
 group=groups(out.stdout)
 passed=out.returncode==0 and ops==expected and "DONE" in out.stdout.splitlines() and [len(a) for a in group]==expected_frames[m]
 baseline=subprocess.run([str(build/'maintenance56.exe')],input=wire,capture_output=True,text=True,env=env,timeout=10)
 oldops=[l for l in baseline.stdout.splitlines() if l.startswith("OP ")]
 result.append(dict(mode=m,pass_=passed,expected=expected,ops=ops,code=out.returncode,stderr=out.stderr,stdout=out.stdout,frames=group,baselineFrames=groups(baseline.stdout),baselineOps=oldops,baselineCode=baseline.returncode,baselineStdout=baseline.stdout,baselineStderr=baseline.stderr))
 print(m,"PASS" if passed else "FAIL","old",groups(baseline.stdout),"new",group,"stderr",out.stderr.strip())
((build if len(sys.argv)>1 else D)/'R57-protocol-result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
raise SystemExit(0 if all(t['pass_'] for t in result) else 2)
