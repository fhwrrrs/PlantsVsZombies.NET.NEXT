"""Optional user-local source check; no external author source is bundled."""
from pathlib import Path
import sys,tempfile,subprocess,json
root=Path(__file__).resolve().parents[3];port=root/'tools/avz-next/v2rt/temporal-port'
sys.path.insert(0,str(port))
from temporal_convert import PINS,transform,make_reverse_ledger,restore_bytes
from strict_gate import inspect_pair
source=Path(sys.argv[1]).resolve(strict=True)
original={f:(source/f).read_bytes() for f in PINS}
mapped,m=transform(source);assert all(inspect_pair(original,mapped).values())
inverse=make_reverse_ledger(source,mapped);assert restore_bytes(mapped,inverse)==original
print(json.dumps(dict(sourceFiles=len(PINS),reversible=True,originalUnchanged=all((source/f).read_bytes()==b for f,b in original.items()))))
changed=dict(mapped);changed['main.cpp']+=b'\n// changed'
try:restore_bytes(changed,inverse)
except ValueError:print('changed mapped source: refused')
else:raise AssertionError('mutable inverse input accepted')
with tempfile.TemporaryDirectory(prefix='pvz-temporal-reject-',dir=sys.argv[2] if len(sys.argv)>2 else None) as x:
    bad=Path(x)/'incomplete';bad.mkdir()
    r=subprocess.run([sys.executable,'-IB',str(port/'prepare_sources.py'),str(bad),str(Path(x)/'out')],capture_output=True,text=True)
    assert r.returncode==3 and not (Path(x)/'out').exists()
    print('incomplete pinned source: refused, no output')
r=subprocess.run([sys.executable,'-IB',str(port/'temporal_convert.py'),str(source),'--sdk',str(port.parent/'include/avz.h')],capture_output=True,text=True)
assert r.returncode==4,r.stdout+r.stderr
proof=json.loads(r.stdout);assert proof['status']=='REVIEW_ONLY_NO_LAUNCH_AUTHORIZATION' and proof['launched'] is False
print('review only: no launch authorization')