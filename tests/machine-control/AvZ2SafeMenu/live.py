"""Real normal-game menu UI and identity proof. The disposable driver acts
as the human only on the native leave dialog; production host never confirms."""
import pathlib,sys,tempfile,subprocess,importlib.util,time,os
here=pathlib.Path(__file__).resolve().parent;root=here.parents[2];sdk=root/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('menu_host',sdk/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
sys.path.insert(0,str(root/'tools/machine-control'));from client import Client
class Trace(Client):
    def _read(self):
        import json
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b'MENUQA '):print(line.decode().strip(),flush=True)
                elif b'error' in line.lower() or b'exception' in line.lower():print(line.decode('utf-8','replace').strip(),flush=True)
        finally:self._answers.put(None)
def main(game,driver,dotnet):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    with tempfile.TemporaryDirectory(prefix='pvz-safe-menu-') as d:
        d=pathlib.Path(d);exe=d/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)],check=True)
        c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        events=[]
        def trace(e):
            events.append(e)
            if e['kind'] in ('menu-step','menu-started','menu-return-request','menu-returned','deck-fill','deck-confirmed','ack','card-identity'):
                print(e['kind'],e,flush=True)
        try:
            start=time.monotonic()
            while not (d/'saves'/'qa-profile-ready').exists():
                if time.monotonic()-start>65:raise TimeoutError('profile setup')
                time.sleep(.1)
            human=os.environ.get('PVZ_MENU_HUMAN_QA')=='1'
            r=h.run_live(c,exe,120,.05,1200,trace,preview_roster=True,select_cards=True,allow_deck_fill=True,exact_sync=True,card_proof=True,menu_start=13,worker_hooks=True,script_notices=True,menu_return=True,menu_wait=15 if human else 0)
            assert r['requests']==r['receipts']==3
            assert len([e for e in events if e['kind']=='card-identity'])==1
            assert [e['result'] for e in events if e['kind']=='ack'][0]=='planted'
            assert r['menuReturn']==('main-menu' if human else 'human-confirmation-required'),r
            state=c.ask('menu','state')
            if human:
                assert state['main'] and not state['board'] and not state['modal'],state
                boards=list((d/'saves').rglob('game*_13.dat'))
                assert len(boards)==1 and boards[0].stat().st_size>0,boards
                print('MENUQA native manually saved board bytes',boards[0].stat().st_size,flush=True)
            else:assert state['leavePrompt'] and state['board'],state
            print('PASS native UI and card identity',r,state,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
