"""Run only original user-provided reference bytes in isolated temporary files; no GPL source bundled."""
import pathlib,os,re,zipfile,subprocess,sys,tempfile,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[3]
SDK=ROOT/'tools/avz-next/v2rt'
def main(pin):
 with zipfile.ZipFile(pin) as z,tempfile.TemporaryDirectory() as temp:
  d=pathlib.Path(temp)
  def read(end):
   return z.read(next(n for n in z.namelist() if n.endswith(end)))
  def exe(name,b,companion=None):
   p=d/(name+'.cpp');p.write_bytes(b);out=d/name;cmd=['g++','-std=c++20','-pedantic-errors','-include','avz.h','-I',str(SDK/'include'),str(SDK/'entry.cpp'),str(p)]
   if companion:
    q=d/(name+'_qa.cpp');q.write_text(companion);cmd.append(str(q))
   subprocess.run(cmd+['-o',str(out)],check=True);print(name,len(b),hashlib.sha256(b).hexdigest(),flush=True);return out
  b=re.findall(rb'(?ms)^\x60\x60\x60(?:C\+\+|cpp|c\+\+)\s*\n(.*?)^\x60\x60\x60',read('/tutorial/07connect_time.md'))[0]
  e=exe('original_tutorial',b,'#include "avz.h"\nAOnBeforeTick(if(AGetMainObject()->GameClock()>1801&&AvZNext::Pending()==0) AvZNext::RequestStop());\n')
  def frame(t,w,anchor,lead,acks=()):
   return '\n'.join([f'FRAME 2 {t} {w} {anchor} {lead} 1500 6 2 0 0 2 0 {len(acks)}','P 11 47 1 3 300 0','P 12 47 5 3 300 0',*[f'R {i} {res} {at}' for i,res,at in acks],'COBS 2','CB 11 1','CB 12 1','END'])+'\n'
  wire=frame(1201,0,-1,599)+frame(1203,0,-1,597,[(1,'planted',1202)])+frame(1800,1,1800,-1)+frame(1802,1,1800,-1,[(2,'fired',1801)])
  r=subprocess.run([str(e)],input=wire,text=True,capture_output=True,env=dict(os.environ,PVZ_AVZ2_COBS='1',PVZ_AVZ2_FIGHT_HOOKS='1'))
  expected=['OP 1 card 14 1 1','OP 2 rawcob 1 3 1 100']
  assert r.returncode==0 and [x for x in r.stdout.splitlines() if x.startswith('OP ')]==expected,(r.returncode,r.stdout,r.stderr)
  print('PASS exact original complete tutorial synthetic wave -599/0 callbacks and ordinary action wire; not native test')
  x=exe('original_classic12',read('/jing_dian_12_connect.cpp'));r=subprocess.run([str(x)],capture_output=True,text=True)
  assert r.returncode!=0 and 'ASetZombies cannot modify' in r.stderr,(r.returncode,r.stdout,r.stderr)
  print('PASS full original official classic12 compiled and linked unchanged, intentionally refuses prohibited spawn mutation')
  x=exe('original_classic12_co',read('/jing_dian_12_co_await.cpp'))
  r=subprocess.run([str(x)],input=frame(1201,0,-1,599),capture_output=True,text=True,env=dict(os.environ,PVZ_AVZ2_COBS='1'))
  assert r.returncode!=0 and 'ASetZombies cannot modify' in r.stderr,(r.returncode,r.stdout,r.stderr)
  print('PASS full original official classic12 coroutine file compiled and linked unchanged; first observed frame refuses spawn mutation')
if __name__=='__main__':main(sys.argv[1])
