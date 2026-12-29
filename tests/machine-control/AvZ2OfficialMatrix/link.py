"""Link the actual unmodified, syntax-passing pinned scripts; NEVER execute.
A linked external binary does not establish runtime compatibility."""
import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
PIN='AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f/tutorial/scripts/'
matrix=json.loads(pathlib.Path(sys.argv[2]).read_text());assert len(matrix)==14
with zipfile.ZipFile(sys.argv[1]) as z:
 sources={n[len(PIN):]:z.read(n) for n in z.namelist() if n.startswith(PIN) and n.endswith(('.cpp','.h','.hpp'))}
results=[]
for row in matrix:
 name=row['script'];data=sources[name];assert hashlib.sha256(data).hexdigest()==row['sha256']
 if row['status']!=0:
  results.append(dict(script=name,status='syntax-blocked',linked=False,executed=False));continue
 sdk=ROOT/'tools/avz-next'/('include' if row['sdk']==1 else 'v2rt/include')
 entry=ROOT/'tools/avz-next'/('entry.cpp' if row['sdk']==1 else 'v2rt/entry.cpp')
 folder=pathlib.PurePosixPath(name).parent
 with tempfile.TemporaryDirectory(prefix='avz34-original-link-only-') as t:
  t=pathlib.Path(t)
  for path,contents in sources.items():
   if pathlib.PurePosixPath(path).parent==folder:(t/pathlib.PurePosixPath(path).name).write_bytes(contents)
  exe=t/'linked-not-executed'
  proc=subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk),str(entry),str(t/pathlib.PurePosixPath(name).name),'-o',str(exe)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  linked=proc.returncode==0 and exe.is_file()
  print('LINK-ONLY',name,linked,flush=True)
  results.append(dict(script=name,status='linked' if linked else 'link-rejected',linked=linked,executed=False,diagnostics=proc.stdout.replace(str(t),'<temporary>')))
print('SUMMARY exact pinned original linked',sum(x['linked'] for x in results),'of',len(results),'executed',sum(x['executed']for x in results),flush=True)
pathlib.Path(sys.argv[3]).write_text(json.dumps(results,ensure_ascii=False,indent=2))
