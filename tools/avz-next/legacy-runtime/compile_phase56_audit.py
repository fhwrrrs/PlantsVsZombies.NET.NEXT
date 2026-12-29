import os
from pathlib import Path
import subprocess,tempfile,json
from convert_legacy import digest,transform,PINS
D=Path(__file__).resolve().parent
SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk56/tools/avz-next/v2rt')))
outer=Path(os.environ.get('PVZ_LEGACY_SAMPLE_ROOT',str(D.parent/'official-src/script')))
out=[]
for src in sorted(outer.glob('*/*.cpp')):
 raw=src.read_bytes();v,blocked=PINS[digest(raw)]
 changed,edits=transform(raw,v)
 row={"source":str(src.relative_to(outer)),"sha256":digest(raw),"converted_sha256":digest(changed),"semantic_blockers":blocked,"executed":False,"edits":edits,"runs":[]}
 with tempfile.TemporaryDirectory(dir=D,prefix='compile-only-') as tmp:
  p=Path(tmp)/src.name;p.write_bytes(changed)
  for std in ['c++20','c++23']:
   cmd=['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-DPVZNEXT_LEGACY_EXACT_ROSTER_PORT','-DPVZNEXT_LEGACY_FIGHT_CLOSE_PORT','-I'+str(D),'-I'+str(SDK/'include')]
   res=subprocess.run([*cmd,'-fsyntax-only',str(p)],text=True,capture_output=True)
   run={"standard":std,"syntax":res.returncode,"diagnostics":[s.replace(str(p),src.name) for s in res.stderr.splitlines() if "error:" in s],"link":"NOT_ATTEMPTED"}
   if res.returncode==0:
    res=subprocess.run([*cmd,str(p),str(SDK/'entry.cpp'),'-o',str(Path(tmp)/'never-run')],text=True,capture_output=True)
    run.update(link='PASS' if res.returncode==0 else 'BLOCKED',link_diagnostics=[s.replace(str(p),src.name) for s in res.stderr.splitlines() if "error:" in s])
   row['runs'].append(run)
 out.append(row)
 print(v,[(r['standard'],r['syntax'],r['link'],len(r['diagnostics'])) for r in row['runs']],flush=True)
(D/'compile-audit-phase56.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
