"""Exact reference-only original roof source compile, explicit forbidden roster guard."""
import pathlib,subprocess,tempfile,zipfile,sys,hashlib,os
ROOT=pathlib.Path(__file__).resolve().parents[3]
SDK=ROOT/'tools/avz-next/v2rt'
def main(pin,user_zip):
 with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(pin) as z,zipfile.ZipFile(user_zip) as user:
  t=pathlib.Path(tmp)
  name=next(n for n in z.namelist() if n.endswith('/tian_tai_10.cpp'))
  b=z.read(name);src=t/'roof.cpp';src.write_bytes(b);exe=t/'roof'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I',str(SDK/'include'),str(SDK/'entry.cpp'),str(src),'-o',str(exe)],check=True)
  print('Original complete roof script compiled/linked unchanged',len(b),hashlib.sha256(b).hexdigest(),flush=True)
  r=subprocess.run([str(exe)],capture_output=True,text=True)
  assert r.returncode!=0 and 'ASetZombies cannot modify' in r.stderr,(r.stdout,r.stderr)
  print('PASS exact original roof source gate: refuses prohibited roster force; not executed in game')
  for i,n in enumerate(user.namelist()):
   b=user.read(n);name=n.rsplit('/',1)[-1];s=t/f'source{i}.cpp';s.write_bytes(b);e=t/f'legacy{i}'
   subprocess.run(['g++','-std=c++17','-pedantic-errors','-Wall','-Wextra','-Werror','-I',str(ROOT/'tools/avz-next/include'),str(ROOT/'tools/avz-next/entry.cpp'),str(s),'-o',str(e)],check=True)
   print('PASS user supplied exact full source C++17 compile+link only, NOT executed',name,len(b),hashlib.sha256(b).hexdigest(),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
