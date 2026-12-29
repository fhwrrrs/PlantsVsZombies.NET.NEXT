from pathlib import Path
import subprocess,tempfile,json,os
D=Path(__file__).resolve().parent
SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk58/tools/avz-next/v2rt')))
env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')}
env.update(PVZ_AVZ2_FIGHT_HOOKS='1',PVZ_AVZ2_SEED_CD='1',PVZ_AVZ2_PRIVATE_COMPAT='1',
           PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_COBS='1',PVZ_AVZ2_COB_STATE='1')
def frame(t,w,a,l,acks=(),armor=300,old=False):
    lines=[f"FRAME 9 {t} {w} {a} {l} 500 6 2 0 2 2 0 {len(acks)}",
           "S 1 1 1 0","S 2 17 1 0","P 101 47 3 1 300 0","P 202 0 6 6 100 0"]
    lines += [f"R {i} {status} {when}" for i,status,when in acks]
    lines += ["SEEDCD 2",f"CD 1 1 750 {t}",f"CD 2 1 3000 {t}",
              "COBS 1","CB 101 1","COBSTATE 1","CSTATE 101 37",
              "PRIVATEWAVE 1 500","PW 0 0"+" -1"*49,
              "PRIVATEENTITY 2 2","PE 101 47 2 0 300 0","PE 202 0 5 5 100 0"]
    lines += ["PZ 301 7 5 600 400 400 100 .2 1","PZ 302 32 0 1100 4000 4000 50 .2 1"] if old else [f"PZH 301 7 5 600 400 400 100 .2 1 {armor} 0","PZH 302 32 0 1100 4000 4000 50 .2 1 0 0"]
    return "\n".join([*lines,"END",""])
first=frame(99,0,-1,1)
second=frame(100,1,100,-1,[(1,'planted',100)])
third=frame(101,1,100,-1)
fourth=frame(102,1,100,-1,[(2,'shoveled',102),(3,'planted',102)],armor=50)
fifth=frame(103,1,100,-1,[(4,'planted',103)],armor=50)
valid=first+second+third+fourth+fifth
miss=first+second+frame(103,1,100,-1,armor=50)+frame(104,1,100,-1,armor=50)
old=first+frame(100,1,100,-1,[(1,'planted',100)],old=True)
rows={}
for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(dir=D,prefix='self-dynamic-') as tmp:
        exe=Path(tmp)/'fixture'
        subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(D),'-I'+str(SDK/'include'),
                        str(SDK/'entry.cpp'),str(D/'dynamic_fixture.cpp'),'-o',str(exe)],check=True)
        def run(wire):return subprocess.run([str(exe)],env=env,input=wire,text=True,capture_output=True,timeout=10)
        good=run(valid)
        assert good.returncode==0,(good.stdout,good.stderr)
        assert 'OP 1 card 1 3 2\nEND\nEND\nOP 2 shovel 6 6\nOP 3 card 17 6 6\nEND\nOP 4 card 1 4 1\nEND\nDONE\n' in good.stdout,good.stdout
        lost=run(miss)
        assert lost.returncode!=0 and 'exact time was missed' in lost.stderr and 'DONE' not in lost.stdout,(lost.stdout,lost.stderr)
        omitted=run(old)
        assert omitted.returncode!=0 and 'helmet health unavailable' in omitted.stderr and 'DONE' not in omitted.stdout,(omitted.stdout,omitted.stderr)
        unack=run(first+second+third+fourth)
        assert unack.returncode!=0 and 'before real operation acknowledgements' in unack.stderr and 'DONE' not in unack.stdout,(unack.stdout,unack.stderr)
        rows[std]={name:{'return':p.returncode,'stdout':p.stdout,'stderr':p.stderr} for name,p in [('valid',good),('missed_exact',lost),('missing_armour',omitted),('missing_ack',unack)]}
        print(std,'dynamic held waits + private armour selection + same-tick shovel/card + 4 stale views rejected; missing window/armour/ACK reject',flush=True)
(D/'dynamic-fixture-evidence.json').write_text(json.dumps({'sdk_commit':'a02205b9c4780ecff72a25431b1fe517cceb718c','synthetic_wire_only':True,'runs':rows},indent=2))
