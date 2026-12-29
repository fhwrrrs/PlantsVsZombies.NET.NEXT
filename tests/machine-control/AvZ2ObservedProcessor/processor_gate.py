"""Compile exact read-only public methods from the reviewed MIT FE source.
No third-party source copied into the repository, no external binary execution.
Dependencies here are limited public observation API shims; not full Processor.
"""
import hashlib,pathlib,sys,tempfile,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[3]
EXPECTED='b9a2c65bb62f2fb5d2bb3a88ab1718e6da7ec4ed48cac83ed2775abe8cf18267'
source=pathlib.Path(sys.argv[1]).read_bytes();assert hashlib.sha256(source).hexdigest()==EXPECTED
def method(signature):
 start=source.index(signature);first=source.index(b'{',start);depth=1;i=first+1
 while depth:
  c=source[i:i+1];depth+=c==b'{';depth-=c==b'}';i+=1
 return source[start:i]
methods=[method(x) for x in (b'Level GetLevelType()',b'int GetHpMaxRow(',b'int __GetGigaHp(')]
pre=b'''#include <avz.h>
namespace cresc {
bool TypeExist(int t){return AGetZombieTypeList()[t];}
bool TypeOr(std::initializer_list<int> types){for(int t:types)if(TypeExist(t))return true;return false;}
}
enum class Level {Slow,Variable,White,Fast,TopSpeed};
class Processor {
 Level _levelType{};std::vector<AGrid> temporaryPumpkin;std::vector<AZombie*> _gigaVec;
public:
'''
with tempfile.TemporaryDirectory(prefix='avz15-processor-gate-') as t:
 p=pathlib.Path(t)/'gate.cpp';p.write_bytes(pre+b'\n'.join(methods)+b'\n};\n')
 subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(ROOT/'tools/avz-next/v2rt/include'),'-fsyntax-only',str(p)],check=True)
 for name,body in zip(('GetLevelType','GetHpMaxRow','__GetGigaHp'),methods):print('PASS exact public-only original method syntax (not executable)',name,len(body),hashlib.sha256(body).hexdigest())
