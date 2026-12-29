"""Exact original AvZ 241030-era call-site syntax proof; never link/run them."""
import hashlib,json,pathlib,re,subprocess,sys,tempfile,zipfile
PIN='b964abcc83fffcaa55334a3253abb6781b02772f';PREFIX=f'AsmVsZombies-{PIN}/'
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt/include'
D={
 'tutorial/scripts/4th_anniversary_celebration/alterit__fe_97_no_cob/alterit__fe_97_no_cob.cpp':('a30e03a8fd32150aad6fb4787c713769f618868228a0636f2320f8d021f6e516',[(320,320)]),
 'tutorial/scripts/4th_anniversary_celebration/pokey8__fe_10/pokey8__fe_10.cpp':('4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1',[(75,75)]),
 'tutorial/scripts/jing_dian_2/jing_dian_2.cpp':('2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2',[(507,507),(530,530),(534,534),(540,540)]),
 'tutorial/scripts/jing_dian_4/jing_dian_4.cpp':('457b3babbd0d986830b57a26403954fdee885779eacf09c69538a3a24bc33dea',[(110,110),(112,115),(117,120)]),
 'tutorial/scripts/tian_tai_10/tian_tai_10.cpp':('e1c2da0e7f3a233bdc3e01acdc4118d77b34f9c60ab982075df75912b2c3b126',[(58,58),(71,71)]),
}
def sha(x):return hashlib.sha256(x).hexdigest()
def main(archive):
    p=pathlib.Path(archive);assert p.stat().st_size<32*1024*1024
    parts=[];report=[]
    with zipfile.ZipFile(p) as z:
        for name,(digest,spans) in D.items():
            info=z.getinfo(PREFIX+name);assert info.file_size<32768
            original=z.read(info);assert sha(original)==digest
            source=original.splitlines(keepends=True)
            for first,last in spans:
                exact=b''.join(source[first-1:last]);assert exact.strip().startswith(b'ACard(') and exact.strip().endswith(b');')
                parts.append(exact);report.append(dict(file=name,lines=[first,last],sourceSha256=digest,spanSha256=sha(exact)))
    unit=b'#include <avz.h>\nvoid CheckExactCallSites(){\n'+b'\n'.join(parts)+b'\n}\n'
    with tempfile.TemporaryDirectory(prefix='avz-original-card-syntax-') as tmp:
        path=pathlib.Path(tmp)/'probe.cpp';path.write_bytes(unit)
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-pedantic-errors','-fsyntax-only','-I'+str(SDK),str(path)],check=True,timeout=60)
    print(json.dumps(dict(pin=PIN,sdkSha256=sha((SDK/'avz.h').read_bytes()),scope='11 complete original call statements, no whole function or external execution',passed=len(parts),samples=report),ensure_ascii=False,indent=2))
if __name__=='__main__':main(sys.argv[1])
