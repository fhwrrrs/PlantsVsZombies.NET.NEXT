"""Actual round-1000 native custom roster proof; never executes original third-party scripts."""
import hashlib,importlib.util,json,os,pathlib,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('scenario_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,trace=shared.wait,shared.trace
TYPES=(0,3,8,14,16,18,20,21,22,23,32)
def digest(rows):
    return hashlib.sha256(bytes(v+1 for row in rows for v in row)).hexdigest()
def run(game,driver,dotnet,output,mode):
    assert mode in ("native","demo","reject","condition")
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_ROSTER_QA='1').items():os.environ[k]=v
    os.environ.pop('PVZ_AVZ_PRIVATE_MODS_FIXTURE',None)
    with tempfile.TemporaryDirectory(prefix='avz50-roster-') as t:
        tmp=pathlib.Path(t);c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            assert c.ask('avz-debug-roster-info').get('profile')=='private-avz-native-roster-v1'
            state=wait(lambda:c.ask('roundstate'),lambda r:r.get('round')==1000 and r.get('phase')=='chooser')
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert ready()['slots']==10
            old_ticket=c.ask('deckroster');assert old_ticket.get('ok'),old_ticket
            before=c.ask('avz-debug-roster-current');assert before['ok'] and not before['configured'],before
            assert digest(before['rows'])==before['sha256']
            e,tick=before['epoch'],before['tick']
            def config(types,limits,offset=0):
                return c.ask('avz-debug-roster-config',e,tick+offset,1000,len(types),*types,len(limits),*[v for limit in limits for v in limit])
            assert not config(TYPES,[],offset=1).get('ok')
            assert not config((0,24),[]).get('ok')
            assert not config(TYPES,[(9,32,'eq',0),(9,32,'ne',0)]).get('ok')
            assert c.ask('avz-debug-roster-current')['sha256']==before['sha256']
            limits=[(9,32,'eq',0),(19,32,'ne',0)] if mode=='demo' else [(20,32,'gt',50)] if mode=='reject' else [(1,32,'ge',1),(19,32,'eq',0)] if mode=='condition' else []
            r=config(TYPES,limits)
            if mode=='reject':
                assert not r.get('ok') and c.ask('avz-debug-roster-current')['sha256']==before['sha256']
                pathlib.Path(output).write_text(json.dumps(dict(mode=mode,reply=r,before=before['sha256']),indent=2));return
            if not r.get('ok'):
                status=c.ask('avz-debug-roster-current')
                print('CUSTOM GENERATION REFUSED',r,status.get('poisoned'),flush=True)
                assert status['sha256']==before['sha256'] and status['poisoned'] is True
                assert not c.ask('deckstart').get('ok')
                pathlib.Path(output).write_text(json.dumps(dict(mode=mode,reply=r,rolledBack=status['sha256']==before['sha256'],poisoned=status['poisoned']),indent=2));return
            assert r['configured'] and digest(r['rows'])==r['sha256'] and len(r['rows'])==20 and r['allowed']==''.join('1' if i in TYPES else '0' for i in range(33)),r
            assert all(v==-1 or v==1 or v in TYPES for row in r['rows'] for v in row)
            assert r['sha256']!=before['sha256']
            if mode=='demo':assert r['rows'][8].count(32)==0 and r['rows'][18].count(32)>0
            if mode=='condition':assert r['rows'][0].count(32)>=1 and r['rows'][18].count(32)==0
            assert not c.ask('deckroster','action',old_ticket['ticket'],'deckstate').get('ok')
            assert not config(TYPES,limits).get('ok')
            fresh=c.ask('deckroster');assert fresh.get('ok') and fresh['ticket']!=old_ticket['ticket']
            deck=[1,16,3,30,14,62,35,36,0,2]
            for i,s in enumerate(deck,1):
                ready();a=c.ask('deckpick',s)
                if a.get('error')=='deck-modal':ready();a=c.ask('deckpick',s)
                assert a.get('result')=='card-picked' and a.get('slot')==i,a
            ready();assert c.ask('sync','arm')['ok'];start=c.ask('deckstart')
            assert start.get('result')=='deck-started' or start.get('error')=='deck-modal',start
            # Any native warning is accepted only by the local test fixture's
            # ordinary UI acknowledgment, never by replaying Play.
            print('CUSTOM native deck start',start,flush=True)
            q=wait(lambda:c.ask('sync','status'),lambda z:z.get('ok') and z.get('held'))
            plan=None
            while q['tick']<3500:
                if q['tick']%10==0:
                    plan=c.ask('avz-debug-read',q['epoch'],q['tick'])
                    assert plan.get('ok') and digest(plan['rows'])==r['sha256'],plan
                    if plan['wave']>=1:break
                assert c.ask('sync','advance',q['epoch'],q['tick'],1000).get('ok')
                n=q['tick'];q=wait(lambda:c.ask('sync','status'),lambda z:z.get('ok') and z.get('held') and z.get('tick',-1)>n)
            assert plan and plan['wave']==1,plan
            spawn=None
            while not c.traces.empty():
                a=c.traces.get_nowait().split()
                if a[:2]==['POOLQA','private-roster-spawn']:spawn=list(map(int,a[3].split(',')))
            expected=sorted(v for v in r['rows'][0] if v!=-1)
            assert spawn==expected,(spawn,expected)
            assert c.ask('sync','end').get('ok')
            proof=dict(mode=mode,stage=1000,attempts=r['attempts'],preHash=before['sha256'],hash=r['sha256'],allowed=r['allowed'],limits=limits,actualFirstWave=spawn,expectedFirstWave=expected,tick=q['tick'],rows=r['rows'])
            pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('CUSTOM ROSTER PASS',mode,r['attempts'],len(spawn),q['tick'],flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
