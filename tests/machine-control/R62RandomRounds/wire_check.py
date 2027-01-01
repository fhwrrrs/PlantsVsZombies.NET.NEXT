"""Actual compiled worker; deliberate invalid continuation never registers second round."""
import os,subprocess,pathlib,json,sys
exe=pathlib.Path(sys.argv[1]).resolve(strict=True)
env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
env.update(PVZ_AVZ2_ROSTER="1",PVZ_AVZ2_SELECT_CARDS="1",PVZ_AVZ2_LEGACY_EXACT_ROSTER="1",PVZ_AVZ2_RANDOM_LIST="1",PVZ_AVZ2_RANDOM_FIELD_V2="1",PVZ_AVZ2_FIGHT_HOOKS="1",PVZ_AVZ2_RELOAD_METADATA="1",PVZ_AVZ2_PERSIST_ROUNDS="1")
first="BEGIN 1\nROSTER "+"1"+"0"*32+"\nSTARTFIELD2 2 17 0 2 1\nFRAME 2 100 1 100 -1 50 6 2 0 0 0 0 0\nEND\nEXIT survival-transition 1\nR 1 shoveled 100\nEND\n"
proof=[]
for desc,fields in [("valid","2 17 1 7 4"),("same-ticket","2 17 1 7 1"),("same-epoch","2 17 1 2 4"),("swapped-board","2 18 1 7 4"),("changed-field","3 17 1 7 4"),("skipped-round","2 17 2 7 4"),("invalid-field","1 17 1 7 4")]:
    wire=first+"BEGIN 2\nROSTER "+"1"+"0"*32+"\nSTARTFIELD2 "+fields+"\n"
    if desc=="valid":wire+="FRAME 7 200 1 200 -1 50 6 2 0 0 0 0 0\nEND\nEXIT survival-transition 1\nR 2 shoveled 200\nEND\nCLOSE\n"
    p=subprocess.run([str(exe)],env=env,input=wire,text=True,capture_output=True,timeout=10)
    assert (p.returncode==0)==(desc=="valid"),(desc,p.stdout,p.stderr)
    assert "OP 1 shovel 1 1" in p.stdout
    if desc!="valid":assert "OP 2" not in p.stdout and p.stdout.count("V2EXACT")==1,(desc,p.stdout)
    if desc=="valid":assert "OP 2 shovel 2 2" in p.stdout and "CLOSED" in p.stdout
    proof.append(dict(case=desc,exit=p.returncode,stdout=p.stdout,stderr=p.stderr))
print(json.dumps(proof,indent=2))
