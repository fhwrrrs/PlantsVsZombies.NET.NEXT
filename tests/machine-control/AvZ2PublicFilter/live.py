"""Live public-view tests against actual isolated native game; no external script."""
import pathlib,sys,tempfile,subprocess,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[3]
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('filter_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('day','fog');fog=mode=='fog';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz30-public-filter-') as t:
  tmp=pathlib.Path(t);exe=tmp/'own'
  subprocess.run(['g++',f'-DQA_FOG={int(fog)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if fog else '--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   positive=0;wave=0
   def record(r):
    nonlocal positive,wave
    if r['kind']=='frame':
     f=r['frame'];wave=max(wave,f['wave'])
     if fog:assert f['enemiesHidden'] and not f['zombies']
     else:
      assert not f['enemiesHidden']
      positive+=bool(f['zombies'])
    elif r['kind'] in ('ack','preview-roster','deck-confirmed'):print('FILTERQA',r,flush=True)
   result=host.run_live(c,exe,timeout=180,max_frames=6000,poll_interval=.001,trace=record,preview_roster=True,select_cards=True,deck_warning_wait=30,exact_sync=True)
   assert wave>=1 and (fog or positive>=20)
   assert result['requests']==result['receipts']==int(fog),result
   print('PASS actual nested public filter and current observation guard',mode,result,'visible enemy frames',positive,'wave',wave,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
