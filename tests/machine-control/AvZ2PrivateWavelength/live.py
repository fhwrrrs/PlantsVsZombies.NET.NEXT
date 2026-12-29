"""Actual private native timed wave and flag-warning proof. No external script execution."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('scenario_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode):
    assert mode in ("normal","flag","abort","disabled")
    wave=9 if mode=='flag' else 1;length=1600 if mode=='flag' else 1127
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_WAVELENGTH_FIXTURE='1').items():os.environ[k]=v
    if mode=='flag':os.environ['PVZ_AVZ_PRIVATE_FLAG_WAVELENGTH_QA']='1'
    if mode=='disabled':os.environ.pop('PVZ_AVZ_PRIVATE_WAVELENGTH_FIXTURE')
    with tempfile.TemporaryDirectory(prefix='avz52-wavelength-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror',f'-DQA_WAVE={wave}',f'-DQA_LENGTH={length}',f'-DQA_ABORT={int(mode=="abort")}','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            info=c.ask('avz-debug-wavelength-info')
            if mode=='disabled':
                assert not info.get('ok')
                pathlib.Path(output).write_text(json.dumps(dict(mode=mode,info=info),indent=2));return
            assert info.get('profile')=='private-avz-wavelength-v1' and info.get('altersWaveTiming') is True
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            events=[];anchors={};failed=[]
            native=c.ask
            def checked(*parts,**kwargs):
                if parts[0]=='avz-debug-wavelength' and len(parts)==5:
                    bad=native(parts[0],parts[1],int(parts[2])+1,parts[3],parts[4],**kwargs)
                    assert not bad.get('ok'),bad
                    failed.append(bad)
                return native(*parts,**kwargs)
            c.ask=checked
            def record(r):
                if r['kind']=='private-wavelength':events.append(r);print(r,flush=True)
                if r['kind']=='frame' and r['frame']['tick']%200==0:print('TRACE',r['frame']['tick'],r['frame']['wave'],r['frame'].get('waveStart'),r['frame'].get('confirmedNextWaveIn'),flush=True)
                if r['kind']=='frame' and r['frame'].get('waveStart')==r['frame']['tick']:
                    anchors[r['frame']['wave']]=r['frame']['tick'];print('ANCHOR',anchors,flush=True)
            stats=host.run_live(c,exe,timeout=180,poll_interval=.001,max_frames=6000,exact_sync=True,private_avz=True,private_scenario=0,private_wavelength=[[wave,length]],preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            assert len(events)==1 and len(failed)==1 and events[0]['tick']==anchors[wave]+1,(events,failed,anchors)
            if mode=='abort':
                deny=c.ask('avz-debug-wavelength-frame','frame');assert deny.get('error')=='private-wavelength-scenario-invalidated',deny
            else:
                assert anchors[wave+1]-anchors[wave]==length,anchors
                deny=c.ask('avz-debug-wavelength-frame','frame');assert not deny.get('ok')
            proof=dict(mode=mode,anchors=anchors,events=events,failed=failed,stats=stats,after=deny)
            pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('WAVELENGTHQA PASS',proof,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
