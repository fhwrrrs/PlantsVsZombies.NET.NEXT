"""Dedicated isolated native dancer-clock mode proof; ordinary game profile forbidden."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_maid_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode="normal"):
    assert mode in ("normal","missing","disabled","ordinary","auto")
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MAID_FIXTURE='1').items():os.environ[k]=v
    os.environ.pop('PVZ_REPLAY_CHECKPOINT_QA',None)
    if mode in ('missing','auto'):os.environ['PVZ_AVZ_PRIVATE_MAID_MISSING_QA']='1'
    if mode in ('disabled','ordinary'):os.environ.pop('PVZ_AVZ_PRIVATE_MAID_FIXTURE',None)
    if mode=='ordinary':os.environ.pop('PVZ_AVZ_PRIVATE_FIXTURE',None)
    with tempfile.TemporaryDirectory(prefix='avz47-private-maid-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/('native.cpp' if mode=='normal' else 'missing.cpp' if mode=='missing' else 'auto.cpp' if mode=='auto' else 'disabled.cpp')),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            info=c.ask('avz-debug-maid-info')
            if mode in ('disabled','ordinary'):assert not info.get('ok'),info
            else:assert info==dict(ok=True,profile='private-avz-maid-v1',altersDanceBehavior=True)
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
                if e['kind']=='private-maid':events.append(e);print(e,flush=True)
            stats=host.run_live(c,exe,timeout=180,poll_interval=.001,max_frames=1200,exact_sync=True,private_avz=mode!='ordinary',private_maid=mode in ('normal','missing','auto'),zombie_state=True,trace=record)
            if mode in ('disabled','ordinary'):
                assert stats['frames']==1 and not events
                pathlib.Path(output).write_text(json.dumps(dict(mode=mode,info=info,stats=stats),indent=2));return
            if mode=='normal':assert [x['mode'] for x in events]==[0,2,1,3,0],events
            elif mode=='missing':assert [x['mode'] for x in events]==[1,0],events
            else:
                assert [x['mode'] for x in events]==[2],events
                import time;time.sleep(.6)
            by={}
            while not c.traces.empty():
                row=c.traces.get_nowait().split()
                if row[:2]==['POOLQA','maid']:
                    _,_,tick,frame,phase,x,summon,count=row
                    by[int(tick)]=dict(frame=int(frame),phase=int(phase),x=float(x),summon=int(summon),followers=int(count))
            if mode=='auto':
                prior=[by[i]['frame'] for i in range(2,40)]
                after=[v['frame'] for k,v in by.items() if k>43]
                assert set(prior)=={16} and len(set(after))>=2 and 16 not in set(after),(prior,after)
                proof=dict(mode=mode,events=events,stats=stats,forcedFrames=len(prior),restoredFrames=sorted(set(after)))
                print(json.dumps(proof,indent=2));pathlib.Path(output).write_text(json.dumps(proof,indent=2));return
            if mode=='missing':
                first=by[min(by)];after=max(v['followers'] for k,v in by.items() if 1<=k<=230)
                assert first['followers']==0 and after>=1,(first,after)
                proof=dict(mode=mode,events=events,stats=stats,followersBefore=first['followers'],followersAfter=after,firstSummonTick=min(k for k,v in by.items() if v['followers']>0))
                print(json.dumps(proof,indent=2));pathlib.Path(output).write_text(json.dumps(proof,indent=2));return
            start=events[1]['tick']
            conditions=[]
            for name,l,r,frame in [('dance',start+1,start+29,16),('call',start+31,start+54,12),('move',start+56,start+84,11)]:
                rows=[by[i] for i in range(l,r+1)]
                values=set(v['frame'] for v in rows)
                delta=rows[-1]['x']-rows[0]['x']
                print('MAID_NATIVE_MODE',name,len(rows),values,delta,rows[0]['followers'],rows[-1]['followers'],flush=True)
                assert values=={frame},(name,values)
                if name in ('dance','call'):assert abs(delta)<.001,(name,delta)
                else:assert delta<-.1,(name,delta)
                conditions.append(dict(name=name,frames=len(rows),nativeDancerFrame=frame,xDelta=delta,followersBefore=rows[0]['followers'],followersAfter=rows[-1]['followers']))
            normal=[by[i] for i in range(start+86,start+119)]
            assert len(set(v['frame'] for v in normal))>1
            proof=dict(events=events,stats=stats,conditions=conditions,stockFrames=sorted(set(v['frame'] for v in normal)))
            print(json.dumps(proof,indent=2));pathlib.Path(output).write_text(json.dumps(proof,indent=2))
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
