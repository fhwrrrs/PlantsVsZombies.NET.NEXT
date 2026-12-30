"""First-party synthetic wire replay of the witnessed overlapping IDs and ticks.
No real author strategy, game executable or copied game resources.
"""
from pathlib import Path
import subprocess,os,json,tempfile,sys
D=Path(__file__).resolve().parent;SDK=D.parents[2]/'tools/avz-next/v2rt'
S=(2164,17,300,0);I=(2258,14,300,0);Doom=(2258,15,300,0)
def frame(t,plants,acks=(),effects=(),ty=14):
    lines=[f'FRAME 9 {t} 1 100 -1 500 6 3 1 1 {len(plants)} 0 {len(acks)}',f'S 1 {ty} 1 0']
    lines += [f'P {i} {typ} 1 9 {hp} {sleep}' for i,typ,hp,sleep in plants]
    lines += [f'R {i} {res} {when}' for i,res,when in acks]
    lines += ['GCENTERS 54']+[f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
    lines += [f'EFFECTS {len(effects)}']+[f'EF {n} {i} {typ} 1 9 {when}' for n,i,typ,when in effects]
    lines += ['PRIVATEWAVE 1 500','PW 0 0'+' -1'*49]
    lines += [f'PRIVATEENTITY {len(plants)} 0']+[f'PE {i} {typ} 0 8 {hp} 0' for i,typ,hp,sleep in plants]
    lines += [f'PRIVATEPLANTS 9 {t} {len(plants)}']+[f'PPD {i} {sleep} 1 300 1 820 120 1 830 120 60 80 -1 -1' for i,typ,hp,sleep in plants]
    return '\n'.join(lines+['END',''])
def main(out):
    base={k:v for k,v in os.environ.items() if not k.startswith(('PVZ_AVZ2_','QA_'))}
    base.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1',PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP='1',PVZ_AVZ2_ORIGINAL_FULL_PLANTS='1',PVZ_AVZ2_PLANT_EFFECTS='1',PVZ_AVZ2_ORIGINAL_ASH_TIMING='1')
    results={}
    for std in ('c++20','c++23'):
      with tempfile.TemporaryDirectory(prefix='avz-ash-overlap-') as tmp:
       exe=Path(tmp)/'fixture'
       subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
       def test(mode,data,expected,flag=True):
        env=dict(base,QA_ASH_OVERLAP=mode)
        if not flag:env.pop('PVZ_AVZ2_ORIGINAL_ASH_TIMING')
        q=subprocess.run([str(exe)],input=data,text=True,capture_output=True,env=env,timeout=10)
        assert (q.returncode==0)==(expected not in ('legacy','missing')),(mode,q.stdout,q.stderr,q.returncode)
        if expected=='legacy':
         assert 'one recent unambiguous ordinary placement' in q.stderr and 'ASH_TIMING_REGISTER ' not in q.stdout and 'DONE' not in q.stdout,(q.stdout,q.stderr)
        elif expected=='missing':
         assert 'OVERLAP_NEGATIVE_OK' in q.stderr and 'real operation acknowledgements' in q.stderr and 'ASH_TIMING_REGISTER ' not in q.stdout,(q.stdout,q.stderr)
        elif expected=='correct':
         assert 'OVERLAP_CORRECT_OK' in q.stderr and 'DONE' in q.stdout and q.stdout.count('ASH_TIMING_REGISTER ')==1 and q.stdout.count('ASH_TIMING_APPLY ')==1,(q.stdout,q.stderr)
        else:assert 'OVERLAP_NEGATIVE_OK' in q.stderr and 'ASH_TIMING_REGISTER ' not in q.stdout and 'ASH_TIMING_APPLY ' not in q.stdout,(q.stdout,q.stderr)
        return dict(exit=q.returncode,registers=q.stdout.count('ASH_TIMING_REGISTER '),applies=q.stdout.count('ASH_TIMING_APPLY '),stderr=q.stderr)
       r={};results[std]=r;ack=(1,'planted',16225)
       for mode,plant,prior in [('good',I,[S]),('doom',Doom,[S]),('ordinary',I,[])]:
        ty=plant[1];s=frame(16225,prior,ty=ty)+frame(16226,prior+[plant],[ack],ty=ty)+'ASH_TIMING_RESULT 16226 1 registered 99 99\n'
        s+=frame(16316,[plant],ty=ty)+'ASH_TIMING_RESULT 16316 1 corrected 9 10\n'+frame(16326,[],effects=[(1,2258,ty,16325)],ty=ty)+frame(16327,[],ty=ty)
        r[mode]=test(mode,s,'correct')
       # A second click that was explicitly refused at the exact dispatch
       # tick cannot be mistaken for a second placed object. Keep all other
       # ambiguities, missing ACKs and cross-tick retries fail closed.
       for mode,prior,success in [('retry',[S],1),('ordinary-retry',[],1),('retry-reverse',[S],2)]:
        receipts=[(rid,'planted' if rid==success else 'seed-not-ready',16225) for rid in (1,2)]
        data=frame(16225,prior)+frame(16226,prior+[I],receipts)+f'ASH_TIMING_RESULT 16226 {success} registered 99 99\n'
        data+=frame(16316,[I])+f'ASH_TIMING_RESULT 16316 {success} corrected 9 10\n'+frame(16326,[],effects=[(1,2258,14,16325)])+frame(16327,[])
        r[mode]=test(mode,data,'correct')
       for mode,receipts,plants,expected in [
        ('retry-wrong-tick',[ack,(2,'seed-not-ready',16226)],[S,I],'negative'),
        ('retry-unknown',[ack,(2,'unknown-refusal',16225)],[S,I],'negative'),
        ('retry-missing',[ack],[S,I],'missing'),
        ('retry-both-refused',[(1,'seed-not-ready',16225),(2,'seed-not-ready',16225)],[S,I],'negative')]:
        r[mode]=test(mode,frame(16225,[S])+frame(16226,plants,receipts),expected)
       data=frame(16224,[S])+frame(16225,[S],[(1,'seed-not-ready',16224)])+frame(16226,[S,I],[(2,'planted',16225)])
       r['cross-tick']=test('cross-tick',data,'negative')
       # Reproduce unmodified old wait: ordinary index remains -2 until
       # attacking Squash disappears after the strict three-tick window.
       legacy=frame(16225,[S])+frame(16226,[S,I],[ack])+frame(16307,[S,I])+frame(16308,[I])
       r['legacy']=test('legacy',legacy,'legacy')
       cases={'missing-ack':([S,I],[]),'rejected-ack':([S,I],[(1,'seed-not-ready',16225)]),'wrong-ack-tick':([S,I],[(1,'planted',16226)]),
            'ambiguous-request':([S,I],[ack,(2,'planted',16225)]),'ambiguous-plant':([S,I,(2259,14,300,0)],[ack]),'sleeping':([S,(2258,14,300,1)],[ack]),'no-plant':([S],[ack]),'non-squash':([(2164,0,300,0),I],[ack])}
       for mode,(plant,acks) in cases.items():r[mode]=test(mode,frame(16225,[S])+frame(16226,plant,acks),'missing' if mode=='missing-ack' else 'negative')
       r['profile-off']=test('profile-off',frame(16225,[S])+frame(16226,[S,I],[ack]),'negative',flag=False)
       r['prior']=test('prior',frame(16225,[S,I])+frame(16226,[S,I],[ack]),'negative')
       r['stale']=test('stale',frame(16225,[S])+frame(16226,[S,I],[ack])+frame(16229,[S,I]),'negative')
       print(std,len(r),'overlap scenarios PASS',flush=True)
    Path(out).write_text(json.dumps(results,indent=2))
if __name__=='__main__':main(sys.argv[1])
