"""Real C++ legacy and dynamic overload encoding / strict transport / replay."""
import importlib.util,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next';RT=SDK/'v2rt'
sys.path.insert(0,str(RT))
import host as h,research_replay as rr
spec=importlib.util.spec_from_file_location('legacy',SDK/'host.py');legacy=importlib.util.module_from_spec(spec);sys.modules[spec.name]=legacy;spec.loader.exec_module(legacy)
def run(cmd,**kwargs):return subprocess.run(cmd,check=True,capture_output=True,text=True,**kwargs)
with tempfile.TemporaryDirectory(prefix='next-cardany-') as tmp:
    d=pathlib.Path(tmp);ex=d/'legacy';w=d/'dynamic';plan=d/'plan';rec=d/'replay.jsonl'
    for base,source,dest in ((SDK,'legacy.cpp',ex),(RT,'wire.cpp',w)):
        run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(base/'include'),str(base/'entry.cpp'),str(HERE/source),'-o',str(dest)])
    # Trusted local legacy source -> old exporter -> checked plan.
    res=run([str(ex)])
    plan.write_text(res.stdout)
    assert res.stdout=='NEXT-AVZ-PLAN 2\nop 1 30 cardany 0 3 4 1 5\nop 1 40 cardany 101 2 9 1 6\n'
    parsed=legacy.read_plan(plan);assert len(parsed.operations)==2 and parsed.operations[1].args==(101,2,9,1,6)
    # Existing native runtime accepts specified original overloads through their
    # real asynchronous transport; multiple types retain source order.
    f=['FRAME 1 100 1 100 -1 500 6 2 0 0 0 0 0','END']
    ops=['OP 1 cardany 0 3 4 1 5','OP 2 cardany 101 2 9 1 6','OP 3 cardany 16 3 4 4 4','OP 4 cardany 17 3 4 4 4','OP 5 card 30 3 4','END']
    f2=['FRAME 1 101 1 100 -1 500 6 2 0 0 0 0 5']+[f'R {i} planted 101' for i in range(1,6)]+['END']
    env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')}
    out=run([str(w)],env=env,input='\n'.join(f+f2)+'\n')
    assert out.stdout.splitlines()==['READY 1',*ops,'DONE'],out.stdout
    r=rr.Recorder(rec);r(dict(kind='input-wire',records=f));r(dict(kind='output-wire',records=ops));r(dict(kind='input-wire',records=f2));r(dict(kind='output-wire',records=['DONE']));r.close(success=True);assert rr.replay(rec,w)['ok']
    for bad in ('OP 1 cardany 0 1 1 1 1','OP 1 cardany 100 1 1','OP 1 cardany 0 7 1','OP 1 cardany 0 1 0','OP 1 cardany 0','OP 1 cardany 0 '+ ' '.join(f'{1+i//9} {1+i%9}' for i in range(25))):
        try:h._operation(bad,0)
        except ValueError:continue
        raise AssertionError(bad)
    class Old:
        def ask(self,*fields,timeout=60):
            if fields==('capabilities',):return dict(ok=True,ordinaryOnly=True,capabilities=['plan.stage','plan.waveop'])
            raise AssertionError("must fail before staging or sending action")
    try:legacy.drive(Old(),parsed)
    except RuntimeError as e:assert 'card.alternatives' in str(e)
    else:raise AssertionError("old game must fail closed")
print("PASS original overload shapes, legacy plan2, live wire, exact recorder/replay, cap rejection, malformed and duplicate bounds")
