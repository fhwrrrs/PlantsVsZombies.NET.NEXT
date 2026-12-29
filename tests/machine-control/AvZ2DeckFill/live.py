"""Real native fog chooser, 10 actual slots, one trusted C++ legal action."""
import pathlib,sys,tempfile,subprocess,importlib.util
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
        subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)],check=True)
        c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        events=[]
        def trace(e):
            events.append(e)
            if e['kind'] in ('preview-roster','deck-intent','deck-fill','deck-started','preview-bound','deck-confirmed','ack'):
                print(e['kind'],e,flush=True)
            if e['kind']=='frame':
                assert e['frame']['enemiesHidden'] and not e['frame']['zombies']
                assert len(e['frame']['seeds'])==10
        try:
            r=h.run_live(c,exe,100,.05,1200,trace,preview_roster=True,select_cards=True,allow_deck_fill=True,exact_sync=True,deck_warning_wait=15)
            assert r['requests']==r['receipts']==1
            chosen=next(e['seeds'] for e in events if e['kind']=='deck-intent');confirmed=next(e['seeds'] for e in events if e['kind']=='deck-confirmed')
            fill=next(e for e in events if e["kind"]=="deck-fill");assert len(chosen)==7 and confirmed[:7]==chosen and len(confirmed)==10 and fill["final"]==confirmed
            final=c.ask('snapshot');assert any(p['type']=='Puffshroom' and p['row']==1 and p['col']==4 for p in final['state']['plants'])
            print('PASS native 7-card declared / 10-choice completed ordered deck, actual start, same board, confirmed small puff',r,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
