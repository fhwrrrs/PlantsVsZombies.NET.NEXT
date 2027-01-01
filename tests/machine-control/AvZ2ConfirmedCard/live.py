"""Actual native-held-tick ACK, ordinary same-tick order and stale observation contract."""
import importlib.util
import os
import pathlib
import subprocess
import sys
import tempfile
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
sys.path.insert(0,str(SDK))
from check import wait
# 'check' can import the old host; resolve the exact v2 file.
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
host=load('confirmed_v2_host',SDK/'host.py')
trace=load('confirmed_cob_trace',ROOT/'tests/machine-control/CobSmoke/check.py')
import source_map
def run(game,driver,dotnet,mode="bool"):
    assert mode in ("bool","plant")
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix='avz38-native-confirm-') as t:
        tmp=pathlib.Path(t);src=tmp/'converted.cpp';exe=tmp/'trusted'
        converted,audit=source_map.convert((HERE/('live_plant.cpp' if mode=='plant' else 'live_input.cpp')).read_text(),True)
        assert len(audit['edits'])==(4 if mode=='plant' else 5) and all(e['rule'].startswith('confirmed-card') for e in audit['edits']),audit
        src.write_text(converted)
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(src),'-o',str(exe)],check=True)
        print('CONFCARDQA authored mapped SHA',audit['input_sha256'],audit['output_sha256'],flush=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            deck=[1,16,3,30,14,62,35,36,0]
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            records=[]
            def record(e):
                records.append(e)
                if e['kind'] in ('queued','confirmed-card','ack'):print('CONFCARDQA',e,flush=True)
            stats=host.run_live(c,exe,timeout=90,poll_interval=.001,trace=record,max_frames=50,exact_sync=True,confirmed_card=True)
            sync=[e for e in records if e['kind']=='confirmed-card']
            prefix=[e for e in records if e['kind']=='queued']
            assert len(prefix)==1 and prefix[0]['op']=='shovel'
            if mode=="plant":
                views=[e for e in records if e['kind']=='confirmed-plant']
                assert len(views)==4 and all(e['tick']==prefix[0]['tick'] for e in views)
                assert [v['plant'] is not None for v in views]==[True,False,False,True]
                assert views[0]['plant'][1:4]==(1,2,3) and views[-1]['plant'][1:4]==(0,1,1)
                assert stats['requests']==stats['receipts']==5
                print("PASS same held tick fresh plant identity, cooldown, blocked water, seed slot, stable sibling address and next-frame stale rejection",views,stats)
                return
            assert len(sync)==5 and [e['rid'] for e in sync]==list(range(2,7))
            assert [e['result'] for e in sync[:3]]==['planted','seed-not-ready','card-not-selected']
            assert sync[3]['result'].startswith('illegal-cell:') and sync[4]['result']=='planted'
            assert all(e['tick']==prefix[0]['tick'] for e in sync)
            assert records.index(prefix[0])<records.index(sync[0])
            frames=[e['frame']['tick'] for e in records if e['kind']=='frame']
            assert frames==[prefix[0]['tick'],prefix[0]['tick']+1],frames
            assert stats['requests']==stats['receipts']==6
            print('PASS actual held tick ordinary shovel before 5 sequential true/rejected card ACKs; next visible state and no fake pointer',stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
