"""Strict wire checks and exact original source fragment audit; no GPL source bundled."""
import os,pathlib,subprocess,tempfile,zipfile,hashlib,sys,re
ROOT=pathlib.Path(__file__).resolve().parents[3]; SDK=ROOT/'tools/avz-next/v2rt'
def build(src,out):
 subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I',str(SDK/'include'),str(SDK/'entry.cpp'),str(src),'-o',str(out)],check=True)
def frame(t,ready,remaining,acks=()):
 return '\n'.join([f'FRAME 2 {t} 1 10 -1 1500 6 2 0 0 2 0 {len(acks)}','P 11 47 1 3 300 0','P 12 47 5 3 300 0',*[f'R {i} {res} {at}' for i,res,at in acks],'COBS 2',f'CB 11 {ready[0]}',f'CB 12 {ready[1]}','COBCD 2',f'CC 11 {remaining[0]}',f'CC 12 {remaining[1]}','END'])+'\n'
def main(pin):
 env=dict(os.environ,PVZ_AVZ2_COBS='1',PVZ_AVZ2_COB_CD='1')
 with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(pin) as z:
  t=pathlib.Path(td);p=t/'wire.cpp';e=t/'wire'
  p.write_text('''#include "avz.h"
#include <cassert>
void AScript(){
    aCobManager.SetList({{5,3},{1,3}});
    aCobManager.SetSequentialMode(ACobManager::PRIORITY);
    AConnect([]{return AGetMainObject()->GameClock()==20;},[]{
        auto a=AGetPlantPtr(1,3,ACOB_CANNON);
        assert(AGetCobRecoverTime(a)==100&&AGetCobRecoverTime(AGetPlantIndex(1,3,ACOB_CANNON))==100);
        assert(AGetCobRecoverTime(-1)==INT_MIN);
        assert(aCobManager.GetRecoverList().front().ptr==a);
        assert(aCobManager.GetRecoverPtr()==a);
        assert(aCobManager.RecoverFire(2,9)==1);
        auto l=aCobManager.GetRecoverList();
        assert(l[0].recoverTime==-1&&l[0].ptr==nullptr);
        assert(aCobManager.RecoverFire(5,9)==0);
    });
    AConnect([]{return AGetMainObject()->GameClock()==22;},[]{
        auto l=aCobManager.GetRecoverList();
        assert(l[0].recoverTime==-1);
        assert(aCobManager.GetRecoverPtr()==nullptr);
        assert(aCobManager.RecoverFire(4,9)==-1);
        AvZNext::RequestStop();
    });
}
''')
  build(p,e)
  r=subprocess.run([str(e)],input=frame(20,(0,0),(100,200))+frame(22,(0,0),(198,-1),[(1,'fired',21),(2,'fired',21)]),env=env,text=True,capture_output=True)
  assert r.returncode==0 and [x for x in r.stdout.splitlines() if x.startswith('OP ')]==['OP 1 rawrecover 1 3 2 900 11','OP 2 rawrecover 5 3 5 900 12'],(r.returncode,r.stdout,r.stderr)
  print('PASS C++23 sorted cooldown, original pointer and snapshot index, earliest despite priority reverse list, lock, unknown ambiguity')
  for bad in [frame(20,(1,0),(100,200)),frame(20,(0,0),(100,200)).replace('CC 12 200','CC 11 200'),frame(20,(0,0),(100,200)).replace('CC 12 200','CC 99 200')]:
   r=subprocess.run([str(e)],input=bad,env=env,text=True,capture_output=True)
   assert r.returncode!=0,(r.stdout,r.stderr)
  print('PASS malformed identity and inconsistent readiness/cooldown rejected')
  n=next(x for x in z.namelist() if x.endswith('/tutorial/17cob_manager_5.md'))
  b=z.read(n)
  # Exact official cooldown-list code sample, wrapped only with its logger/context.
  original_block=next(q for q in re.findall(rb'(?ms)^\x60\x60\x60(?:C\+\+|cpp|c\+\+)\s*\n(.*?)^\x60\x60\x60',b) if b'GetRecoverList()' in q)
  # The docs combine separately named examples in one fenced block. Use
  # the complete exact cooldown listing sub-example, not unrelated roof APIs.
  orig=original_block[original_block.index(b'auto lst = aCobManager.GetRecoverList();'):]
  p.write_bytes(b'#include "avz.h"\nALogger<AConsole> logger;\nvoid AScript(){aCobManager.SetList({{5,3},{1,3}}); AConnect([]{return AGetMainObject()->GameClock()==20;},[]{\n'+orig+b'\nAvZNext::RequestStop();});}\n')
  build(p,e)
  r=subprocess.run([str(e)],input=frame(20,(0,0),(100,200)),env=env,text=True,capture_output=True)
  assert r.returncode==0 and 'plant[id=11,row=1,col=3]' in r.stderr and 'plant[id=12,row=5,col=3]' in r.stderr and '100' in r.stderr and '200' in r.stderr,(r.stdout,r.stderr)
  print('PASS exact official cooldown-list sub-example',len(orig),hashlib.sha256(orig).hexdigest(),r.stderr.strip(),flush=True)
if __name__=='__main__':main(sys.argv[1])
