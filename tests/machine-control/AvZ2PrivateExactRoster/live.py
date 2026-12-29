"""Native explicit fixed-spawn compatibility, never normal game nor AI profile."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('scenario_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode="normal"):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    assert mode in ('normal','mismatch','flag','flag-override','flag-historic')
    wave,length=(9,1346) if mode.startswith('flag') else (1,601)
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_WAVELENGTH_FIXTURE='1').items():os.environ[k]=v
    if mode.startswith('flag'):os.environ['PVZ_AVZ_PRIVATE_FLAG_WAVELENGTH_QA']='1'
    else:os.environ.pop('PVZ_AVZ_PRIVATE_FLAG_WAVELENGTH_QA',None)
    with tempfile.TemporaryDirectory(prefix='avz55-private-exact-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror',*(['-DQA_FLAG'] if mode.startswith('flag') else []),*(['-DQA_FLAG_OVERRIDE'] if mode in ('flag-override','flag-historic') else []),*(['-DQA_HISTORIC_FLAG'] if mode=='flag-historic' else []),'-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            start=c.ask('avz-debug-roster-current');assert start.get('ok') and start['round']==0,start
            original=start['sha256'];bad=c.ask('avz-debug-exact-roster-config',start['epoch'],start['tick']+1,0,0,1,0,0);assert not bad.get('ok')
            assert c.ask('avz-debug-roster-current')['sha256']==original
            negatives=[]
            for args in ([1,20,0],[1,0,2,2,1,0,2,1,0],[1,4,0],[1,0,1,21,1,0]):
                refusal=c.ask('avz-debug-exact-roster-config',start['epoch'],start['tick'],0,0,*args)
                assert not refusal.get('ok') and c.ask('avz-debug-roster-current')['sha256']==original,refusal
                negatives.append(refusal)
            events=[];anchors={}
            def record(r):
                if r['kind'] in ('private-exact-roster','private-wavelength','private-scenario-mods'):events.append(r);print(r,flush=True)
                if r['kind']=='frame' and r['frame'].get('waveStart')==r['frame']['tick']:anchors[r['frame']['wave']]=r['frame']['tick']
            roster={'round':0,'base':[0,2,4,0,20],'waves':[[2,[4,0]]]}
            if mode=='mismatch':roster['waves']=[[2,[0,4]]]
            if mode in ('flag-override','flag-historic'):roster['waves'].append([10,[0,4]])
            if mode=='flag-historic':roster['preserve_flag_bungees']=True
            try:
                stats=host.run_live(c,exe,timeout=180,poll_interval=.001,max_frames=4500,exact_sync=True,private_avz=True,private_scenario=2,private_entities=True,private_exact_roster=roster,private_wavelength=[[wave,length]],preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            except RuntimeError as e:
                if mode!='mismatch' or 'declaration differs' not in str(e):raise
                proof=dict(mode=mode,refusal=str(e),events=events,roundstate=c.ask('roundstate'),negatives=negatives);assert proof['roundstate']['phase']=='chooser',proof
            else:
                assert mode in ('normal','flag','flag-override','flag-historic') and anchors[wave+1]-anchors[wave]==length,(events,anchors,stats)
                proof=dict(mode=mode,stats=stats,events=events,anchors=anchors,stale=bad,negatives=negatives)
            pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('EXACTQA PASS',proof,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
