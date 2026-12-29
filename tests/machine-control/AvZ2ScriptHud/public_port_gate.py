"""Diagnostic-only explicit local migration of a pinned original script.
Original copyrighted source stays in a disposable temp directory. It is never
copied into this repository, distributed, executed or used as library code.
Only the version guard and one private animation read method are replaced.
"""
import hashlib,pathlib,re,subprocess,sys,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
HASH={
 'judge.h':'63b5573cc8322f08aeb7336eb08f2f0e53f9e68d589b802711aa9f0074b344be',
 'liang_yi.cpp':'96e176c2d6a545a4c41d1784e421dc3e90f3e9509758ee5cf3f8e2cfc7aeccd4',
 'processor.h':'bdaa0a529ae029401526c4baae232fafb259c9428c82911158f6d64c0cb1eec3'
}
with tempfile.TemporaryDirectory(prefix='avz19-explicit-public-port-') as d,zipfile.ZipFile(sys.argv[1]) as z:
 d=pathlib.Path(d)
 for name,h in HASH.items():
  n=next(x for x in z.namelist() if x.endswith('/liang_yi/'+name))
  original=z.read(n);assert hashlib.sha256(original).hexdigest()==h
  data=original.decode('utf-8')
  if name=='liang_yi.cpp':
   data,count=re.subn(r'(?m)^#if __AVZ_VERSION__ < 230501\r?\n#error [^\r\n]*\r?\n#endif\r?\n','// Explicit experimental NEXT port, not original version identity.\n',data);assert count==1
  if name=='judge.h':
   i=data.index('static float HammerRate(AZombie* zombie)')
   opening=data.index('{',i);depth=1;j=opening+1
   while depth:
    c=data[j];depth+=(c=='{')-(c=='}');j+=1
   data=data[:opening]+'{ return zombie->AnimationPtr()->CirculationRate() - HAMMER_CIRCULATION_RATE; }'+data[j:]
  (d/name).write_text(data,encoding='utf-8')
  print('pinned input:',name,h,'modified only explicit port gate or private read' if name!='processor.h' else 'unchanged')
 sdk=ROOT/'tools/avz-next/v2rt'
 r=subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-Wno-error=sign-compare','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(d/'liang_yi.cpp'),'-o',str(d/'compile-only')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 for line in r.stdout.splitlines():
  if 'warning:' in line or 'error:' in line:print(line)
 assert r.returncode==0,r.returncode
 print('PASS explicit migrated full third-party source compiles and links; NOT executed, no victory claim')
