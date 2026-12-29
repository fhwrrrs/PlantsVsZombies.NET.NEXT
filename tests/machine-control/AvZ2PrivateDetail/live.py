"""Actual isolated private detailed zombie observations, independently logged native fields."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_details_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_DETAIL_QA='1').items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='avz-private-detail-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0];assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            native=c.ask;observed={};native_rows={};ordinary=[]
            def checked(*parts,**kwargs):
                r=native(*parts,**kwargs)
                if parts[0]=='avz-debug-entities' and r.get('ok'):
                    for z in r['zombies']:
                        observed[(r['tick'],z['id'])]=z
                return r
            c.ask=checked
            def record(e):
                if e['kind']=='frame':
                    ordinary.append(len(e['frame']['zombies']))
                    while not c.traces.empty():
                        line=c.traces.get_nowait()
                        if line.startswith('POOLQA native-detail '):
                            a=line.split()[2:];native_rows[(int(a[0]),int(a[1]))]=a[2:]
                if e['kind']=='input-wire':assert not any(x.startswith(('PZ ','PZH ','PZD ','PE ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=100,poll_interval=.001,max_frames=30,exact_sync=True,private_avz=True,private_entities=True,trace=record)
            time.sleep(.1)
            while not c.traces.empty():
                line=c.traces.get_nowait()
                if line.startswith('POOLQA native-detail '):
                    a=line.split()[2:];native_rows[(int(a[0]),int(a[1]))]=a[2:]
            assert len(observed)==25 and max(ordinary)==0, (stats,ordinary,observed)
            proof=[]
            for key in sorted(observed.keys()&native_rows.keys()):
                z=observed[key];d=z['detail'];g=d['geometry'];a=native_rows[key]
                # native fixture reads actual object independently; SDK runner
                # additionally verifies stale animation and counter progression.
                assert [z['type'],d['state'],d['countdown'],d['slow'],d['freeze'],d['fixation']]==list(map(int,a[:6])),(key,z,a)
                assert abs(d['y']-float(a[6]))<.0001 and abs(d['rate']-float(a[7]))<.00001,(key,z,a)
                assert [g[k] for k in ('attackAbscissa','attackWidth','bulletAbscissa','hurtWidth')]==list(map(int,a[8:12])),(key,z,a)
                proof.append(dict(tick=key[0],id=key[1],type=z['type'],details=d))
            assert len(proof)>=20 and {z['type'] for z in proof}=={0,4,7,15,23},proof
            result=dict(stats=stats,nativeMatched=proof,ordinaryVisibleCounts=ordinary,privateTraceExcluded=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('DETAILQA PASS',len(proof),stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
