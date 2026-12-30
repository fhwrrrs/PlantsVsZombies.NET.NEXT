"""Real local private native history; verifies native bytes, held ACK and ordinary continuation."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time,threading
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_history_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
from private_history import PrivateHistory
def run(game,driver,dotnet,output,mode="normal",viewer_game=None,viewer_driver=None):
    assert mode in ("normal","long","fail-budget","freeze-preview","freeze-expiry","freeze-hard-expiry")
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1').items():os.environ[k]=v
    if mode.startswith('freeze-'):
        os.environ['PVZ_REPLAY_CHECKPOINT_QA']='1';os.environ.pop('PVZ_REPLAY_SPLIT_PARTICLE_RNG',None)
    else:os.environ.pop('PVZ_REPLAY_CHECKPOINT_QA',None)
    with tempfile.TemporaryDirectory(prefix='avz43-history-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/('long.cpp' if mode=='long' else 'native.cpp')),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            events=[]
            def record(e):
                if e['kind'] in ('private-history','ack'):
                    events.append(e);print(e,flush=True)
            begin=time.monotonic()
            view=None;freeze=None
            with PrivateHistory(byte_limit=128*1024 if mode=='long' else 16 if mode=='fail-budget' else PrivateHistory.MAX_BYTES) as hist:
                root=hist.root
                if mode=='fail-budget':
                    try:host.run_live(c,exe,timeout=95,poll_interval=.001,max_frames=120,exact_sync=True,private_avz=True,private_history=hist,trace=record)
                    except ValueError as e:
                        assert 'checksum/length' in str(e),str(e)
                    else:raise AssertionError("small budget accepted a native snapshot")
                    ev=hist.evidence();assert not ev['active'] and not ev['rows'] and not list(root.iterdir())
                    stats=dict(refused=True)
                else:
                    stats=host.run_live(c,exe,timeout=180,poll_interval=.001,max_frames=650 if mode=='long' else 120,exact_sync=True,private_avz=True,private_history=hist,trace=record)
                    ev=hist.evidence()
                if mode=='long':
                    assert stats['frames']==620 and stats['requests']==stats['receipts']==1
                    assert [x['op'] for x in events if x['kind']=='private-history']==['start']+['capture']*61+['stop']
                    assert [x['tick'] for x in events if x.get('op')=='capture']==list(range(1,602,10))
                    assert ev['end']==61 and 56<=ev['start']<61 and ev['used']<=128*1024 and not ev['active']
                    assert len(ev['rows'])==ev['end']-ev['start'] and all(r['sunflower'] for r in ev['rows'])
                    assert sorted(p.name for p in root.iterdir())==[f'{i}.dat' for i in range(ev['start'],61)]
                    assert ev['used']==sum(p.stat().st_size for p in root.iterdir())
                if mode in ("normal","freeze-preview","freeze-expiry","freeze-hard-expiry"):
                    assert stats['frames']==90 and stats['requests']==stats['receipts']==1,stats
                    assert [x['op'] for x in events if x['kind']=='private-history']==['start']+['capture']*16+['stop']
                    assert [x['tick'] for x in events if x.get('op')=='capture']==list(range(1,77,5))
                    assert ev['start']==20 and ev['end']==24 and not ev['active'] and len(ev['rows'])==4
                    assert all(r['sunflower'] for r in ev['rows'])
                    assert sorted(p.name for p in root.iterdir())==[f'{i}.dat' for i in range(20,24)]
                    assert ev['used']==sum(p.stat().st_size for p in root.iterdir())
                    assert any(e.get('result')=='planted' for e in events)
                    if mode.startswith('freeze-'):
                        arm=c.ask('sync','arm');assert arm['ok'],arm
                        held=c.ask('sync','status');assert held['held'],held
                        e,tick=held['epoch'],held['tick']
                        freeze=c.ask('avz-debug-freeze',e,tick);assert freeze['ok'] and freeze['frozen'],freeze
                        bad=c.ask('sync','nowop',e,tick,'card',1,1,2);assert bad=={'ok':False,'error':'private-freeze-input-blocked'},bad
                        bad=c.ask('avz-debug-heartbeat',e,tick+1);assert bad=={'ok':False,'error':'private-freeze-stale'},bad
                        if mode=='freeze-expiry':
                            time.sleep(5.4)
                            expired=c.ask('sync','status')
                            assert not expired['held'] and expired['tick']>tick,expired
                            freeze=dict(before=freeze,expired=expired)
                        elif mode=='freeze-hard-expiry':
                            began=time.monotonic();beats=0
                            while True:
                                time.sleep(1)
                                r=c.ask('avz-debug-heartbeat',e,tick)
                                if not r.get('ok'):break
                                beats+=1
                            elapsed=time.monotonic()-began
                            expired=c.ask('sync','status')
                            assert 43<=elapsed<=49 and beats>=40 and not expired['held'] and expired['tick']>=tick, (elapsed,beats,expired)
                            freeze=dict(before=freeze,expired=expired,beats=beats,hardExpiredSeconds=elapsed)
                        else:
                            alive=threading.Event();alive.set();beats=[];errors=[]
                            def heartbeat():
                                while alive.is_set():
                                    time.sleep(.65)
                                    if not alive.is_set():break
                                    try:
                                        x=c.ask('avz-debug-heartbeat',e,tick,timeout=3)
                                        if not x.get('ok') or not x.get('frozen') or x.get('tick')!=tick:raise RuntimeError(str(x))
                                        beats.append(x)
                                    except Exception as ex:errors.append(str(ex));return
                            thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
                    if viewer_game and viewer_driver:
                        vg=pathlib.Path(viewer_game).resolve();vd=pathlib.Path(viewer_driver).resolve()
                        vroot=tmp/'viewer-session';vroot.mkdir(mode=0o700);(vroot/'isolated-qa-token').write_text('test')
                        for name,row in zip(('A','B'),(ev['rows'][0],ev['rows'][-1])):
                            (vroot/(name+'.dat')).write_bytes((root/f"{row['index']}.dat").read_bytes())
                            (vroot/(name+'.json')).write_text(json.dumps(dict(row,sha=row['sha256'])))
                        (vroot/'history.ready.json').write_text('{}')
                        previous=dict(os.environ)
                        os.environ.pop('PVZ_AVZ_PRIVATE_FIXTURE',None)
                        os.environ.update(PVZ_REPLAY_CHECKPOINT_QA='1',PVZ_REPLAY_VIEWER_ROLE='viewer',PVZ_REPLAY_VIEWER_DIR=str(vroot))
                        os.environ.pop('PVZ_REPLAY_SPLIT_PARTICLE_RNG',None)
                        viewer=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(vg/'Lawn.runtimeconfig.json'),'--depsfile',
                                     str(vg/'Lawn.deps.json'),str(vd),str(tmp/'viewer-saves'),'--isolated-maintenance-fixture'],cwd=vg,version=2)
                        os.environ.clear();os.environ.update(previous)
                        try:
                            vr=lambda:wait(lambda:viewer.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
                            for i,s in enumerate(deck,1):
                                vr();r=viewer.ask('deckpick',s)
                                if r.get('error')=='deck-modal':vr();r=viewer.ask('deckpick',s)
                                assert r.get('result')=='card-picked' and r.get('slot')==i,r
                            vr();assert viewer.ask('deckstart').get('result')=='deck-started'
                            until=time.monotonic()+60
                            while not (vroot/'viewer.done.json').exists():
                                if viewer.process.poll() is not None or time.monotonic()>until:raise RuntimeError(f"history viewer failed: {list(viewer.recent_output)}")
                                time.sleep(.05)
                            view=json.loads((vroot/'viewer.done.json').read_text())
                            assert view['pid']!=c.process.pid and len(view['records'])==4
                            assert [view['records'][i]['tick'] for i in (0,2)]==[ev['rows'][0]['tick'],ev['rows'][-1]['tick']]
                            assert all(view['records'][i]['sameSemantic'] and not view['records'][i]['fullProjection'] for i in (0,2))
                            assert view['records'][1]['pixelSha256']!=view['records'][3]['pixelSha256']
                        finally:viewer.close();viewer.process.terminate();viewer.process.wait(15)
                    if mode=='freeze-preview':
                        alive.clear();thread.join(4);assert not errors and len(beats)>=3,(errors,beats)
                        resume=c.ask('avz-debug-resume',e,tick);assert resume['ok'] and not resume['frozen'],resume
                        assert all(resume[key] for key in ('sameBoard','sameEffect','sameBytes','sameRng')) and resume['sha256']==freeze['sha256']
                        assert c.ask('sync','advance',e,tick,1000).get('ok')
                        c.ask('sync','end')
                        freeze=dict(before=freeze,beats=len(beats),resume=resume,blockedInput=True)
            assert not root.exists()
            proof=dict(mode=mode,history=ev,events=events,stats=stats,viewer=view,freeze=freeze,wallSeconds=time.monotonic()-begin,cleaned=True)
            after=c.ask('snapshot')['tick'];time.sleep(.3);resumed=c.ask('snapshot')['tick'];assert resumed>after
            proof.update(after=after,resumedTick=resumed)
            print(json.dumps(proof,indent=2));pathlib.Path(output).write_text(json.dumps(proof,indent=2))
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
