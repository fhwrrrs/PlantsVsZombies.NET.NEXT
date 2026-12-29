import pathlib,tempfile,subprocess,os
root=pathlib.Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
with tempfile.TemporaryDirectory(prefix='avz32-file-unit-') as tmp:
 tmp=pathlib.Path(tmp)
 for std in ('c++20','c++23'):
  exe=tmp/std
  subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk/'include'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  env=dict(os.environ);env.pop('PVZ_AVZ2_LOG_DIR',None)
  subprocess.run([str(exe),'disabled'],env=env,cwd=tmp,check=True);assert not (tmp/'timer.txt').exists()
  for mode in ('safe','count','budget'):
   d=tmp/(std+mode);d.mkdir();outside=tmp/(std+'outside');outside.write_text('UNCHANGED')
   if mode=='safe':(d/'link.txt').symlink_to(outside)
   env=dict(os.environ,PVZ_AVZ2_LOG_DIR=str(d))
   r=subprocess.run([str(exe),mode],env=env,cwd=tmp,text=True,capture_output=True,check=True)
   assert outside.read_text()=='UNCHANGED' and not (tmp/'outside.txt').exists()
   if mode=='safe':
    assert (d/'timer.txt').read_text()=='NEXT [INFO] wave 2, grid (3, 4)\nNEXT [INFO] 2026/12/27 03:25\nNEXT [ERROR] bad 42\nNEXT [ERROR] newline?terminal?\n'
    assert 'NEXT [INFO] console unchanged' in r.stderr
    assert len(list(d.iterdir()))==2
   if mode=='count':assert len(list(d.iterdir()))==8 and not (d/'extra.log').exists()
   if mode=='budget':
    files=list(d.iterdir());size=sum(p.stat().st_size for p in files);lines=sum(len(p.read_text().splitlines()) for p in files)
    assert size<=256*1024 and lines<=1024 and len(files)==2,(size,lines)
    print(std,'bounded file logs',size,'bytes',lines,'lines',flush=True)
  print('PASS',std,'default denial safe path/exclusive symlink/level console/file count/budget',flush=True)
