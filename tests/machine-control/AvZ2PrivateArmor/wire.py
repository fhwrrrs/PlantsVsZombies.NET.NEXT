"""Old PZ and new PZH compatibility, explicit missing/invalid data rejection."""
import pathlib,tempfile,subprocess,os,sys,json
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
frame='FRAME 2 10 0 -1 50 150 6 2 0 1 0 0 0\nS 1 0 1 0\nPRIVATEWAVE 1 50\nPW 0 '+' '.join(['-1']*50)+'\nPRIVATEENTITY 0 1\n'
results={}
for standard in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(prefix='armor-wire-') as t:
        exe=pathlib.Path(t)/'trusted'
        subprocess.run(['g++','-std='+standard,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(exe)],check=True)
        base=dict(os.environ,PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1');base.pop('QA_ARMOR_OLD',None)
        def run(row,old=False,enabled=True):
            env=base.copy()
            if old:env['QA_ARMOR_OLD']='1'
            if not enabled:env.pop('PVZ_AVZ2_PRIVATE_ENTITIES')
            r=subprocess.run([exe],env=env,input=frame+row+'\nEND\n',capture_output=True,text=True,timeout=10)
            return dict(code=r.returncode,done='DONE' in r.stdout)
        variants={'new':run('PZH 8 7 0 1150 270 270 1 0.2 0 1277 0'),'old':run('PZ 8 7 0 1150 270 270 1 0.2 0',old=True),'partial':run('PZH 8 7 0 1150 270 270 1 0.2 0 1277'),'negative':run('PZH 8 7 0 1150 270 270 1 0.2 0 -1 0'),'disabled':run('PZH 8 7 0 1150 270 270 1 0.2 0 1277 0',enabled=False)}
        assert all(variants[x]==dict(code=0,done=True) for x in ('new','old')),variants
        assert all(variants[x]['code']!=0 and not variants[x]['done'] for x in ('partial','negative','disabled')),variants
        results[standard]=variants;print(standard,variants,flush=True)
if len(sys.argv)==2:pathlib.Path(sys.argv[1]).write_text(json.dumps(results,indent=2))
