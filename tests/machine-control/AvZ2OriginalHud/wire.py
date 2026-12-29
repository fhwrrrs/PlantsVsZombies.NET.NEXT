import pathlib,os,tempfile,subprocess,json,sys,importlib.util
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_hud_host',SDK/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
f=dict(epoch=2,tick=10)
raw=dict(ok=True,profile='original-lawn-hud-map-v1',epoch=2,tick=10,boardX=80,boardY=0,boardScale=.8,canvasWidth=800,canvasHeight=480,screenWidth=1280,screenHeight=720,screenScale=1.5,screenX=40,screenY=0)
assert h._original_hud_map(raw,f)==(80,0,'0.8',800,480,1280,720,'1.5',40,0)
negative=[dict(raw,tick=9),dict(raw,boardScale=0),dict(raw,screenScale=float('inf')),dict(raw,screenX=-1),dict(raw,extra='no'),dict(raw,canvasWidth=True)]
for bad in negative:
    try:h._original_hud_map(bad,f)
    except ValueError:pass
    else:raise AssertionError(bad)
base=['FRAME 2 10 0 -1 50 150 6 2 0 0 0 0 0','GCENTERS 54']+[f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
mapwire='HUDMAP 80 0 .8 800 480 1280 720 1.5 40 0'
result={}
for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(prefix='hudmap-wire-') as t:
        exe=pathlib.Path(t)/'trusted'
        subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(exe)],check=True)
        def run(row,original=True,hud=True):
            env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')}
            env['PVZ_AVZ2_GRID_CENTERS']='1';env['PVZ_AVZ2_ORIGINAL_HUD']='1'
            if original:env['PVZ_AVZ2_ORIGINAL_COORDS']='1'
            if hud:env['PVZ_AVZ2_SCRIPT_HUD']='1'
            p=subprocess.run([exe],input='\n'.join(base+([row] if row else [])+['END','']),env=env,capture_output=True,text=True,timeout=10)
            if row==mapwire and original and hud and p.returncode!=0:print('good failed',p.stderr,p.stdout,flush=True)
            return dict(code=p.returncode,done='DONE' in p.stdout,grid='HUD rect 381 164 16 12 1 ' in p.stdout,literal='HUD rect 12 15 19 13 1 ' in p.stdout)
        variants={'good':run(mapwire),'missing':run(None),'bad_scale':run(mapwire.replace(' .8 ',' -1 ')),'bad_screen':run(mapwire.replace('1.5 40','1.5 -1')),'no_original':run(mapwire,False),'no_hud':run(mapwire,True,False)}
        assert variants['good']==dict(code=0,done=True,grid=True,literal=True),variants
        assert all(v['code']!=0 and not v['done'] for k,v in variants.items() if k!='good'),variants
        result[std]=variants;print(std,variants)
proof=dict(standards=result,host_positive=1,host_negative=len(negative))
pathlib.Path(sys.argv[1]).write_text(json.dumps(proof,indent=2))
