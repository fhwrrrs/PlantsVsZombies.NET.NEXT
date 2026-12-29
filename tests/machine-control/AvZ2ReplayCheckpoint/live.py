"""Investigate genuine native checkpoint restore, real render and random continuation.
Production SDK does not expose rollback; all snapshots in disposable QA storage.
Write only a reduced evidence summary (no private future roster or actual save bytes).
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'));sys.path.insert(0,str(SDK))
from check import wait
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
host=load('checkpoint_v2_host',SDK/'host.py')
trace=load('checkpoint_cob_trace',ROOT/'tests/machine-control/CobSmoke/check.py')
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_REPLAY_CHECKPOINT_QA='1').items():os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix='avz39-native-checkpoint-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted';saves=tmp/'saves'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(saves),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            deck=[1,16,3,30,14,62,35,36,0]
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            acks=[]
            def record(e):
                if e['kind']=='ack':acks.append(e);print('REPLAYQA true ordinary ack',e,flush=True)
            stats=host.run_live(c,exe,timeout=95,poll_interval=.001,max_frames=100,trace=record,exact_sync=True)
            assert stats['frames']==40 and stats['requests']==stats['receipts']==1 and acks[0]['result']=='planted',stats
            (saves/'replay-proof.request').write_text('test-only')
            path=saves/'replay-proof.result.json';deadline=time.monotonic()+60
            while not path.is_file():
                if c.process.poll() is not None:raise RuntimeError('native QA process exited')
                if time.monotonic()>=deadline:raise TimeoutError('native projection or random probe not finished')
                time.sleep(.05)
            proof=json.loads(path.read_text())
            restored=[r for r in proof['records'] if 'name' in r]
            draws=[r for r in proof['records'] if 'draw' in r]
            assert [r['name'] for r in restored]==['A','B','live','sun-before'],restored
            assert [r['draw'] for r in draws]==['A','B','live'] and all(r['uniqueAtLeast']>=100 for r in draws),draws
            a,b,live=(json.loads(r['actual']) for r in restored[:3])
            p=lambda s:[x for x in s['plants'] if x['row']==0 and x['col']==0 and x['type']==1]
            assert not p(a) and len(p(b))==len(p(live))==1
            for r in restored:
                expected=json.loads(r['expected']);actual=json.loads(r['actual'])
                r['differences']=[key for key in expected if expected[key]!=actual[key]]
                r['visibleSunflowerAtR1C1']=bool(p(actual))
                r['sun']=actual['sun'];r['round']=actual['round']
                r.pop('expected');r.pop('actual')
            print('REPLAYQA restored',restored,flush=True)
            print('REPLAYQA native renders',draws,flush=True)
            random=proof['records'][-1];assert 'sameRandomContinuation' in random
            print('REPLAYQA live random continuation',random,flush=True)
            print('PASS native historical load and real rendered snapshots; not full original replay equivalence',flush=True)
            pathlib.Path(output).write_text(json.dumps(proof,indent=2),encoding='utf-8')
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
