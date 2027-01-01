"""Build actual SDK tests in a fresh scratch directory and run offline fixtures."""
from pathlib import Path
import argparse,os,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];INC=ROOT/'tools/avz-next/v2rt/include'
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('scratch',type=Path)
    ap.add_argument('--cxx',default='cl' if os.name=='nt' else 'g++');x=ap.parse_args()
    out=x.scratch.resolve();out.mkdir(exist_ok=False)
    cl=shutil.which(x.cxx) or x.cxx
    for name,macros in [('delayed-test',('PVZ_NEXT_STRICT_AUTHOR_ASH','PVZ_NEXT_STRICT_AUTHOR_PLANTS','PVZ_NEXT_STRICT_AUTHOR_SLOT_PROVENANCE')),
                        ('clock-worker',('PVZ_NEXT_STRICT_AUTHOR_ASH','PVZ_NEXT_STRICT_AUTHOR_PLANTS')),('diag-test',()),('sdk-performance',('PVZ_NEXT_STRICT_AUTHOR_PERFORMANCE',))]:
      exe=out/(name+('.exe' if os.name=='nt' else ''))
      if Path(cl).stem.lower()=='cl':
        args=[cl,'/nologo','/std:c++latest','/permissive-','/EHsc','/utf-8','/W4','/WX','/D_CRT_SECURE_NO_WARNINGS',*('/D'+m for m in macros),'/I'+str(INC),'/I'+str(ROOT/'tools/avz-next/v2rt/temporal-port'),str(HERE/(name+'.cpp')),'/Fe'+str(exe)]
      else:
        args=[cl,'-std=c++23','-Wall','-Wextra','-Werror',*('-D'+m for m in macros),'-I'+str(INC),'-I'+str(ROOT/'tools/avz-next/v2rt/temporal-port'),str(HERE/(name+'.cpp')),'-o',str(exe)]
      subprocess.run(args,cwd=out,check=True)
    for name in ('verify-delayed72.py','verify-clock.py','verify-worker-diagnostics.py','verify_performance_sdk.py','verify_performance_host.py','verify_slots.py','verify_zombies.py','verify_import.py'):
      subprocess.run([sys.executable,'-IB',str(HERE/name),str(out)],check=True)
if __name__=='__main__':main()