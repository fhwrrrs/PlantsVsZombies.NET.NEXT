import pathlib,subprocess,tempfile,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sdk=ROOT/'tools/avz-next/v2rt'
with tempfile.TemporaryDirectory(prefix='avz34-skip-timed-') as t:
 exe=pathlib.Path(t)/'own'
 subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
 env=dict(os.environ,PVZ_AVZ2_SCRIPT_PACE='1')
 def f(t,lead):return f'FRAME 1 {t} 0 -1 {lead} 100 5 0 0 0 0 0 0\nEND\n'
 good=subprocess.run([str(exe)],input=f(10,3)+f(11,2)+f(12,1),text=True,capture_output=True,env=env)
 print(good.returncode,good.stdout,good.stderr,flush=True);assert good.returncode==0 and 'PACE_INIT 10000' in good.stdout and 'PACE 1000' in good.stdout and 'DONE' in good.stdout
 bad=subprocess.run([str(exe)],input=f(10,3)+f(12,1),text=True,capture_output=True,env=env)
 print(bad.returncode,bad.stdout,bad.stderr,flush=True);assert bad.returncode!=0 and 'target not observed exactly' in bad.stderr
 print('PASS owned exact observed timed SkipTick target; missed frame rejected')
