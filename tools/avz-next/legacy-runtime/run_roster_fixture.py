import os
from pathlib import Path
import subprocess,tempfile,json
D=Path(__file__).resolve().parent;SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk56/tools/avz-next/v2rt')))
rows=[]
for std in ('c++20','c++23'):
 for preserve in (0,1):
  with tempfile.TemporaryDirectory(dir=D,prefix='self-roster-') as t:
   p=Path(t)/'self'
   subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-DPVZNEXT_LEGACY_EXACT_ROSTER_PORT',f'-DPVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES={preserve}','-I'+str(D),'-I'+str(SDK/'include'),str(D/'roster_fixture.cpp'),'-o',str(p)],check=True)
   r=subprocess.run([str(p)],text=True,capture_output=True,timeout=5)
   assert r.returncode==0,r.stderr
   rows.append({'standard':std,'preserve_flag_bungees':bool(preserve),'status':'PASS'})
   print(std,preserve,'exact declaration variant and order, unknown name/absent opt-in rejected',flush=True)
(D/'roster-fixture-evidence.json').write_text(json.dumps({'tests':rows,'scope':'synthetic SDK declaration unit, not gameplay'},indent=2))
