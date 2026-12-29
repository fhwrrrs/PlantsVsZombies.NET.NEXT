"""Compile-only compatibility inventory of the reviewed pinned official tutorials.
No external binary execution, no copied source in repo or deliverables.
"""
import hashlib,json,pathlib,re,subprocess,sys,tempfile,zipfile,concurrent.futures
ROOT=pathlib.Path(__file__).resolve().parents[3]
PIN='AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f/tutorial/scripts/'
ALLOW={'avz.h','iomanip','unordered_map','vector','cstdlib','algorithm','array','dsl/shorthand.h','mod/mod.h','SetZombiesPlus/main.h',
       'GetZombieAbscissa.h','PlantOperator.h','TickPlanterPlus.h','judge.h','processor.h'}
z=zipfile.ZipFile(sys.argv[1]);sources={n[len(PIN):]:z.read(n) for n in z.namelist() if n.startswith(PIN) and n.endswith(('.cpp','.h','.hpp'))}
assert len([n for n in sources if n.endswith('.cpp')])==14
for n,data in sources.items():
 for include in re.findall(rb'(?m)^\s*#\s*include\s*[<"]([^>"]+)[>"]',data):
  assert include.decode() in ALLOW,(n,include)
 # The fixed source is parsed by the compiler only. Never run even if linked.
def one(name):
 folder=pathlib.PurePosixPath(name).parent
 with tempfile.TemporaryDirectory(prefix='avz20-official-audit-') as t:
  t=pathlib.Path(t)
  for n,data in sources.items():
   if pathlib.PurePosixPath(n).parent==folder:
    (t/pathlib.PurePosixPath(n).name).write_bytes(data)
  data=sources[name]
  version=1 if re.search(rb'\bvoid\s+Script\s*\(',data) else 2
  sdk=ROOT/'tools/avz-next'/('include' if version==1 else 'v2rt/include')
  r=subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-I'+str(sdk),'-fsyntax-only',str(t/pathlib.PurePosixPath(name).name)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  errors=[re.sub(re.escape(str(t))+r'/','',l) for l in r.stdout.splitlines() if 'error:' in l]
  warnings=sum('warning:' in l for l in r.stdout.splitlines())
  return dict(script=name,sha256=hashlib.sha256(data).hexdigest(),sdk=version,status=r.returncode,errors=errors,warnings=warnings)
names=sorted(n for n in sources if n.endswith('.cpp'))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(one,names))
for x in results:
 print('OK' if x['status']==0 else 'BLOCKED',x['script'],'SDK',x['sdk'],'warnings',x['warnings'],'errors',len(x['errors']))
 for line in x['errors'][:8]:print(' ',line)
print('SUMMARY',len(results),'syntax passed',sum(x['status']==0 for x in results),'blocked',sum(x['status']!=0 for x in results))
pathlib.Path(sys.argv[2]).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
