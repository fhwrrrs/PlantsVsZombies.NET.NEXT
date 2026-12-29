"""Backwards-compatible private detailed row; synthetic malformed input only."""
import pathlib,tempfile,subprocess,os,sys,json
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
frame='FRAME 2 10 0 -1 50 150 6 2 0 1 0 0 0\nS 1 0 1 0\nPRIVATEWAVE 1 50\nPW 0 '+' '.join(['-1']*50)+'\nPRIVATEENTITY 0 1\n'
prefix='PZD 8 15 0 1150 270 270 1 0.2 0 0 0 '
valid=prefix+'15 1700 0 321 0 1 100 0.25 1 -10 40 10 50 1140 40 1160 50'
unknown=prefix+'-1 -1 -1 -1 -1 0 0 -1 0 0 0 0 0 0 0 0 0'
old='PZH 8 15 0 1150 270 270 1 0.2 0 0 0'
results={}
for standard in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(prefix='private-detail-wire-') as t:
        exe=pathlib.Path(t)/'trusted'
        subprocess.run(['g++','-std='+standard,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(exe)],check=True)
        base=dict(os.environ,PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1')
        for k in ('QA_OLD_DETAIL','QA_UNKNOWN_DETAIL'):base.pop(k,None)
        def run(row,mode=None,enabled=True):
            env=base.copy()
            if mode:env[mode]='1'
            if not enabled:env.pop('PVZ_AVZ2_PRIVATE_ENTITIES')
            r=subprocess.run([exe],env=env,input=frame+row+'\nEND\n',capture_output=True,text=True,timeout=10)
            return dict(code=r.returncode,done='DONE' in r.stdout)
        variants={'new':run(valid),'old':run(old,'QA_OLD_DETAIL'),'old_pz':run(old.replace('PZH','PZ').rsplit(' ',2)[0],'QA_OLD_DETAIL'),'unknown':run(unknown,'QA_UNKNOWN_DETAIL'),
            'partial':run(valid.rsplit(' ',1)[0]),'out_state':run(valid.replace('15 1700','96 1700')),'negative_timer':run(valid.replace('1700 0 321','1700 -2 321')),
            'unknown_geometry_with_data':run(valid.replace('0.25 1','0.25 0')),'invalid_rate':run(valid.replace('0.25','1.25')),'missing_y_with_data':run(valid.replace('0 1 100','0 0 100')),
            'geometry_width':run(valid.replace('-10 40','-10 -1')),'disabled':run(valid,enabled=False)}
        assert all(variants[x]==dict(code=0,done=True) for x in ('new','old','old_pz','unknown')),variants
        assert all(v['code']!=0 and not v['done'] for k,v in variants.items() if k not in ('new','old','old_pz','unknown')),variants
        results[standard]=variants;print(standard,variants,flush=True)
if len(sys.argv)==2:pathlib.Path(sys.argv[1]).write_text(json.dumps(results,indent=2))
