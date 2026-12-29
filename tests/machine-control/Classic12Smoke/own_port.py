"""Run owned SDK synthetic source, default rejection and explicit port output."""
import pathlib,sys,tempfile,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[3];SDK=ROOT/'tools/avz-next';sys.path.insert(0,str(SDK));import host
with tempfile.TemporaryDirectory(prefix='avz-own-port-') as t:
 d=pathlib.Path(t);exe=d/'own';p=d/'plan';src=pathlib.Path(__file__).with_suffix('.cpp')
 for std in ('c++17','c++23'):
  for port in (False,True):
   subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors',*(['-DPVZ_NEXT_NATURAL_ROSTER_PORT'] if port else []),'-I',str(SDK/'include'),str(SDK/'entry.cpp'),str(src),'-o',str(exe)],check=True)
   r=subprocess.run([str(exe)],capture_output=True,text=True,check=False,timeout=5)
   if not port:assert r.returncode==2 and not r.stdout and 'research-only-prescribed-roster' in r.stderr,r
   else:
    assert r.returncode==0 and not r.stderr,r;p.write_text(r.stdout)
    plan=host.read_plan(p)
    expected=host.Plan((8,2),(host.Operation(1,-600,'list',(1,1,1,2,3)),host.Operation(1,100,'boundfire',(1,5,825)),host.Operation(1,101,'boundrecover',(1,4,900))),None,None,(0,4))
    assert plan==expected,(plan,expected)
    try:host.drive(None,plan)
    except ValueError as e:assert 'explicit natural roster' in str(e)
    else:raise AssertionError('unauthorized port accepted')
   print('PASS',std,'actual independently authored compiled C++ executable',('explicit port' if port else 'default rejection'),flush=True)
