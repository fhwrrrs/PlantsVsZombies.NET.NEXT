"""Actual separate native render process, history seek, playback controls and unchanged Live."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('history_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
from private_history import PrivateHistory

def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_REPLAY_CHECKPOINT_QA='1').items():os.environ[k]=v
    os.environ.pop('PVZ_REPLAY_SPLIT_PARTICLE_RNG',None)
    with tempfile.TemporaryDirectory(prefix='avz57-interactive-history-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted';vroot=tmp/'viewer-private';vroot.mkdir(mode=0o700);(vroot/'isolated-qa-token').write_text('test-only')
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        clients=[]
        def launch(role):
            if role=='viewer':
                os.environ.update(PVZ_REPLAY_VIEWER_ROLE='interactive',PVZ_REPLAY_VIEWER_DIR=str(vroot));os.environ.pop('PVZ_AVZ_PRIVATE_FIXTURE',None)
            else:
                os.environ.pop('PVZ_REPLAY_VIEWER_ROLE',None);os.environ.pop('PVZ_REPLAY_VIEWER_DIR',None);os.environ['PVZ_AVZ_PRIVATE_FIXTURE']='1'
            c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/role),'--isolated-maintenance-fixture'],cwd=game,version=2);clients.append(c)
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            return c
        def atomic(path,data):
            temp=path.with_suffix(path.suffix+'.tmp');temp.write_bytes(data);temp.chmod(0o600);temp.replace(path)
        def read(path,condition,seconds=3):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                if viewer.process.poll() is not None:raise RuntimeError(f'independent viewer exited: {list(viewer.recent_output)}')
                if path.is_file():
                    v=json.loads(path.read_text())
                    if condition(v):return v
                time.sleep(.01)
            raise TimeoutError(f'no native history viewer response: {list(viewer.recent_output)}')
        try:
            viewer=launch('viewer');ready=read(vroot/'viewer.waiting.json',lambda r:r.get('pid')==viewer.process.pid,30)
            live=launch('live');seq=0
            def view(index,data,meta):
                nonlocal seq
                seq+=1;atomic(vroot/'frame.dat',data)
                atomic(vroot/'frame.json',json.dumps(dict(tick=meta['tick'],sha=meta['sha256'],sun=meta['sun'],wave=meta['wave'],sunflower=meta['sunflower'])).encode())
                atomic(vroot/'view.request.json',json.dumps(dict(id=seq,index=index)).encode())
                result=read(vroot/'view.result.json',lambda r:r.get('id')==seq)
                assert result['pid']==viewer.process.pid!=live.process.pid and result['sunflower']==meta['sunflower'],result
                return result
            events=[]
            def record(e):
                if e['kind'] in ('private-history','ack'):events.append(e);print(e,flush=True)
            with PrivateHistory(viewer=view) as hist:
                root=hist.root;stats=host.run_live(live,exe,timeout=100,poll_interval=.001,max_frames=100,exact_sync=True,private_avz=True,private_history=hist,trace=record)
                ev=hist.evidence()
                assert stats['frames']==41 and stats['requests']==stats['receipts']==1,stats
                assert [x['index'] for x in ev['views']]==[6,7,8,11,6],ev
                assert [x['viewer']['sunflower'] for x in ev['views']]==[False,False,True,True,False],ev
                assert all(x['live']['sameRng'] is True and x['live']['sameBytes'] for x in ev['views']),ev
                assert {x['live']['tick'] for x in ev['views']}=={36},ev
                assert len({x['live']['sha256'] for x in ev['views']})==1
                assert ev['views'][0]['viewer']['pixelSha256']!=ev['views'][3]['viewer']['pixelSha256']
                assert len([e for e in events if e.get('op') in ('show','step') and not e.get('ok')])==2
                assert not ev['playing'] and not ev['active']
            assert not root.exists()
            after=live.ask('snapshot')['tick'];time.sleep(.4);continued=live.ask('snapshot')['tick'];assert continued>after
            proof=dict(stats=stats,history=ev,events=events,viewerReady=ready,liveAfter=after,liveContinued=continued,originalRollbackEquivalent=False);pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('INTERACTIVE HISTORY PASS',proof,flush=True)
        finally:
            for c in clients:
                try:c.close()
                finally:c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
