"""Synthetic unusual offset, lattice mismatch and explicit mode regression."""
import os,sys,pathlib,tempfile,subprocess,json
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
base=['FRAME 2 10 0 -1 50 150 6 2 0 1 1 1 0','S 1 0 1 0','P 1 0 1 1 300 0','Z 2 0 1 656 270',
      'ZGEOM 1','ZG 2 1 20 50 36 42 676 50 692 42','PGEOM 1','PG 1 1 207 20','PPOS 1','PP 1 1 177 80']
def frame(mode):
    rows=[]
    for r in range(1,7):
        for c in range(1,10):
            if mode=='single' and c!=1:rows.append(f'GCEN {r} {c} 0 0 0');continue
            x=137+80*c+(1 if mode=='bad' and r==6 and c==9 else 0)
            rows.append(f'GCEN {r} {c} 1 {x} {120+85*(r-1)}')
    return '\n'.join(base+(['GCENTERS 54']+rows if mode!='missing' else [])+['END',''])
result={}
for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(prefix='origin-wire-') as d:
        exe=pathlib.Path(d)/'worker';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(exe)],check=True)
        def run(mode,active=True,grid=True):
            env={k:v for k,v in os.environ.items() if k!='QA_ORIGINAL_COORDS' and not k.startswith('PVZ_AVZ2_')}
            if grid:env['PVZ_AVZ2_GRID_CENTERS']='1'
            if active:env.update(PVZ_AVZ2_ORIGINAL_COORDS='1',QA_ORIGINAL_COORDS='1')
            p=subprocess.run([exe],input=frame(mode),env=env,text=True,capture_output=True,timeout=10)
            return dict(code=p.returncode,done='DONE' in p.stdout,handshake='ORIGINALCOORDS 1' in p.stdout)
        variants={'original':run('good'),'default':run('good',False),'bad_width':run('bad'),'single_column':run('single'),'missing_grid':run('missing'),'unnegotiated_grid':run('good',True,False)}
        assert variants['original']==dict(code=0,done=True,handshake=True) and variants['default']==dict(code=0,done=True,handshake=False),variants
        assert all(variants[k]['code']!=0 and not variants[k]['done'] for k in ('bad_width','single_column','missing_grid','unnegotiated_grid')),variants
        result[std]=variants;print(std,variants,flush=True)
if len(sys.argv)==2:pathlib.Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
