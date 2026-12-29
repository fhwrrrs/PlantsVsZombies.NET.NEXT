"""User-provided exact legacy C++17 source files: strict link only, never run."""
import pathlib,zipfile,tempfile,subprocess,sys,hashlib,json
ROOT=pathlib.Path(__file__).resolve().parents[3];sdk=ROOT/'tools/avz-next'
rows=[]
with zipfile.ZipFile(sys.argv[1]) as z:
 for name in z.namelist():
  file=pathlib.PurePosixPath(name).name
  assert file in ('classic12.cpp','PD+ICE2+PSD=1.cpp')
  data=z.read(name)
  with tempfile.TemporaryDirectory(prefix='avz34-user-link-') as t:
   t=pathlib.Path(t);src=t/file;src.write_bytes(data)
   r=subprocess.run(['g++','-std=c++17','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(src),'-o',str(t/'linked-not-executed')],text=True,capture_output=True)
   row=dict(script=file,sha256=hashlib.sha256(data).hexdigest(),linked=r.returncode==0,executed=False,diagnostics=r.stderr.replace(str(t),'<temporary>'));rows.append(row);print(file,'strict C++17 link',row['linked'],flush=True)
assert len(rows)==2
pathlib.Path(sys.argv[2]).write_text(json.dumps(rows,indent=2))
