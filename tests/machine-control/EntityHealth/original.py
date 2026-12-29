"""Extract only statically reviewed original read-only statements, never copy original
project into NEXT or execute full external scripts. Pin original AvZ 241030 archive
identity and source span digests. Generated translation units stay in temporary QA.
"""
from pathlib import Path
import sys,zipfile,hashlib,tempfile,subprocess
HERE=Path(__file__).resolve().parent;SDK=HERE.parents[2]/"tools/avz-next/v2rt"
PIN=b"b964abcc83fffcaa55334a3253abb6781b02772f"
def extract(archive):
    with zipfile.ZipFile(archive) as z:
        assert z.comment==PIN,("unreviewed source pin",z.comment)
        root="AsmVsZombies-"+PIN.decode()+"/tutorial/scripts/"
        h=z.read(root+"4th_anniversary_celebration/h2o__pe_3c8p/h2o__pe_3c8p.cpp")
        j=z.read(root+"jing_dian_2/jing_dian_2.cpp")
        assert hashlib.sha256(h).hexdigest()=="2a8e239bf363b4725682f94e4c192693f9bbaccfa2919edb0a223826845a92e7"
        assert hashlib.sha256(j).hexdigest()=="2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2"
        h=h.splitlines(keepends=True); j=j.splitlines(keepends=True)
    # Entire exact data-only aggregation statement group, including declarations.
    hp=b"".join(h[220:240])
    # Exact original lambda, not the unrelated Run() function (contains unsupported operations).
    line=h[488]
    predicate=line[line.index(b"[](APlant* p)"):line.index(b" })")+2]
    # Read-only full classification helper from tutorial; declarations supply only its
    # input collection, not a game pointer alias. Compile it but do not invoke with
    # retained game-object pointers.
    end=next(i for i in range(266,len(j)) if j[i].strip()==b"}")
    football=b"".join(j[230:end+1])
    for n,data in (("h2o HP aggregation",hp),("h2o full health cob predicate",predicate),("jing_dian_2 football classification helper",football)):
        print(n,hashlib.sha256(data).hexdigest(),len(data),flush=True)
    return hp,predicate,football

def data_header(archive,output):
    hp,pred,_=extract(archive)
    # The bounded original excerpts are arithmetic/classification only: no
    # mutation, native pointers beyond this frame, paths, I/O or new code.
    output.write_bytes(b"#pragma once\n#include <avz.h>\n#include <array>\n"
        b"inline std::array<int,6> OriginalH2OHealth(){\n"+hp+
        b"return {zombies_num_in_the_row_2,zombies_num_in_the_row_3,zombies_num_in_the_row_5,zombies_hp_in_the_row_2,zombies_hp_in_the_row_3,zombies_hp_in_the_row_5};\n}\n"
        b"inline auto OriginalFullCob="+pred+b";\n")
def main(archive):
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);data_header(archive,d/"health_excerpt.h")
        _,_,football=extract(archive)
        # Source syntax is verified under its real signature with full body,
        # actual new OneHp method, and original typed input list declaration.
        src=d/"source.cpp";src.write_bytes(b'#include "health_excerpt.h"\nextern std::vector<AZombie*> footList;\n'+football+b'\n')
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),"-fsyntax-only",str(src)],check=True)
        print("PASS original exact health aggregation block, full-health cob lambda, complete football threat helper syntax; no original full script execution")
if __name__=="__main__":main(sys.argv[1])
