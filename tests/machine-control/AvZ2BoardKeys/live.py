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
                elif line.startswith((b'SELECTQA ',b'KEYQA ')):print(line.decode().strip(),flush=True)
                elif b'error' in line.lower() or b'exception' in line.lower():print(line.decode('utf-8','replace').strip(),flush=True)
        finally:self._answers.put(None)
def main(game,driver,dotnet,mouse="0"):
    roof=mouse=="roof"
    enabled=mouse in ("1","roof")
    if roof:os.environ["PVZ_BOARD_MOUSE_ROOF_QA"]="1"
    else:os.environ.pop("PVZ_BOARD_MOUSE_ROOF_QA",None)
    if enabled:os.environ["PVZ_BOARD_MOUSE_QA"]="1"
    else:os.environ.pop("PVZ_BOARD_MOUSE_QA",None)
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    with tempfile.TemporaryDirectory(prefix='pvz-selectcards-real-') as d:
        d=pathlib.Path(d);exe=d/'trusted'
        subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror',*(['-DQA_MOUSE'] if enabled else []),*(['-DQA_ROOF'] if roof else []),'-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)],check=True)
        c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        events=[]
        def trace(e):
            events.append(e)
            if e['kind'] in ('preview-roster','deck-intent','deck-fill','deck-started','preview-bound','deck-confirmed','ack'):
                print(e['kind'],e,flush=True)
            if e['kind']=='frame':
                if not roof:assert e['frame']['enemiesHidden'] and not e['frame']['zombies']
                assert len(e['frame']['seeds'])==10
        try:
            r=h.run_live(c,exe,100,.05,1200,trace,preview_roster=True,select_cards=True,board_keys=True,board_mouse=enabled,exact_sync=True,deck_warning_wait=15,original_lawn_coordinates=os.getenv("PVZ_BOARD_QA_ORIGINAL_COORDS")=="1")
            assert r['requests']==r['receipts']==1
            chosen=next(e['seeds'] for e in events if e['kind']=='deck-intent');confirmed=next(e['seeds'] for e in events if e['kind']=='deck-confirmed')
            assert chosen==confirmed and len(chosen)==10
            edges=[x for e in events if e["kind"]=="input-wire" for x in e["records"] if x.startswith("BK ")]
            assert edges==["BK 75","BK 80","BK 75"],edges
            coords=[x for e in events if e["kind"]=="input-wire" for x in e["records"] if x.startswith("BM ")]
            if enabled:
                print("actual edge cursor wire",coords,flush=True)
                assert coords==["BM 75 1 400","BM 80 -1 -1","BM 75 2 725"],coords
            else:assert not coords
            final=c.ask('snapshot');assert any(p['type']==('Flowerpot' if roof else 'Puffshroom') and p['row']==1 and p['col']==4 for p in final['state']['plants'])
            print('PASS real board-focused registered edge callbacks, repeated/unregistered/unfocused excluded, actual selected plant',r,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
