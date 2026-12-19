#!/usr/bin/env python3
"""Analyze same-state codec ABBA bins. Time per encode; allocation per encode."""
from pathlib import Path
from statistics import median
import argparse,csv
p=argparse.ArgumentParser()
p.add_argument("codec_csv",type=Path)
a=p.parse_args()
with a.codec_csv.open(newline="") as f: records=list(csv.DictReader(f))
assert len(records)==48 and {r['round'] for r in records}=={str(i) for i in range(12)}
assert all(r['byte_equal']=='1' and int(r['payload_bytes'])>0 for r in records)
assert len({r['payload_bytes'] for r in records})==1
def gain(a,b): return 100*(a-b)/a
ranges={}
for n in range(12):
    rows=[r for r in records if int(r['round'])==n]
    assert [int(r['leg']) for r in rows]==list(range(4))
    expected=(['legacy','candidate','candidate','legacy'] if n%2==0
              else ['candidate','legacy','legacy','candidate'])
    assert [r['codec'] for r in rows]==expected
    for name in ("legacy","candidate"):
        xs=[r for r in rows if r['codec']==name]
        saves=[int(r['n']) for r in xs]
        assert saves==[32,32]
        us=[int(r['elapsed_ticks'])*1e6/(int(r['stopwatch_frequency'])*int(r['n'])) for r in xs]
        alloc=[int(r['allocated_bytes'])/int(r['n']) for r in xs]
        ranges.setdefault(name,[]).append((median(us),median(alloc)))
old=ranges['legacy']; new=ranges['candidate']
tg=[gain(o[0],n[0]) for o,n in zip(old,new)]
ag=[gain(o[1],n[1]) for o,n in zip(old,new)]
for n,vals in ranges.items():
    print(n,"median us/encode",round(median(v[0] for v in vals),3),"median B/encode",round(median(v[1] for v in vals)))
print("paired median percent median/min/max latency gain",*(round(float(f(tg)),2) for f in (median,min,max)))
print("paired median percent median/min/max allocation gain",*(round(float(f(ag)),2) for f in (median,min,max)))
print(f"candidate faster in {sum(x>0 for x in tg)}/12 paired blocks; all 48 payload checkpoints exactly match")
