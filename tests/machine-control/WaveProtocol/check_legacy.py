"""Optional reproducible source-compatibility check. Read ONLY two pinned source blobs; never run the compiled programs."""
import argparse
import hashlib
import pathlib
import subprocess
import tempfile
import zipfile

FILES={
    "classic12.cpp":"d7ef2a7781b09519881c7bbe5ca19a77b2ea724ff674a1b5edf653c4f80ac57e",
    "PD+ICE2+PSD=1.cpp":"31145ad5c6a11beee67821d94716c44e95158b8afc3f3494fe6ca202d8d5cfa4",
}
def main():
    arg=argparse.ArgumentParser();arg.add_argument("archive",type=pathlib.Path);arg.add_argument("--cxx",default="c++");opts=arg.parse_args()
    sdk=pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next"
    if opts.archive.stat().st_size>1024*1024: raise ValueError("unexpected input archive")
    seen=set()
    with zipfile.ZipFile(opts.archive) as z,tempfile.TemporaryDirectory() as out:
        for info in z.infolist():
            name=pathlib.PurePosixPath(info.filename.replace(chr(92),"/")).name
            if name not in FILES: continue
            if name in seen or info.file_size>16*1024: raise ValueError("unexpected source entry")
            data=z.read(info)
            digest=hashlib.sha256(data).hexdigest()
            if digest!=FILES[name]: raise ValueError("unexpected source digest: "+name)
            prefix=[opts.cxx,"-std=c++17","-Wall","-Wextra","-Werror","-I"+str(sdk/"include")]
            obj=pathlib.Path(out)/"check.o"
            subprocess.run([*prefix,"-c","-x","c++","-","-o",str(obj)],input=data,check=True)
            subprocess.run([*prefix,str(sdk/"entry.cpp"),str(obj),"-o",str(pathlib.Path(out)/"linked")],check=True)
            print(f"{name}: unchanged source ({digest}), compiled and linked; NOT executed")
            seen.add(name)
    if seen!=set(FILES): raise ValueError("missing expected sources")
if __name__=="__main__":main()
