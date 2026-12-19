#!/usr/bin/env python3
"""Count and describe observed CPU timings, keeping small event samples explicit."""
import argparse, csv, json, math, statistics
from pathlib import Path
from collections import defaultdict
a=argparse.ArgumentParser()
a.add_argument("run",type=Path)
r=a.parse_args().run
d=json.loads((r/'summary.json').read_text())
if not d['scenarioPass'] or d['dropped']:
    raise SystemExit('Not a valid performance run.')
phases=defaultdict(list)
removed=defaultdict(int)
with (r/'timing.csv').open(newline='') as f:
    for row in csv.DictReader(f):
        kind=row['kind'];
        if kind == 'SerializeAllocation': continue
        dt=int(row['duration_ticks']); tick=int(row['fixture_tick'])
        # Optional screenshot is warmup-only; fixture schedule, saves, and outliers all remain.
        if dt < 0: raise SystemExit('Nonmonotonic measurement.')
        phases[kind].append(dt*1000/d['stopwatchFrequency'])
print('scenario,kind,n,median_ms,p95_ms,p99_ms,max_ms,sample_gt10ms')
for kind,lst in sorted(phases.items()):
    s=sorted(lst); n=len(s)
    p95=f'{s[math.ceil(.95*n)-1]:.6f}' if n>=100 else 'NA-too-few'
    p99=f'{s[math.ceil(.99*n)-1]:.6f}' if n>=500 else 'NA-too-few'
    print(f"{d['scenario']},{kind},{n},{statistics.median(s):.6f},{p95},{p99},{s[-1]:.6f},{sum(x>10 for x in s)}")
