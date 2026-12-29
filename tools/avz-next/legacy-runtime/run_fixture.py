import os
from pathlib import Path
import subprocess,tempfile,json
D=Path(__file__).resolve().parent
SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk56/tools/avz-next/v2rt')))
wire=(D/'fixture-wire.txt').read_text()
expected='READY 1\nEND\nOP 1 card 1 3 2\nEND\nOP 2 card 1 3 3\nEND\nEND\nOP 3 shovel 3 1\nOP 4 card 1 4 1\nEND\nOP 5 card 1 4 2\nEND\nDONE\n'
out={}
for std in ['c++20','c++23']:
 with tempfile.TemporaryDirectory(dir=D,prefix='self-fixture-') as t:
  exe=Path(t)/'fixture'
  subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(D),'-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'fixture.cpp'),'-o',str(exe)],check=True)
  run=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,timeout=10)
  assert run.returncode==0 and run.stdout==expected,repr((run.returncode,run.stdout,run.stderr))
  bad=subprocess.run([str(exe)],input=wire[:wire.rindex('FRAME 9 104')],text=True,capture_output=True,timeout=10)
  assert bad.returncode!=0 and 'DONE' not in bad.stdout and 'before real operation acknowledgements' in bad.stderr,bad.stderr
  out[std]={'valid':{'return':run.returncode,'stdout':run.stdout,'stderr':run.stderr},'missing_ack':{'return':bad.returncode,'stdout':bad.stdout,'stderr':bad.stderr},'scope':'self-authored synthetic protocol, not real game'}
  print(std,'valid+missing-ACK PASS',flush=True)
(D/'self-fixture-evidence.json').write_text(json.dumps(out,indent=2))
