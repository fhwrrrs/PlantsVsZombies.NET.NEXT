"""Real isolated two-process native viewer. Raw snapshots remain in a private temporary directory."""
import json,os,pathlib,subprocess,sys,tempfile,time
from live import ROOT,SDK,HERE,host,trace,wait
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve(); driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',
                    DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_REPLAY_CHECKPOINT_QA='1').items():os.environ[k]=v
    os.environ.pop('PVZ_REPLAY_SPLIT_PARTICLE_RNG',None)
    with tempfile.TemporaryDirectory(prefix='avz41-independent-') as t:
        tmp=pathlib.Path(t);shared=tmp/'private';shared.mkdir(mode=0o700);(shared/'isolated-qa-token').write_text('test')
        os.environ['PVZ_REPLAY_VIEWER_DIR']=str(shared)
        exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        clients=[]
        def launch(role):
            os.environ['PVZ_REPLAY_VIEWER_ROLE']=role
            c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',
                                str(game/'Lawn.deps.json'),str(driver),str(tmp/role),'--isolated-maintenance-fixture'],cwd=game,version=2)
            clients.append(c)
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            return c
        def read(name,limit=120):
            p=shared/name;end=time.monotonic()+limit
            while not p.is_file():
                for c in clients:
                    if c.process.poll() is not None:raise RuntimeError(f'process exited {c.process.poll()}: {list(c.recent_output)}')
                if time.monotonic()>end:raise TimeoutError(f'{name}: {[list(c.recent_output) for c in clients]}')
                time.sleep(.05)
            return json.loads(p.read_text())
        try:
            viewer=launch('viewer')
            vready=read('viewer.waiting.json')
            live=launch('live')
            acks=[]
            def record(e):
                if e['kind']=='ack':acks.append(e);print('TRUE ACK',e,flush=True)
            stats=host.run_live(live,exe,timeout=95,poll_interval=.001,max_frames=100,trace=record,exact_sync=True)
            assert stats['frames']==40 and stats['requests']==stats['receipts']==1 and acks[0]['result']=='planted',stats
            (shared/'live.request').write_text('test-only')
            ready=read('history.ready.json');view=read('viewer.done.json')
            time.sleep(1.05)
            assert not (shared/'live.resume.json').exists()
            (shared/'live.resume.request').write_text('test-only')
            resume=read('live.resume.json');done=read('live.done.json')
            assert view['pid']==vready['pid']==viewer.process.pid and done['pid']==ready['pid']==resume['pid']==live.process.pid
            assert viewer.process.pid!=live.process.pid
            assert all(resume[key] for key in ['sameBoard','sameEffect','sameRng','sameBytes','sameSemantic'])
            assert resume['tick']==ready['tick']==done['heldTick'] and done['result']['tick']==ready['tick']+1
            assert resume['boardSha256']==ready['hash'] and resume['rngCalls']==ready['rngCalls'] and resume['heldWallMs']>=1000
            assert done['sameBoard'] and done['sameEffect'] and done['allAppendedCallsMatched'] and done['actualCalls']>0
            assert not done['visualSplit'] and not resume['visualSplit']
            records=view['records']
            assert len(records)==4 and records[0]['tick']==records[1]['tick']==5 and records[2]['tick']==records[3]['tick']==30
            assert not records[0]['visibleSunflowerAtR1C1'] and records[2]['visibleSunflowerAtR1C1']
            assert records[0]['sameSemantic'] and records[2]['sameSemantic'] and records[1]['unique']>=100 and records[3]['unique']>=100
            assert records[1]['pixelSha256']!=records[3]['pixelSha256']
            proof=dict(ready=ready,view=view,resume=resume,done=done,acks=acks,originalArbitraryRollbackEquivalent=False)
            print(json.dumps(proof,indent=2),flush=True);pathlib.Path(output).write_text(json.dumps(proof,indent=2))
        finally:
            for c in clients:
                try:c.close()
                finally:c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
