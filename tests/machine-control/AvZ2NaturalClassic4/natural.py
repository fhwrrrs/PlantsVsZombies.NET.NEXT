"""Real native four-cob formation, independent lawful natural-wave migration.
Reference archive only supplies layered formation data, not executed code."""
import collections,hashlib,importlib.util,json,pathlib,re,struct,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'tests/machine-control/FogCobless2000'),str(ROOT/'tools/machine-control')]
from formation_codec import decode
from client import Client
SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('natural_classic4_host',SDK/'host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
class Trace(Client):
    def _read(self):
        self.lines=[]
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith((b'C4QA ',b'POOLQA wave ',b'POOLQA projectile ',b'POOLQA impact ',b'POOLQA ordinary warning ')):
                    text=line.decode('utf-8','replace').strip();self.lines.append(text);print(text,flush=True)
                elif b'exception' in line.lower():print(line.decode('utf-8','replace').strip(),flush=True)
        finally:self._answers.put(None)
def main(game,driver,dotnet,archive):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    with zipfile.ZipFile(archive) as z:
        n=next(n for n in z.namelist() if n.endswith('/tutorial/scripts/dsl/jing_dian_4/jing_dian_4.cpp'))
        b=z.read(n);s=b.decode();code=re.search(r'布阵码：([A-Za-z0-9+/=]+)',s).group(1)
        f=decode(code);assert f.scene==3 and f.rake==0 and f.encode()==code
        print('C4QA source data only',n,hashlib.sha256(b).hexdigest(),flush=True)
    with tempfile.TemporaryDirectory(prefix='avz29-natural-') as t:
        t=pathlib.Path(t);exe=t/'trusted';layout=t/'layout';layout.write_bytes(struct.pack('<54H',*(c.to_word() for c in f.cells)))
        subprocess.run(['g++','-std=c++23','-DPVZ_NEXT_NATIVE_MUSHROOM_TIMING','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'natural.cpp'),'-o',str(exe)],check=True)
        c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(t/'save'),'--isolated-fog-fixture',str(layout)],cwd=game,version=2)
        counts=collections.Counter();acks=[];lastwave=-1
        def trace(r):
            nonlocal lastwave
            kind=r['kind'];counts[kind]+=1
            if kind=='frame':
                frame=r['frame'];w=frame.get('wave',-1)
                if w!=lastwave:print('C4QA client wave',w,frame.get('tick'),flush=True);lastwave=w
            elif kind=='ack':
                acks.append(r);print('C4QA action',r,flush=True)
            elif kind in ('preview-roster','deck-confirmed','fight-exit','plant-effects','cob-impacts','deck-intent'):
                print('C4QA host',r,flush=True)
        try:
            result=host.run_live(c,exe,timeout=900,poll_interval=.001,max_frames=60000,trace=trace,preview_roster=True,select_cards=True,fight_hooks=True,deck_warning_wait=30,exact_sync=True,plant_reject=True,plant_effects=True,cobs=True,cob_impacts=True)
            assert result.get('fightExit') in ('survival-transition','lost','completed'),result
            assert acks and result['requests']==result['receipts']==len(acks),result
            rows=[x for x in c.lines if x.startswith('C4QA exact native layout ')];assert len(rows)==1,rows
            actual=json.loads(rows[0].split(' ',4)[4]);expected=[]
            for i,x in enumerate(f.cells):
                r,c0=i//9+1,i%9+1
                for tp,im in ((16 if x.base else None,x.baseImitator),(x.plant,x.plantImitator),(30 if x.pumpkin else None,x.pumpkinImitator)):
                    if tp is not None:expected.append((r,c0,tp,48 if im else -1,False))
            assert sorted(expected)==sorted((p['r'],p['c'],p['type'],p['imitater'],p['asleep']) for p in actual),(expected,actual)
            ladderRows=[x for x in c.lines if x.startswith('C4QA exact native ladders ')];assert len(ladderRows)==1
            assert json.loads(ladderRows[0].split(' ',4)[4])==[i for i,x in enumerate(f.cells) if x.ladder]
            print('C4QA result native layout EXACT, actual action receipts',collections.Counter(a['result'] for a in acks),result,counts,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
