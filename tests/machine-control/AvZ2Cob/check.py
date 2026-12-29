"""Original public signatures, independent strict synthetic wire. No original runtime source redistributed."""
import os,pathlib,subprocess,tempfile,sys,json
ROOT=pathlib.Path(__file__).resolve().parents[3]
HOST=ROOT/'tools/avz-next/v2rt'
def compile_script(src,out):
 subprocess.run(['g++','-std=c++20','-pedantic-errors','-I',str(HOST/'include'),str(HOST/'entry.cpp'),str(src),'-o',str(out)],check=True)
def frame(t,status,acks=(),wave=1,anchor=10,lead=-1):
 return '\n'.join([f'FRAME 2 {t} {wave} {anchor} {lead} 1500 6 2 0 0 2 0 {len(acks)}','P 11 47 1 3 300 0','P 12 47 5 3 300 0',*[f'R {i} {res} {at}' for i,res,at in acks],'COBS 2',f'CB 11 {status[0]}',f'CB 12 {status[1]}','END'])+'\n'
def run(exe,frames):
 env=dict(os.environ,PVZ_AVZ2_COBS='1')
 p=subprocess.run([str(exe)],input=''.join(frames),text=True,capture_output=True,env=env)
 if p.returncode:raise RuntimeError((p.returncode,p.stdout,p.stderr))
 return p.stdout.splitlines()
def main():
 with tempfile.TemporaryDirectory() as d:
  e=pathlib.Path(d)/'policy';compile_script(pathlib.Path(__file__).with_name('policy.cpp'),e)
  out=run(e,[frame(20,(1,1)),frame(22,(0,0),[(1,'fired',21),(2,'fired',21)]),frame(24,(1,0),[(3,'fired',23)]),frame(26,(0,0),[(4,'fired',25)])])
  assert out[:2]==['READY 1','COBS 1'],out
  assert [line for line in out if line.startswith('OP ')]==['OP 1 rawcob 1 3 2 770','OP 2 rawcob 5 3 5 880','OP 3 rawrecover 5 3 4 880 12','OP 4 rawcob 1 3 2 770'],out
  print('PASS independent TIME and SPACE and PRIORITY selection, reserve, recover ambiguity, exact targets')
  # Non-cannon and unknown observation fail closed in the C++ parser and manager.
  for bad in (frame(20,(1,1)).replace('CB 12 1','CB 99 1'),frame(20,(1,1)).replace('CB 12 1','CB 11 1')):
   p=subprocess.run([str(e)],input=bad,text=True,capture_output=True,env=dict(os.environ,PVZ_AVZ2_COBS='1'))
   assert p.returncode!=0,(p.stdout,p.stderr)
  print('PASS rejected unbound/duplicate cannon observation')
if __name__=='__main__':main()
