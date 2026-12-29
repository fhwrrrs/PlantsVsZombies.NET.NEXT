"""Private full-view host option and inherited environment fail-closed checks."""
from pathlib import Path
import sys,tempfile,os,time,json
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parents[2]/'tools/avz-next/v2rt'))
import host
base=dict(private_avz=True,private_entities=True,exact_sync=True,original_lawn_coordinates=True,original_full_zombies=True)
results={}
for key in ('private_avz','private_entities','exact_sync','original_lawn_coordinates'):
    options=dict(base);options[key]=False
    try:host.run_live(None,'not-executed',**options)
    except ValueError as e:assert 'original full zombie view' in str(e);results[key]='rejected-before-game'
    else:raise AssertionError(key)
try:host.run_live(None,'not-executed',**dict(base,original_full_zombies=1))
except ValueError:results['nonbool']='rejected-before-game'
else:raise AssertionError('non-bool')
with tempfile.TemporaryDirectory(prefix='full-view-host-gate-') as t:
    exe=Path(t)/'self';exe.write_text('#!'+sys.executable+'\nimport os\nprint("FULL "+os.getenv("PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES","none"),flush=True)\n');exe.chmod(0o700)
    os.environ['PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES']='1'
    for label,opts,expected in [('ordinary',{},'FULL none'),('explicit',dict(original_full_zombies=True,private_avz=True,private_entities=True,original_lawn_coordinates=True,grid_centers=True),'FULL 1')]:
        w=host.Worker(exe,**opts)
        try:assert w.line(time.monotonic()+10)==expected;results[label]='pass'
        finally:w.close()
    os.environ.pop('PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES',None)
Path(sys.argv[1]).write_text(json.dumps(results,indent=2));print(results)
