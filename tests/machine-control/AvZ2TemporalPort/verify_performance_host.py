from pathlib import Path
import sys,importlib.util,json
d=Path(__file__).resolve().parents[3]/'tools/avz-next/v2rt'
sys.path.insert(0,str(d.parents[1]/'machine-control'))
sp=importlib.util.spec_from_file_location('host',d/'host.py');h=importlib.util.module_from_spec(sp);sp.loader.exec_module(h)
base={'profile':'private-avz-scoped-mods-v1','isolatedOnly':True,'performanceContract':'author-scoped-performance-v1','supportedPerformanceMask':24}
cases=[('native both',base,26,True,24),('accelerate only',base,18,True,16),('old fog',{},2,False,0),('partial',dict(base,supportedPerformanceMask=8),26,True,None),('no explicit opt-in',base,26,False,None),('ordinary mode',dict(base,isolatedOnly=False),26,True,None),('unknown contract',dict(base,performanceContract='fake'),26,True,None),('overclaim',dict(base,supportedPerformanceMask=31),26,True,None),('bool supported',dict(base,supportedPerformanceMask=True),26,True,None),('bad mask',base,87,True,None)]
for name,profile,mask,explicit,expected in cases:
    try:r=h._author_performance_request(profile,mask,explicit)
    except (ValueError,RuntimeError) as e:
        assert expected is None,(name,e)
        print(json.dumps({'case':name,'refused':True,'diagnostic':str(e)}))
    else:
        assert r==expected,(name,r,expected)
        print(json.dumps({'case':name,'intents':r}))
