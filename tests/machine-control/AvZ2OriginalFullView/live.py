"""Actual private profile: original alive filter sees native alive entities; public fog remains unchanged."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_full_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
class NativeTraceClient(trace.TraceClient):
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith((b"POOLQA ",b"FOGQA ")):
                    msg=line.decode("ascii",errors="replace").strip();self.traces.put(msg)
                    if msg.startswith("FOGQA spawn"):print(msg,flush=True)
                else:self.recent_output.append(line.decode("utf-8",errors="replace").strip())
        finally:self._answers.put(None)
def run(game,driver,dotnet,output,scene):
    assert scene in ('pool','fog');fog=scene=='fog';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1').items():os.environ[k]=v
    for k in ('PVZ_AVZ_PRIVATE_DETAIL_QA','QA_FOG_NATIVE','PVZ_AVZ_PRIVATE_MODS_FIXTURE','PVZ_AVZ_PRIVATE_SCENARIO','PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES'):os.environ.pop(k,None)
    if fog:os.environ['QA_FOG_NATIVE']='1'
    else:os.environ['PVZ_AVZ_PRIVATE_DETAIL_QA']='1'
    with tempfile.TemporaryDirectory(prefix='avz-original-full-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=NativeTraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if fog else '--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            source=c.ask;private=[];public=[];native=[]
            def checked(*parts,**kwargs):
                r=source(*parts,**kwargs)
                if parts[0]=='avz-debug-entities' and r.get('ok') and r['zombies']:private.append((r['tick'],len(r['zombies'])))
                return r
            c.ask=checked
            def record(e):
                if e['kind']=='frame':public.append((e['frame']['tick'],e['frame']['enemiesHidden'],len(e['frame']['zombies'])))
                if e['kind']=='input-wire':assert not any(x.startswith(('PZ ','PZH ','PZD ','PE ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=360,poll_interval=.001,max_frames=3800,exact_sync=True,private_avz=True,private_entities=True,original_lawn_coordinates=True,original_full_zombies=True,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            time.sleep(.1)
            while not c.traces.empty():
                row=c.traces.get_nowait()
                if row.startswith(('FOGQA spawn','POOLQA native-detail')):native.append(row)
            assert len(private)==5 and max(n for _,_,n in public)==0 and all(hidden==fog for _,hidden,_ in public) and stats['requests']==stats['receipts']==0,(private,public[-10:],stats,native)
            ticks={tick for tick,_ in private}
            if not fog:native=[line for line in native if int(line.split()[2]) in ticks]
            assert native, 'independent native actual entity evidence unavailable'
            result=dict(scene=scene,stats=stats,privateCounts=private,publicObserved=public[-10:],nativeEvidence=native,privateTraceRedacted=True,noFogRemoval=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('ORIGINAL FULL NATIVE PASS',result,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
