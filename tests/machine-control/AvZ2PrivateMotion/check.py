"""Check native, self-authored trajectory evidence. No external original script execution."""
import collections,json,statistics,sys
from pathlib import Path

def check(filename,expect_crossing):
    groups=collections.defaultdict(list)
    summary=None
    for line in Path(filename).read_text().splitlines():
        a=line.split()
        if len(a)==6 and a[:1]==["MOTIONQA"] and a[1]!="SUM":
            tick,identity,kind=map(int,a[1:4]);actual,predicted=map(float,a[4:6])
            groups[(identity,kind)].append((tick,actual,predicted))
        elif a[:2]==["MOTIONQA","SUM"]:
            summary=list(map(int,a[2:]))
    assert len(groups)==4 and {kind for _,kind in groups}=={0,2,4,6}
    assert summary is not None and summary[0]>=2 and summary[1]>0 and summary[2]>0
    if expect_crossing: assert len(summary)==4 and summary[3]==1
    results=[]
    for (identity,kind),rows in groups.items():
        assert [t for t,*_ in rows]==list(range(821))
        errors=sorted(abs(a-b) for _,a,b in rows)
        cross_actual=next((t for t,a,_ in rows if a<765),None)
        cross_estimate=next((t for t,_,b in rows if b<765),None)
        assert errors[-1]<=.5,(kind,errors[-1])
        if expect_crossing:
            assert cross_actual is not None and cross_estimate is not None and abs(cross_actual-cross_estimate)<=5
        else:assert cross_actual is None and cross_estimate is None
        results.append(dict(type=kind,observations=len(rows),identity=identity,mean=statistics.mean(errors),p50=statistics.median(errors),p95=errors[int(len(errors)*.95)],max=errors[-1],actualCross765=cross_actual,estimatedCross765=cross_estimate))
    return dict(name=Path(filename).name,results=results,unsupportedChilledFrozen=summary[0],recentlyEatenProofs=summary[1],nativeMaxHpProofs=summary[2],activelyEatingRefused=summary[3] if len(summary)==4 else None)
if __name__=='__main__':
    print(json.dumps(dict(far=check(sys.argv[1],False),near=check(sys.argv[2],True)),indent=2))
