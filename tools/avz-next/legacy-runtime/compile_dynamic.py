from pathlib import Path
import tempfile,json,subprocess,os
from dynamic_convert import dynamic_transform
from convert_legacy import digest
D=Path(__file__).resolve().parent
SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk58/tools/avz-next/v2rt')))
SOURCE=Path(os.environ.get('PVZ_LEGACY_DYNAMIC_SOURCE',str(D.parent.parent/'official-src/script/200915/PEChuanTong4.cpp')))
raw=SOURCE.read_bytes();out,edits,moved=dynamic_transform(raw)
compiler=os.environ.get('CXX','g++')
result={'compiler':compiler,'sdk_header_sha':digest((SDK/'include/avz.h').read_bytes()),'sdk_entry_sha':digest((SDK/'entry.cpp').read_bytes()),'historical_sdk_commit':'a02205b9c4780ecff72a25431b1fe517cceb718c','source_sha256':digest(raw),'source_after_sha256':digest(out),'moved_helper_sha256':moved,'edits':edits,'executed':False,'runs':[]}
with tempfile.TemporaryDirectory(dir=D,prefix='dynamic-compile-only-') as t:
 p=Path(t)/'converted.cpp';p.write_bytes(out)
 for std in ('c++20','c++23'):
  cmd=[compiler,'-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-DPVZNEXT_LEGACY_EXACT_ROSTER_PORT','-DPVZNEXT_LEGACY_FIGHT_CLOSE_PORT','-I'+str(D),'-I'+str(SDK/'include')]
  q=subprocess.run([*cmd,'-fsyntax-only',str(p)],text=True,capture_output=True)
  row={'standard':std,'syntax':q.returncode,'diagnostics':[line.replace(str(p),'converted.cpp') for line in q.stderr.splitlines() if 'error:' in line],'link':'NOT_ATTEMPTED'}
  if q.returncode==0:
   q=subprocess.run([*cmd,str(p),str(SDK/'entry.cpp'),'-o',str(Path(t)/'never-executed')],text=True,capture_output=True)
   row.update(link='PASS' if q.returncode==0 else 'BLOCKED',link_errors=[line.replace(str(p),'converted.cpp') for line in q.stderr.splitlines() if 'error:' in line])
  result['runs'].append(row);print(row,flush=True)
if SOURCE.read_bytes()!=raw:raise RuntimeError("original source bytes changed during compile audit")
passed=(len(result['runs'])==2 and {r['standard'] for r in result['runs']}=={'c++20','c++23'} and all(
    row['syntax']==0 and row['link']=='PASS' for row in result['runs']))
result['matrix_passed']=passed
(D/'dynamic-compile-evidence.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
if not passed:raise SystemExit(1)
