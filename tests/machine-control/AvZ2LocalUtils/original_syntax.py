"""Compile unchanged, bounded FE source functions using declarations only.
Never executes/links external source; original source bytes are not distributed.
"""
import hashlib,pathlib,subprocess,tempfile,sys
here=pathlib.Path(__file__).resolve().parent;root=here.parents[2];sdk=root/'tools/avz-next/v2rt/include'
def checked(path,want):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=want:raise ValueError("not audited FE original: "+str(path))
    return data.splitlines(keepends=True)
def main(ref):
    ref=pathlib.Path(ref)
    processor=checked(ref/'processor.h','b9a2c65bb62f2fb5d2bb3a88ab1718e6da7ec4ed48cac83ed2775abe8cf18267')
    main=checked(ref/'main.cpp','e55757867e577bd2a78423199ec6e440b3e24f2e98e42ebeb9b96f0a5c92add8')
    snippets=[(131,143),(162,172),(175,185),(280,304),(608,635)]
    prefix=b'''#include <avz.h>
#include <unordered_map>
enum class PlaceType{ALL,UP,DOWN};
enum class Level{Slow,Variable,White,Fast,TopSpeed};
extern AGrid NuclearGrid,copyNuclearGrid,jalapenoGrid,cherryGrid;
extern std::array<float,6> minGigaX;
extern const std::unordered_map<int,int> CrashTime;
namespace cresc {bool Plantable(int,int,int);}
struct Judge {static bool IsGridUsable(AGrid,int=0);};
class SyntaxOnlyProcessor {
    std::vector<AGrid> _dangerGridVec,_CraterList;
    bool _IsFodderSafe(int,int,int=100);
    void _UpdateCherryGrid(PlaceType);
    void _GetJalapenoGrid(int);
    void _GetCopyNuclearGrid();
    void _SafeCard(APlantType,AGrid,int=100);
public:
'''
    # All unsupported collaborators are declarations only: no injected memory,
    # no fake value returns, no private game access, no executable output.
    source=prefix+b''.join(b''.join(processor[a-1:b]) for a,b in snippets)+b'\n};\n'+b''.join(main[174:196])
    with tempfile.TemporaryDirectory(prefix='fe-utils-syntax-') as d:
        file=pathlib.Path(d)/'source.cpp';file.write_bytes(source)
        subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk),'-fsyntax-only',str(file)],check=True)
    print('PASS exact FE processor.h five unchanged functions + main.cpp logger/AOperation dispatch map; syntax only, no execution')
if __name__=='__main__':main(sys.argv[1])
