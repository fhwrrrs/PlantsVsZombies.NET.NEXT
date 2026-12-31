"""Executable worker + deterministic protocol peer, not a run of the game."""
import os
from pathlib import Path
import subprocess, tempfile
D=Path(__file__).resolve().parent;SDK=D.parent/'v2rt'
def frame(t,acks,changes,hidden=False):
    seeds=[1,14,62,3]  # ordinary sunflower, ice, imitator ice (wire 48+14), wall nut
    plants=[(11,47,1,1),(12,47,2,1),(13,47,3,1),(14,16,3,4),(15,35,3,4),(16,47,6,3)]+changes
    zombies=[] if hidden else [(17,1,4,800,180)]
    h=[f'FRAME 9 {t} 1 100 -1 2000 6 2 {int(hidden)} {len(seeds)} {len(plants)} {len(zombies)} {len(acks)}']
    return '\n'.join(h+[f'S {i} {v} 1 0' for i,v in enumerate(seeds,1)]+[f'P {i} {v} {r} {c} 300 0' for i,v,r,c in plants]
        +['Z '+' '.join(map(str,z)) for z in zombies]+[f'R {i} {result} {t}' for i,result in acks]+['REJECT 2','PR 14 '+'0'*54,'PR 3 '+'0'*54,
        'COBS 4','CB 11 1','CB 12 1','CB 13 0','CB 16 1','END'])+'\n'
def exercise(exe,missing=False,refuse=False,hidden=False):
    proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert proc.stdout.readline().strip()=='READY 1'
        acks=[]; ops=[]; changes=[];done=False
        for t in range(100,108):
            proc.stdin.write(frame(t,acks,changes,hidden));proc.stdin.flush();acks=[]
            while True:
                ln=proc.stdout.readline().strip()
                if not ln or ln=='DONE':done=ln=='DONE';break
                if ln=='END':break
                parts=ln.split();assert parts[0]=='OP',ln
                i=int(parts[1]); op=' '.join(parts[2:]);ops.append(op)
                result={'rawcob':'fired','card':'planted','shovel':'shoveled','shoveltype':'shoveled','collectcfg':'configured'}.get(parts[2],'other')
                if refuse and i==1:result='rejected-by-game'
                if i!=1 or not missing:acks.append((i,result))
                if parts[2]=='card' and parts[-2:]==['2','5']:changes.append((21,14,2,5))
                if parts[2]=='card' and parts[-2:]==['3','7']:changes.append((22,3,3,7))
            if not ln or done:break
        proc.stdin.close();rc=proc.wait(timeout=5);stderr=proc.stderr.read()
        if hidden:
            assert rc!=0 and not ops and 'incomplete plant observation' in stderr,(rc,ops,stderr);return
        if missing:
            assert rc!=0 and not done and 'before real operation acknowledgements' in stderr,(rc,ops,stderr);return
        assert rc==0 and done,(rc,ops,stderr)
        assert ops[:3]==['rawcob 2 1 4 886','rawcob 1 1 6 900','rawcob 6 3 6 800'],ops
        assert sum(p.startswith('rawcob ') for p in ops)==3 and stderr.count('rawPao refused')==3,(ops,stderr)
        assert all(p in ops for p in ['card 101 2 2','shovel 5 3','collectcfg 0 17 63','collectcfg 1 17 63','card 62 2 5','card 3 3 7']),ops
        assert 'shovel 6 3 30' in ops,ops
        assert ('ACK1:rejected-by-game' if refuse else 'ACK1:fired') in stderr,stderr
        print('actual worker OPs:',ops)
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions disabled')
    with tempfile.TemporaryDirectory() as t:
        exe=Path(t)/'ordinary'
        subprocess.run([os.environ.get('CXX','g++'),'-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(D),'-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'ordinary220630_fixture.cpp'),'-o',str(exe)],check=True)
        exercise(exe);exercise(exe,refuse=True);exercise(exe,missing=True);exercise(exe,hidden=True)
        print('ordinary220630 worker positive, missing ACK and incomplete view PASS')
