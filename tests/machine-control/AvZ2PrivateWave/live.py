"""Trusted self-authored native scripts; separate private fixture, no external script execution."""
import json,os,pathlib,queue,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
import importlib.util
spec=importlib.util.spec_from_file_location('private_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
def digest(value):
    h=14695981039346656037
    for row in value:
        for x in row:h=((h^(x if x>=0 else 0xffffffff))*1099511628211)&0xffffffffffffffff
    return h
def run(game,driver,dotnet,output,mode):
    assert mode in ('private','disabled','ordinary')
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
    os.environ.pop('PVZ_REPLAY_CHECKPOINT_QA',None)
    if mode=='private':os.environ['PVZ_AVZ_PRIVATE_FIXTURE']='1'
    else:os.environ.pop('PVZ_AVZ_PRIVATE_FIXTURE',None)
    with tempfile.TemporaryDirectory(prefix='avz42-private-wave-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        src='native.cpp' if mode=='private' else 'negative.cpp'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/src),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        evidence=[]
        try:
            assert ('private-avz-local-v1' not in str(c.ask('capabilities')))
            info=c.ask('avz-debug-info')
            if mode=='private':assert info==dict(ok=True,profile='private-avz-local-v1',readOnly=True),info
            else:assert not info.get('ok'),info
            deck=[1,16,3,30,14,62,35,36,0]
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            if mode=='private':
                unheld=c.ask('avz-debug-read',0,0);assert not unheld.get('ok'),unheld
            old=c.ask;stale=[];first_plan=[]
            def ask(*parts,**kwargs):
                r=old(*parts,**kwargs)
                if parts[0]=='avz-debug-read' and r.get('ok'):
                    if not stale:
                        bad=old('avz-debug-read',parts[1],int(parts[2])+1)
                        assert bad=={'ok':False,'error':'private-avz-stale-observation'},bad
                        stale.append(bad)
                    if not first_plan:first_plan.extend(v for v in r['rows'][0] if v!=-1)
                    evidence.append(dict(tick=r['tick'],refresh=r['refreshCountdown'],digest=digest(r['rows']),length=len(r['rows'])*50,valid=sum(v!=-1 for row in r['rows'] for v in row)))
                return r
            c.ask=ask
            stats=host.run_live(c,exe,timeout=95,poll_interval=.001,max_frames=100,exact_sync=True,private_avz=mode=='private')
            assert stats['frames']==(25 if mode=='private' else 1),stats
            if mode=='private':assert len(evidence)==25 and [x['refresh'] for x in evidence]==list(range(evidence[0]['refresh'],evidence[0]['refresh']-25,-1))
            c.ask=old
            released=c.ask('avz-debug-read',0,0)
            assert not released.get('ok'),released
            native_spawn=None
            if mode=='private':
                # Let ordinary native play advance without a script until first wave.
                deadline=time.monotonic()+45
                while time.monotonic()<deadline:
                    try:line=c.traces.get(timeout=.2)
                    except queue.Empty:continue
                    if line.startswith('POOLQA private-spawn '):
                        _,_,tick,values=line.split(' ',3);actual=[int(x) for x in values.split(',') if x]
                        assert actual==sorted(first_plan),(actual,first_plan)
                        native_spawn=dict(tick=int(tick),count=len(actual),actualTypeMultisetMatchesPlan=True)
                        break
                assert native_spawn is not None
            proof=dict(mode=mode,info=info,evidence=evidence,afterRelease=released,stale=stale,stats=stats,nativeSpawn=native_spawn)
            print('PRIVATE PROOF JSON',json.dumps(proof),flush=True);pathlib.Path(output).write_text(json.dumps(proof,indent=2))
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
