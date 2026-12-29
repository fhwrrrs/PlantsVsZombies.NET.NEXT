"""Original exact FE functions, independent syntax-only verification; never link or execute."""
import hashlib,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
DIGEST={'avz_more.h':'8ae7cb5b72f437cde4c37ddcd4fa7f445d712f77b1abe01d858c8c48dff8e29e','global.h':'03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd','util.h':'851e8778c249a22546c23ac1752f5d34a68ad20dfbf745522c24b3887573c879'}
def main(path):
    p=Path(path);data={n:(p/n).read_bytes() for n in DIGEST}
    assert all(hashlib.sha256(data[n]).hexdigest()==v for n,v in DIGEST.items())
    def lines(n,a,b):return b''.join(data[n].splitlines(keepends=True)[a-1:b])
    base=b'#include <avz.h>\n#include <algorithm>\n#include <cmath>\n#include <utility>\n'
    has=lines('util.h',10,21);coord=lines('avz_more.h',42,50)
    cherry=lines('global.h',138,143);defense=lines('global.h',147,153)
    positive=base+has+b'namespace cresc {\n'+coord+b'}\n'+lines('global.h',17,18)+cherry+lines('global.h',145,153)+lines('global.h',157,157)
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'exact.cpp';f.write_bytes(positive);cmd=['g++','-std=c++23','-pedantic-errors','-fsyntax-only','-I'+str(SDK/'include'),str(f)]
        subprocess.run(cmd,check=True)
        for name,body in [('GetPlantCoord dependency',coord),('HasIntersection dependency',has),('Judge::IsCherryExplode',cherry),('Judge::_GetDefenseRange',defense)]:print('original syntax-only PASS',name,hashlib.sha256(body).hexdigest())
        negative=base+b'namespace cresc {\n'+lines('avz_more.h',12,18)+coord+lines('avz_more.h',55,67)+lines('avz_more.h',85,91)+b'}\n'
        f.write_bytes(negative);r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode!=0 and 'MRef' in r.stderr,r.stderr
        print('original ZombieAZM/JudgeHit remains BLOCKED, no fake raw offset API:',*[x for x in r.stderr.splitlines() if 'error:' in x],sep='\n')
if __name__=='__main__':main(sys.argv[1])
