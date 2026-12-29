"""Real native fog chooser and trusted C++ SDK smoke. No hidden roster or RNG writes."""
import pathlib,sys,tempfile,subprocess,importlib.util
here=pathlib.Path(__file__).resolve().parent; root=here.parents[2];sdk=root/'tools/avz-next/v2rt'
def load(n,p):
    q=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(q);q.loader.exec_module(m);return m
live=load('preexisting_fog_fixture',root/'tests/machine-control/AvZ2Live/check.py')
host=load('roster_real_host',sdk/'host.py')
def main(game,driver,dotnet):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    with tempfile.TemporaryDirectory(prefix='pvz-roster-live-') as tmp:
        tmp=pathlib.Path(tmp);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)],check=True)
        c=live.ObservedClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',
             str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        events=[]
        def trace(e):
            events.append(e)
            if e['kind']=='preview-roster':
                print('REAL NATIVE PREVIEW',e,flush=True)
                assert all(e['types'][i] in '01' for i in (4,7,12,16,23,32)),e
                assert all(e['types'][i]=='?' for i in (1,10,13,19)),e
                # The QA host makes the existing legal ordinary card picks, not
                # changes to the board preview, and starts the same native game.
                live.setup_fog(c)
            if e['kind']=='preview-bound':print('REAL BOUND',e,flush=True)
            if e['kind']=='frame':assert e['frame']['enemiesHidden'] and not e['frame']['zombies']
            if e['kind']=='ack':print('REAL ACK',e,flush=True)
        try:
            result=host.run_live(c,exe,100,.05,1500,trace,preview_roster=True)
            assert result['requests']==result['receipts']==1,result
            assert len([e for e in events if e['kind']=='preview-bound'])==1
            assert not c.ask('deckroster')['ok']
            print('PASS same native fog chooser, bound before visible fight callback, one ordinary confirmed plant',result,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
