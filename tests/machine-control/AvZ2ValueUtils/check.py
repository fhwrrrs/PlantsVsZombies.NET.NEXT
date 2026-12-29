"""Self-written value regression and exact original FE utility compile only."""
import hashlib,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(HERE.parent/'AvZ2Audit'))
from audit import read_pinned
from compile_subsets import exact_span,PREAMBLE

def run(fe):
    files=read_pinned(Path(fe)) # check fixed FE commit and source byte hashes
    # Full actual util.h with its own standard includes (no fake declarations).
    original=files['util.h']
    if isinstance(original,str):raise TypeError('expected original bytes')
    extract=exact_span(files,('util.h',10,54))
    assert b'RemoveDuplicates(std::vector<T> vector)' in extract
    with tempfile.TemporaryDirectory(prefix='avz2-value-utils-') as td:
        p=Path(td); exe=p/'values'
        base=['g++','-std=c++20','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include')]
        subprocess.run([*base,str(HERE/'values.cpp'),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
        (p/'util.h').write_bytes(original)
        # Instantiate the actual template with AGrid and int. No utility source
        # is redistributed, no original code is linked or executed. Its own
        # pass-by-value bug is not rewritten or silently repaired.
        src=p/'source.cpp'
        src.write_bytes(b'#include <avz.h>\n#include "util.h"\nvoid verify(){ std::vector<AGrid> a{{1,2},{1,2}}; RemoveDuplicates(a); std::vector<int> b{1,1}; RemoveDuplicates(b); auto c=MergeVectors<AGrid>(a,a); auto d=MergeVectors<int>(b,b); (void)c; (void)d; (void)HasIntersection({1.f,2.f},{2.f,3.f}); }\n')
        subprocess.run([*base,'-fsyntax-only',str(src)],check=True)
        print('PASS self-written native C++20 AGrid equality/order/hash and ARangeIn membership; original FE util.h complete syntax-only, both templates instantiated.')
        print('original util.h SHA256',hashlib.sha256(original).hexdigest(),'original full three helper span SHA256',hashlib.sha256(extract).hexdigest())
        # The actual complete GridHitCD helper uses ARangeIn alongside native
        # data/animation APIs. Preserve expected dependency errors, don't fake them.
        raw=exact_span(files,('avz_more.h',211,226))
        assert b'inline int GridHitCD' in raw and b'ARangeIn' in raw
        src.write_bytes(PREAMBLE+b'\nnamespace cresc {\n'+raw+b'\n}\n')
        failure=subprocess.run([*base,'-fsyntax-only',str(src)],capture_output=True,text=True)
        print('original GridHitCD complete span SHA256',hashlib.sha256(raw).hexdigest(),'compile exit',failure.returncode)
        assert failure.returncode!=0,'unexpected full helper success; revisit scope evidence'
        assert 'ARangeIn' not in '\n'.join(l for l in failure.stderr.splitlines() if 'error:' in l),failure.stderr
        print('\n'.join(l for l in failure.stderr.splitlines() if 'error:' in l))
        print('SDK header SHA256',hashlib.sha256((SDK/'include/avz.h').read_bytes()).hexdigest())
if __name__=='__main__':run(sys.argv[1])
