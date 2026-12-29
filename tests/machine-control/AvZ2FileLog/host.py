"""No-game host boundary checks for explicit file logging."""
import importlib.util,os,pathlib,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('file_host_test',ROOT/'tools/avz-next/v2rt/host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
class Game:
 def __init__(self):self.calls=[]
 def ask(self,*p,timeout):
  self.calls.append(p)
  if p==('capabilities',):return dict(ok=True,capabilities=['frame.visible.delta','runtime.now'])
  raise AssertionError(p)
with tempfile.TemporaryDirectory(prefix='avz32-host-file-') as t:
 t=pathlib.Path(t);trap=t/'trap';trap.mkdir();dest=t/'approved';dest.mkdir()
 os.environ['PVZ_AVZ2_LOG_DIR']=str(trap)
 exe=t/'worker';exe.write_text('#!/usr/bin/env python3\nimport os\nprint("ENV PRESENT" if "PVZ_AVZ2_LOG_DIR" in os.environ else "ENV STRIPPED",flush=True)\n');exe.chmod(0o700)
 w=h.Worker(exe)
 try:assert w.line(time.monotonic()+5)=='ENV STRIPPED'
 finally:w.close()
 exe.write_text('#!/usr/bin/env python3\nprint("READY 1",flush=True)\nprint("END",flush=True)\n')
 g=Game()
 try:h.run_live(g,exe,timeout=10,file_log_root=dest)
 except RuntimeError as e:assert 'file logger unavailable' in str(e),e
 else:raise AssertionError('missing profile accepted')
 assert g.calls==[('capabilities',)] and len(list(dest.iterdir()))==1 and not list(next(dest.iterdir()).iterdir())
 g=Game()
 try:h.run_live(g,exe,timeout=10,file_log_root=t/'nonexistent')
 except FileNotFoundError:pass
 else:raise AssertionError('nonexistent root accepted')
 assert g.calls==[('capabilities',)] and not list(trap.iterdir())
 print('PASS host inherited env stripped; missing profile before any game actions; nonexistent root refused')
