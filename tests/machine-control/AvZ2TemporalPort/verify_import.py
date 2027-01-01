"""Read-only check that the runtime uses the repository's actual chooser policy."""
from pathlib import Path
import sys,time
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root/'tools/avz-next/v2rt'),str(root/'tools/machine-control')]
import host
class StopAtBoundary(Exception):pass
class ReadOnly:
    def ask(self,*args,**kwargs):raise StopAtBoundary(args)
try:host._native_deck(ReadOnly(),time.monotonic()+5,1,[0,1],1)
except StopAtBoundary:pass
else:raise AssertionError("expected deterministic transport boundary")
policy=sys.modules["_next_avz1_deck_policy"]
assert Path(policy.__file__).resolve()==root/'tools/avz-next/host.py'
print("chooser policy imported from repository; no game or worker started")
