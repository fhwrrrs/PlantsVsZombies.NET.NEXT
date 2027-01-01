from pathlib import Path
import os,sys,time,subprocess,json,uuid
d=Path(sys.argv[1]).resolve(strict=True);b=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(b/'tools/avz-next/v2rt'),str(b/'tools/machine-control')]
import host
env=dict(os.environ,PVZ_AVZ2_ORIGINAL_ASH_TIMING='1')
err=d/('diagnostic-fixture-'+uuid.uuid4().hex[:8]+'.stderr');w=host.Worker(d/('diag-test.exe' if os.name=='nt' else 'diag-test'),worker_diagnostics=err)
assert w.line(time.monotonic()+5)=='DONE'
try:w.line(time.monotonic()+5)
except EOFError:pass
else:raise AssertionError('expected real EOF')
pre=w.proc.wait(5);w.close();after=w.proc.poll()
txt=err.read_text()
assert pre==after==7 and txt.strip()=='first-party intentional diagnostic'
print(json.dumps(dict(workerExitBeforeCleanup=pre,workerExitAfterCleanup=after,stderr=txt,independentPID=w.proc.pid)))