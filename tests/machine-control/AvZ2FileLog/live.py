import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3]
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py');host=imp('file_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz32-native-file-') as t:
  tmp=pathlib.Path(t);exe=tmp/'own';dest=tmp/'approved';dest.mkdir();trap=tmp/'inherited';trap.mkdir()
  os.environ['PVZ_AVZ2_LOG_DIR']=str(trap)
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   receipts=[];dirs=[]
   def record(r):
    if r['kind']=='ack':receipts.append(r);print('FILEQA',r,flush=True)
    if r['kind']=='file-logs':dirs.append(pathlib.Path(r['directory']))
   result=host.run_live(c,exe,timeout=150,max_frames=1200,poll_interval=.001,trace=record,preview_roster=True,select_cards=True,deck_warning_wait=30,exact_sync=True,file_log_root=dest)
   folder=pathlib.Path(result['fileLogDirectory'])
   assert dirs==[folder] and folder.parent==dest.resolve() and len(list(dest.iterdir()))==1
   assert not list(trap.iterdir()) and len(receipts)==1 and receipts[0]['result']=='planted'
   files=list(folder.iterdir());assert len(files)==1 and files[0].name=='timer.txt'
   text=files[0].read_text()
   assert 'NEXT [INFO] registration\nNEXT [INFO] 2026/12/27\n' in text and 'NEXT [DEBUG] native tick 1\n' in text and f'NEXT [INFO] actual receipt planted at {receipts[0]["observedTick"]}\n' in text,text
   print('FILEQA actual isolated file readback',repr(text),flush=True)
   print('PASS actual native legal receipt logged to approved unique subdirectory, inherited trap unchanged',result['frames'],result['requests'],result['receipts'],flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
