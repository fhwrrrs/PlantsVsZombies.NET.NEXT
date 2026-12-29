"""Native game check with isolated fog fixture and local SDK logger/choice."""
import pathlib,sys,tempfile,subprocess,importlib.util
here=pathlib.Path(__file__).resolve().parent;root=here.parents[2];sdk=root/'tools/avz-next/v2rt'
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
live=load('local_utils_fog',root/'tests/machine-control/AvZ2Live/check.py')
host=load('local_utils_host',sdk/'host.py')
def main(game,driver,dotnet):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    with tempfile.TemporaryDirectory(prefix='pvz-local-utils-real-') as d:
        d=pathlib.Path(d);exe=d/'trusted'
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)],check=True)
        c=live.ObservedClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',
             str(game/'Lawn.deps.json'),str(driver),str(d/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        events=[]
        try:
            live.setup_fog(c)
            r=host.run_live(c,exe,100,.05,1200,events.append)
            assert r['requests']==r['receipts']==1,r
            q=next(e for e in events if e['kind']=='queued')
            a=next(e for e in events if e['kind']=='ack')
            assert a['result']=='planted',a
            seed,row,col=q['args']
            assert seed==8 and (row,col) in ((1,4),(1,5),(2,4))
            final=c.ask('snapshot')
            assert any(p['type']=='Puffshroom' and p['row']==row and p['col']==col for p in final['state']['plants'])
            print('PASS actual fog ordinary local random choice, bounded logger separate stdout, native receipt',q,a,r,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
