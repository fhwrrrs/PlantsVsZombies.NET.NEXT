"""Real native fog chooser, 10 actual slots, one trusted C++ legal action."""
import pathlib,sys,tempfile,subprocess,importlib.util,os
here=pathlib.Path(__file__).resolve().parent;root=here.parents[2];sdk=root/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('native_select_cards_host',sdk/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
sys.path.insert(0,str(root/'tools/machine-control'));from client import Client
class Trace(Client):
    def _read(self):
        import json
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b'SELECTQA '):print(line.decode().strip(),flush=True)
                elif b'error' in line.lower() or b'exception' in line.lower():print(line.decode('utf-8','replace').strip(),flush=True)
        finally:self._answers.put(None)
def main(game,driver,dotnet):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    with tempfile.TemporaryDirectory(prefix='pvz-selectcards-real-') as d:
        d=pathlib.Path(d);exe=d/'trusted'
        subprocess.run(['g++','-DPVZ_NEXT_NATURAL_ROSTER_PORT','-std=c++23','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'chooser.cpp'),'-o',str(exe)],check=True)
        os.environ["PVZ_DSL_CHOOSER_QA"]="1"
        c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        events=[]
        def trace(e):
            events.append(e)
            if e['kind'] in ('preview-roster','deck-intent','deck-started','preview-bound','deck-confirmed','ack'):
                print(e['kind'],e,flush=True)
            if e['kind']=='frame':
                assert e['frame']['enemiesHidden'] and not e['frame']['zombies']
                assert len(e['frame']['seeds'])==10
        try:
            r=h.run_live(c,exe,100,.05,1200,trace,preview_roster=True,select_cards=True,natural_roster_port=True,exact_sync=True)
            assert r['requests']==r['receipts']==1
            chosen=next(e['seeds'] for e in events if e['kind']=='deck-intent');confirmed=next(e['seeds'] for e in events if e['kind']=='deck-confirmed')
            assert chosen==confirmed==[14,62,15,2,17,16,30,8,33,13]
            disclosure=next(e for e in events if e['kind']=='natural-roster-port');assert disclosure['nativeRosterUnchanged']
            print('NATURAL QA declared',disclosure,flush=True)
            final=c.ask('snapshot');assert any(p['type']=='Puffshroom' and p['row']==1 and p['col']==4 for p in final['state']['plants'])
            print('PASS shorthand native 10-choice ordered deck, actual start, natural roster untouched, confirmed small puff',r,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
