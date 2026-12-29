"""Real roof preview and independently authored exact-sync C++23 worker.
Compile original tutorial sources read-only as separate syntax/link tests; no external binary run.
"""
import pathlib,sys,tempfile,subprocess,importlib.util,zipfile,hashlib,queue,math,struct
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
spec=importlib.util.spec_from_file_location('trace',ROOT/'tests/machine-control/CobSmoke/check.py');trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
spec=importlib.util.spec_from_file_location('natural_host',ROOT/'tools/avz-next/v2rt/host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def run(game,driver,dotnet,reference):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz13-natural-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture';common=['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp')]
  for enabled in (False,True):
   subprocess.run([*common,*(['-DPVZ_NEXT_NATURAL_ROSTER_PORT'] if enabled else []),str(pathlib.Path(__file__).with_name('own.cpp')),'-o',str(exe)],check=True)
   r=subprocess.run([str(exe)],capture_output=True,text=True,timeout=5)
   assert r.returncode!=0 and not r.stdout and 'ASetZombies' in r.stderr,r
   print('PASS own C++ default/port without host refuses',enabled,r.stderr.strip(),flush=True)
  with zipfile.ZipFile(reference) as z:
   for tail in ('/jing_dian_12_connect.cpp','/tian_tai_10.cpp'):
    original=z.read(next(n for n in z.namelist() if n.endswith(tail)))
    src=tmp/(tail[1:]);src.write_bytes(original)
    subprocess.run([*common,'-DPVZ_NEXT_NATURAL_ROSTER_PORT',str(src),'-o',str(tmp/(src.stem+'.bin'))],check=True)
    print('PASS complete official original strict C++23 port compiled and linked only; NOT executed',tail,hashlib.sha256(original).hexdigest(),flush=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-roof-fixture'],cwd=game,version=2)
  try:
   events=[]
   def record(r):
    if r['kind'] in ('natural-roster-port','preview-bound','deck-confirmed','queued','ack','exact-sync-armed'):events.append(r);print('NATURALQA',r,flush=True)
   info=host.run_live(c,exe,timeout=150,max_frames=1500,poll_interval=.001,trace=record,preview_roster=True,select_cards=True,cobs=True,cob_cooldown=True,exact_sync=True,natural_roster_port=True)
   roster=[r for r in events if r['kind']=='natural-roster-port'];assert len(roster)==1 and roster[0]['nativeRosterUnchanged'] and roster[0]['declared']==[0,23] and roster[0]['originalMode']=='internal',roster
   assert any(r['kind']=='preview-bound' for r in events) and any(r['kind']=='deck-confirmed' for r in events),events
   ack=[r for r in events if r['kind']=='ack'];assert len(ack)==2 and all(r['result']=='fired' and r['observedTick']==712 for r in ack),ack
   traces=[]
   while not c.traces.empty():traces.append(c.traces.get_nowait())
   projectile=[x.split() for x in traces if x.startswith('POOLQA projectile ')]
   impact=[x.split() for x in traces if x.startswith('POOLQA impact ')]
   scale=next(x.split() for x in traces if x.startswith('POOLQA scale '));s,inv,xmin=float(scale[2]),float(scale[3]),int(scale[4])
   def f32(n):return struct.unpack('f',struct.pack('f',n))[0]
   def native_x(original_pixel):
    widget=math.floor(f32((xmin-40+original_pixel)*f32(s))+.5)
    return int(f32(widget*f32(inv)))-87 # native target offset 47 + projectile offset 40
   expected={(2,native_x(709)),(4,native_x(610))}
   assert {(int(x[3]),float(x[4])) for x in projectile}==expected,(projectile,expected,scale)
   print('PASS exact original logical target pixels before stock UI quantization',709,610,'native projectile',expected,'scale',scale,flush=True)
   assert len(impact)==2 and all(int(x[3])==1088 and int(x[4])==172 for x in impact),impact
   print('PASS actual natural roof preview, exact source-mapped targets and nominal impacts',info,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
