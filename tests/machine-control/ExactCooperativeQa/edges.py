"""End-to-end around a real parent pipe. No synthesized physical inputs."""
import csv, json, os, sys, time
from pathlib import Path
from native import ct, setup_pool

def run(game, driver, dotnet, out):
    game=Path(game).resolve(strict=True); driver=Path(driver).resolve(strict=True)
    out=Path(out).resolve(); out.mkdir()
    os.environ.pop('PVZ_EXACT_COOPERATIVE_1X',None)
    os.environ.update(PVZ_QA_TICKS='160')
    c=ct.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),
        '--depsfile',str(game/'Lawn.deps.json'),str(driver),str(out/'fresh'),'--isolated-pool-fixture'],cwd=game,version=2)
    try:
        def arm(c):
            r=c.ask('sync','arm');assert r.get('result')=='armed',r
        setup_pool(c,prestart=arm)
        first=c.ask('sync','status')
        assert first['held'] and first['tick']==1
        time.sleep(2.4)
        timeout=c.ask('sync','status')
        assert not timeout['armed'] and timeout['tick']>first['tick'],timeout
        assert c.ask('sync','nowop',timeout['epoch'],timeout['tick'],'card',1,2,5).get('error')=='sync-unavailable'
        arm(c); held=c.ask('sync','status')
        for i in range(105):
            v=c.ask('sync','status')
            if v.get('error')=='sync-lease-expired':continue
            if not v.get('armed'):break
            assert v['tick']==held['tick']
        assert not v['armed'] and i<=97,(v,i)
        arm(c); last=c.ask('sync','status');assert last['held']
        c.close()  # EOF while held, not sync end.
        assert c.process.wait(15)==0
        rows=list(csv.DictReader((out/'native-state.tsv').open(),delimiter='\t'))
        assert [int(r['tick']) for r in rows]==list(range(1,161))
        for key in ['widget_updates','app_counter','board_last_widget']:
            counts=[int(r[key]) for r in rows]
            assert all(b-a==1 for a,b in zip(counts,counts[1:])),(key,counts[:20])
        result={'timeout':timeout,'budgetQueriesUntilRelease':i+1,'eofAtTick':last['tick'],
                'ordinaryPostEofLastTick':160,'contiguousNativeCounters':True}
        (out/'result.json').write_text(json.dumps(result,indent=2))
        print(result)
    finally:
        if c.process.poll() is None:
            c.close();c.process.terminate();c.process.wait(10)

if __name__=='__main__':run(*sys.argv[1:])
