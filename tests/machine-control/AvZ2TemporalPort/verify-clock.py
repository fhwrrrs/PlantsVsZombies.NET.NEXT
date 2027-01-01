from pathlib import Path
import os,subprocess,json,sys
d=Path(sys.argv[1]).resolve(strict=True)
def case(kind):
    rows=["BOOT 2 1","14 1 6 889 1","15 1 7 890 2","FRAME 1 0 0 0","FRESH_PLANTS_RESULT 2 1 2 2"]
    for ty,c,id in [(14,5,889),(15,6,890)]:
        rows.append(f"FP {id if kind!='changed_t0' else id+2} {ty} 0 {c} 300 0 300 0 0 0 0 0 0 0 0 -1 -1")
    for t in range(2,102):
        rows.append(f"FRAME {t} {2 if t<101 else 0} {2 if t==101 else 0} {2 if t==2 else 0}")
        if t<101:
            rows.extend([f"P {900 if (kind=='changed_t1' and t==2 or kind=='changed_t90' and t==91) else 889} 14 1 6 300 0","P 890 15 1 7 300 0"])
        else:rows.extend([f"E 1 {888 if kind=='changed_effect' else 889} 14 1 6 {99 if kind=='early_effect' else 100}","E 2 890 15 1 7 100"])
        if t==2:rows.extend([f"A 1 {'seed-not-ready' if kind=='refused' else 'planted'} {2 if kind=='stale_ack' else 1}","A 2 planted 1","ASH_TIMING_RESULT 2 1 registered 99 99","ASH_TIMING_RESULT 2 2 registered 99 99"])
        if t==91:
            cd={'low':6,'high':14,'minus3':7,'plus3':13,'minus1':9,'plus1':11}.get(kind,10)
            bad=897 if kind=='bad_clock' else 1
            out='outside-tolerance' if cd in (6,14) else 'corrected'
            rows.extend([f"ASH_TIMING_RESULT 91 {bad} {out} {cd} {cd if out=='outside-tolerance' else 10}","ASH_TIMING_RESULT 91 2 corrected 10 10"])
    rows.append("FINISH")
    p=subprocess.run([str(d/('clock-worker.exe' if os.name=='nt' else 'clock-worker'))],input='\n'.join(rows)+'\n',capture_output=True,text=True,timeout=8,env=dict(os.environ,PVZ_AVZ2_ORIGINAL_ASH_TIMING='1'))
    assert (p.returncode==0)==(kind in ('normal','low','high','minus3','plus3','minus1','plus1')) and p.returncode in (0,3),(kind,p.returncode,p.stderr,p.stdout[-200:])
    assert 'ASH_OBSERVE_CLOCK' not in p.stdout
    if p.returncode==0:assert 'FINISHED 101' in p.stdout and p.stdout.count('ASH_TIMING_REGISTER_SAME')==2 and p.stdout.count('ASH_TIMING_APPLY_UNIQUE')==2
    print(json.dumps(dict(case=kind,rc=p.returncode,error=p.stderr.strip(),simulated=True)))
for k in ('normal','changed_t0','changed_t1','changed_t90','changed_effect','early_effect','refused','stale_ack','low','high','minus3','plus3','minus1','plus1','bad_clock'):case(k)
