from pathlib import Path
import tempfile,subprocess,json,os
from temporal_convert import transform,sha
D=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('PVZ_TEMPORAL_SOURCE',str(D.parent.parent/'temporal-src')))
SDK=Path(os.environ.get('PVZ_TEMPORAL_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk62/tools/avz-next/v2rt')))
files,result=transform(SOURCE)
compiler=os.environ.get('CXX','g++')
rows=[]
with tempfile.TemporaryDirectory(dir=D,prefix='full-port-compile-') as t:
 p=Path(t)
 for f,b in files.items():(p/f).write_bytes(b)
 for std in ('c++20','c++23'):
  for mode in ('default','DEMO','TEST'):
   args=[compiler,'-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(p),'-I'+str(SDK/'include')]
   if mode!='default':args+=['-D'+mode]
   q=subprocess.run([*args,'-fsyntax-only',str(p/'main.cpp')],text=True,capture_output=True)
   row={'standard':std,'mode':mode,'syntax':q.returncode,'diagnostics':[s.replace(str(p),'TEMP') for s in q.stderr.splitlines() if 'error:' in s],'link':'NOT_ATTEMPTED','executed':False}
   if q.returncode==0 and mode!='TEST':
    q=subprocess.run([*args,str(p/'main.cpp'),str(SDK/'entry.cpp'),'-o',str(p/'never-run')],text=True,capture_output=True)
    row['link']='PASS' if q.returncode==0 else 'BLOCKED'
    row['link_errors']=[s.replace(str(p),'TEMP') for s in q.stderr.splitlines() if 'error:' in s]
   rows.append(row);print(std,mode,row['syntax'],row['link'],row['diagnostics'][:4],flush=True)
result['runs']=rows;result['historical_sdk_commit']='ca1995bfb04a7002effdf83301a6539f4de1a9d6';result['sdk_header_sha']=sha((SDK/'include/avz.h').read_bytes());result['sdk_entry_sha']=sha((SDK/'entry.cpp').read_bytes())
expected={(std,mode) for std in ('c++20','c++23') for mode in ('default','DEMO','TEST')}
passed=({(r['standard'],r['mode']) for r in rows}==expected and len(rows)==len(expected) and all(
    (r['syntax']==0 and r['link']=='PASS') if r['mode']!='TEST' else
    (r['syntax']!=0 and any('Original TEST save-overwrite/SL mode is not supported' in line for line in r['diagnostics']))
    for r in rows))
result['compiler']=compiler
result['matrix_passed']=passed
(D/'full-port-compile-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
if not passed:raise SystemExit(1)
