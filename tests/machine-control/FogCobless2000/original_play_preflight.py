"""Self-authored registration-only witness; stop at first native W1, no author worker."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile
from check import Trace,wait,hashfile,host,SDK
from formation_codec import decode,from_fe_board
HERE=Path(__file__).resolve().parent
EXPECTED=[14,15,30,10,2,20,17,16,63,8]
def run(game,driver,dotnet,output):
    game,driver=map(lambda p:Path(p).resolve(strict=True),(game,driver));output=Path(output).resolve();output.mkdir(exist_ok=False)
    for k in list(os.environ):
        if k.startswith(("PVZ_AVZ","PVZ_FE_","PVZ_DSL","PVZ_REPLAY")):os.environ.pop(k)
    os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_FE_ORIGINAL_PLAY_PREFLIGHT_QA="1")
    with tempfile.TemporaryDirectory(prefix="pvz-fogcobless2000-original-play-preflight-") as tmp,(output/"trace.log").open("x") as log:
        tmp=Path(tmp);root=tmp/"isolated";exe=tmp/"trusted";assert not root.exists()
        for standard in ('c++20','c++23'):
            subprocess.run(['g++','-std='+standard,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'original_play_fixture.cpp'),'-o',str(exe)],check=True)
        c=Trace([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),"run-original-play-preflight","slow",str(root)],cwd=game,version=2,log=log)
        events=[];first=last=w1=None;frames=0;redacted=True;sunChanges=[];collectorAtW1=None;firstRound=w1Round=None
        def record(e):
            nonlocal first,last,w1,frames,redacted,collectorAtW1,firstRound,w1Round
            k=e['kind']
            if k=='frame':
                f=e['frame'];assert f['active'] and f['complete'] and f['sun']>=5000 and f['wave'] in (0,1), ({k:f.get(k) for k in ('active','complete','sun','wave','tick','epoch')},last,frames)
                assert [s['type'] for s in f['seeds']]==EXPECTED,f['seeds']
                current={x:f[x] for x in ('epoch','tick','wave','sun','rows','scene')}
                if first is None:
                    assert f['sun']==5000;first=current;c.write('FIRST_HELD_FRAME',current);firstRound=c.ask('roundstate');c.write('NATIVE_ROUND_W0',firstRound)
                if last is not None:
                    assert f['epoch']==last['epoch'] and f['tick']==last['tick']+1 and f['sun']>=last['sun'],(last,current)
                    if f['sun']!=last['sun']:
                        status=c.ask('autocollect','status');assert status['ok'] and status['enabled'] and status['collected']>0
                        d=status['byType'];value=25*d['sun']+15*d['smallSun']+50*d['largeSun']
                        assert value>=f['sun']-5000
                        change={'tick':f['tick'],'from':last['sun'],'to':f['sun'],'collector':status};sunChanges.append(change);c.write('NATIVE_SUN_CHANGE',change)
                last=current;frames+=1
                if f['wave']==1:
                    assert w1 is None;w1=current;c.write('FIRST_HELD_W1',current);collectorAtW1=c.ask('autocollect','status');c.write('NATIVE_COLLECTOR_W1',collectorAtW1);w1Round=c.ask('roundstate');c.write('NATIVE_ROUND_W1',w1Round)
            elif k=='input-wire':
                assert not any(r.startswith(("PW ","PZD ","PZH ","PZ ","PE ","PRIVATEENTITY ","PRIVATEWAVE ")) for r in e['records'])
            elif k in ('queued','ack'):
                raise AssertionError(f'unexpected combat operation: {e}')
            elif k in ('private-startup-sun','deck-intent','deck-started','private-scenario-mods','exact-sync-armed','preview-bound','deck-confirmed','fight-enter','fight-exit'):
                events.append(e);c.write('HOST_'+k.upper(),e)
        try:
            pre=wait(lambda:c.qa['PREFLIGHT_READY'][-1] if c.qa['PREFLIGHT_READY'] else None,timeout=120)
            assert pre['stage']==99 and pre['seed']==3 and pre['sun']==5000 and pre['wave']==pre['spawned']==pre['selected']==0 and pre['mowers']==0
            plan=decode((HERE/'fe-toolkit.txt').read_text().strip());assert from_fe_board(pre).encode()==plan.encode()
            assert pre['allowed'][23]==pre['allowed'][32]=='1' and pre['allowed'][16]=='0'
            original=c.ask('roundstate');assert original['phase']=='chooser' and original['round']==99 and not original['active']
            preview=c.ask('deckroster');assert preview['source']=='native-street-preview' and preview['types'][23]==preview['types'][32]=='1' and preview['types'][16]=='0'
            actual=c.ask('avz-debug-roster-current');assert actual['rows']==pre['rows'] and actual['sha256']==pre['sha256'] and not actual['configured']
            stats=host.run_live(c,exe,timeout=180,poll_interval=.001,max_frames=2000,exact_sync=True,private_avz=True,private_scenario=2,original_private_startup_sun=True,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            assert stats['frames']==frames>1 and stats['requests']==stats['receipts']==0,(stats,frames)
            assert first and first['wave']==0 and w1==last and w1['wave']==1
            e0=wait(lambda:c.qa['ORIGINAL_PLAY_ENTRY'][-1] if c.qa['ORIGINAL_PLAY_ENTRY'] else None,timeout=10)
            e1=wait(lambda:c.qa['ORIGINAL_PLAY_W1'][-1] if c.qa['ORIGINAL_PLAY_W1'] else None,timeout=10)
            for e in (e0,e1):
                assert e['stage']==99 and e['seed']==3 and e['sun']>=5000 and e['deck']==EXPECTED
                assert e['rows']==pre['rows'] and e['sha256']==pre['sha256'] and e['allowed']==pre['allowed']
                assert e['plants']==pre['plants'] and e['ladders']==pre['ladders'] and from_fe_board(e).encode()==plan.encode()
                assert e['preview']==0 and e['mowers']==[] and len(e['ladders'])==4 and len(e['plants'])==64
            assert e0['wave']==e0['spawned']==0 and e1['wave']==e1['spawned']==1 and e1['combat'] and len(e0['combat'])==0
            assert e0['sun']==5000 and e0['sunInFlight']==0 and e1['sun']==w1['sun']
            assert [z['type'] for z in e1['combat']]==[x for x in pre['rows'][0] if x>=0]
            assert all(1<=z['row']<=6 and z['wave']==0 for z in e1['combat'])
            for state,frame in ((firstRound,first),(w1Round,w1)):
                assert state['ok'] and state['active'] and state['phase']=='playing' and state['round']==99
                assert (state['boardSession'],state['epoch'],state['tick'],state['wave'])==(original['boardSession'],frame['epoch'],frame['tick'],frame['wave'])
            assert [e['seeds'] for e in events if e['kind']=='deck-confirmed']==[EXPECTED]
            assert len([e for e in events if e['kind']=='preview-bound'])==1
            d=collectorAtW1['byType'];value=25*d['sun']+15*d['smallSun']+50*d['largeSun']
            assert e1['sun']-5000+e1['sunInFlight']==value,(e1['sun'],e1['sunInFlight'],collectorAtW1)
            assert not sunChanges or all(x['collector']['receipts'] for x in sunChanges)
            assert [(e['kind'],e['seeds']) for e in events if e['kind']=='deck-intent']==[('deck-intent',EXPECTED)]
            assert len([e for e in events if e['kind']=='deck-started'])==1
            assert [e['sun'] for e in events if e['kind']=='private-startup-sun']==[5000]
            assert [e['mask'] for e in events if e['kind']=='private-scenario-mods']==[2]
            result=dict(stage=99,seed=3,source='native original slow fixture; first-party registration only',authorExecuted=False,combatStrategyExecuted=False,
                nativePreflight=pre,originalRound=original,preview=preview,actualRoster=actual,nativeW0=e0,nativeW1=e1,firstHeld=first,w1Held=w1,events=events,stats=stats,
                noMowerScenario=True,originalMowerStateKnown=False,actualDeck=EXPECTED,strictStandards=['c++20','c++23'],nativeSha=hashfile(game/'Lawn.dll'),workerSha=hashfile(exe),driverSha=hashfile(driver),
                privateTraceRedacted=redacted,sunChanges=sunChanges,collectorAtW1=collectorAtW1,firstRound=firstRound,w1Round=w1Round,mowerGate='unknown historical author mower state; not eligible to assert exact author saved-game equivalence or full script execution')
            (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('ORIGINAL FIRST-PARTY PLAY PREFLIGHT PASS',frames,first,w1,'waveSHA',pre['sha256'],flush=True)
        finally:
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
            c.finished.wait(3)
            try:c.close()
            except BrokenPipeError:pass
if __name__=='__main__':run(*sys.argv[1:])
