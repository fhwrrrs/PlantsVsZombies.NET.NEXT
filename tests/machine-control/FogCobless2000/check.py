"""Real four-way W2000 fog cobless test. Trusted local SDK strategy ONLY.
Creation and play are separate new native saves; never point at player saves.
Original formation is credited in README. No external C++ binaries are run.
"""
import argparse, collections, concurrent.futures, hashlib, importlib.util, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tools/machine-control'))
from client import Client
spec=importlib.util.spec_from_file_location('_fe_w2000_host', SDK/'host.py'); host=importlib.util.module_from_spec(spec); spec.loader.exec_module(host)
KINDS=('slow','variable','fast','top')

def wait(fn,timeout=65):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        obj=fn()
        if obj:return obj
        time.sleep(.08)
    raise TimeoutError('native setup timeout')

def hashfile(path):return hashlib.sha256(path.read_bytes()).hexdigest()

class Trace(Client):
    def __init__(self,*args,log,**kwargs):
        self.qa=collections.defaultdict(list);self.finished=threading.Event();self.log=log;self.lock=threading.Lock();self.recent=collections.deque(maxlen=50)
        super().__init__(*args,**kwargs)
    def write(self,kind,obj):
        with self.lock:
            print(kind,json.dumps(obj,sort_keys=True,ensure_ascii=False),file=self.log,flush=True)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix): self._answers.put(json.loads(line[8:]))
                elif line.startswith(b'FOGLESSQA '):
                    _,tag,obj=line.decode('utf-8').split(' ',2);data=json.loads(obj);self.qa[tag].append(data);self.write('NATIVE_'+tag,data)
                else:
                    text=line.decode('utf-8','replace').strip();self.recent.append(text)
                    if 'error' in text.lower() or 'exception' in text.lower() or 'dialog' in text.lower():self.write('GAME',text)
        finally:self._answers.put(None);self.finished.set()

def start(a,mode,kind,path,log):
    args=[a.dotnet,'exec','--runtimeconfig',str(a.game/'Lawn.runtimeconfig.json'),'--depsfile',str(a.game/'Lawn.deps.json'),str(a.driver),mode+('-late' if a.late_ready else ''),kind,str(path)]
    return Trace(args,cwd=a.game,version=2,log=log)

def file(root):
    paths=list(root.rglob('game*_14.dat'))
    if len(paths)!=1:raise RuntimeError(f'expected one fog board, got {len(paths)}')
    return paths[0]

def create(a,kind):
    folder=a.base/(kind+'-source'); source=folder/'isolated'
    if folder.exists():raise FileExistsError(folder)
    folder.mkdir(parents=True)
    with (folder/'trace.log').open('x') as log:
        c=start(a,'create',kind,source,log)
        try:
            plan=wait(lambda:c.qa['PLAN'][-1] if c.qa['PLAN'] else None)
            deck=plan['deck'];assert len(deck)==10 and len(set(deck))==10
            ready=lambda:wait(lambda:s if (s:=c.ask('deckstate')).get('ready') else None)
            assert ready()['slots']==10
            for i,seed in enumerate(deck):
                assert ready()['slots']==10
                r=c.ask('deckpick',seed);c.write('DECK_PICK',r)
                if r.get('error')=='deck-modal':
                    ready();r=c.ask('deckpick',seed);c.write('DECK_PICK_RETRY',r)
                assert r.get('ok') and r['slot']==i+1,r
                assert [q['seed'] for q in ready()['selected']]==deck[:i+1]
            r=c.ask('deckstart');c.write('DECK_START',r)
            assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
            c.process.wait(90);c.finished.wait(3)
            assert c.process.returncode==0 and c.qa['CREATED'],list(c.recent)
            info=c.qa['CREATED'][-1];assert info['deck']==deck and info['seed']==plan['seed']
            info.update({'boardSha256':hashfile(file(source))})
            if a.late_ready:
                from inspect_save import FogReader
                observed=FogReader(file(source)).parse()
                assert observed['stage']==99 and observed['wave']==19 and all(s['active'] and not s['refreshing'] and s['refreshTime']==s['refreshCounter']==0 for s in observed['seeds']),observed['seeds']
                info['nativeInitialPackets']=observed['seeds']
            (folder/'seal.json').write_text(json.dumps(info,sort_keys=True,indent=2))
            print('CREATED',kind,'seed',info['seed'],'deck',deck,'plants',len(info['plants']),'ladder',info['ladders'],'SHA',info['boardSha256'],flush=True)
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(10)

def play(a,kind):
    folder=a.base/(kind+'-run'); reader=folder/'isolated';source=a.base/(kind+'-source')/'isolated';seal=json.loads((source.parent/'seal.json').read_text())
    assert hashfile(file(source))==seal['boardSha256']
    if folder.exists():raise FileExistsError('one actual gameplay attempt per case')
    folder.mkdir(parents=True);shutil.copytree(source,reader)
    with (folder/'trace.log').open('x') as log:
        c=start(a,'play',kind,reader,log)
        first=None;last=None;frames=0;queued={};acks=[];error=None;rt=None;life=[]
        public_counts=collections.Counter();visible_masks=set()
        def trace(e):
            nonlocal first,last,frames
            if e['kind']=='frame':
                f=e['frame'];assert f['active'] and f['complete'] and f['enemiesHidden'] and not f['zombies'],f
                if first is None:first=f
                if last is not None:assert f['tick']>last['tick'] and f['epoch']==last['epoch']
                last=f;frames+=1
                if a.late_ready:
                    gc=f.get('gridCooldown') or {};known=gc.get('cells',[])
                    if gc.get('columns'):visible_masks.add(gc['columns'])
                    public_counts['knownGridCellSamples']+=len(known)
                    public_counts['positiveIceSamples']+=sum(q['ice']>0 for q in known)
                    public_counts['positiveCraterSamples']+=sum(q['crater']>0 for q in known)
                    pre=f.get('plantReject') or {}
                    public_counts['knownRejectCellSamples']+=sum(len(q['cells'])-q['cells'].count('?') for q in pre.get('rows',[]))
            elif e['kind']=='queued':
                if a.late_ready and e['op']=='card' and last is not None:
                    seed,row,col=e['args'];base=seed-48 if 48<=seed<=87 else seed
                    codes=next((q['cells'] for q in (last.get('plantReject') or {}).get('rows',[]) if q['type']==base),None)
                    code=codes[(row-1)*9+col-1] if codes else '?'
                    value=next((q for q in (last.get('gridCooldown') or {}).get('cells',[]) if q['row']==row and q['col']==col),None)
                    assert code in ('0','?'),('strategy queued a known rejection',e,code)
                    assert value is None or (value['ice']==value['crater']==0),('strategy queued known blocked grid',e,value)
                    e=dict(e,publicPreflight=code,publicGridCooldown=value)
                    public_counts['queuedWithKnownPreflight' if code=='0' else 'queuedWithUnknownPreflight']+=1
                    if value is not None:public_counts['queuedWithKnownGridCooldown']+=1
                queued[e['rid']]=e;c.write('QUEUED',e)
            elif e['kind']=='ack':acks.append(e);c.write('ACK',e)
            elif e['kind'] in ('fight-enter','fight-exit'):life.append(e);c.write('FIGHT_LIFECYCLE',e)
        try:
            if a.late_ready:
                wait(lambda:c.qa['RELOADED'][-1] if c.qa['RELOADED'] else None,timeout=90)
                cap=c.ask('capabilities',timeout=60)
                assert cap.get('ok') and {'frame.grid-cooldown','frame.plant-reject'}<=set(cap['capabilities']),cap
                c.write('HOST_HANDSHAKE',{'protocol':cap['protocol'],'capabilities':cap['capabilities']})
                (reader/'qa-host-ready').write_text('isolated QA parent handshake complete')
                wait(lambda:c.qa['HOST_READY'][-1] if c.qa['HOST_READY'] else None,timeout=15)
            rt=host.run_live(c,str(a.executables[kind]),timeout=270 if a.late_ready else 210,poll_interval=.045,max_frames=20000 if a.late_ready else 15000,trace=trace,**({'plant_reject':True,'grid_cooldown':True} if a.late_ready else {}),fight_hooks=getattr(a,"fight_hooks",False))
        except Exception as ex:error=str(ex);c.write('HOST_STOP',error)
        finally:
            c.finished.wait(45 if a.late_ready else 4)
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
            c.finished.wait(4)
            try:c.close()
            except BrokenPipeError:pass
        assert hashfile(file(source))==seal['boardSha256'],'checkpoint changed'
        assert c.qa['RELOADED'] and c.qa['RELOADED'][0]['plants']==seal['plants'] and c.qa['RELOADED'][0]['ladders']==seal['ladders'],list(c.recent)
        native=c.qa['TERMINAL'][-1] if c.qa['TERMINAL'] else None
        wave=next((w for w in c.qa['WAVE'] if w['wave']==20),None)
        fmt={'kind':kind,'source':seal,'reloaded':c.qa['RELOADED'][0],'firstWave20':wave,'terminal':native,'collector':c.qa['COLLECT'][-1] if c.qa['COLLECT'] else None,'hostResult':rt,'hostStop':error,'frames':frames,'firstFrameTick':first['tick'] if first else None,'lastFrameTick':last['tick'] if last else None,'queued':list(queued.values()),'acks':acks,'nativePlantEvents':c.qa['NATIVE_PLANT'],'nativeRemovedEvents':c.qa['REMOVED'],'nativeFreeze':c.qa['FREEZE'],'nativeCrater':c.qa['CRATER'],'nativeMorph':c.qa['MORPH'],'publicObservations':dict(public_counts),'visibleColumnMasks':sorted(visible_masks),'nextChooser':c.qa['NEXT_CHOOSER'][-1] if c.qa['NEXT_CHOOSER'] else None,'driverCode':c.process.returncode}
        fmt['fightLifecycle']=life
        fmt['traceSha256']=hashfile(folder/'trace.log');(folder/'result.json').write_text(json.dumps(fmt,sort_keys=True,indent=2))
        print('PLAY',kind,'wave',wave,'terminal',{k:v for k,v in native.items() if k not in ('plants','freezeEvents')} if native else None,'requests',len(queued),'acks',dict(collections.Counter(x['result'] for x in acks)),'collector',fmt['collector'],'host',rt,error,flush=True)
        if native is None or first is None or wave is None:raise RuntimeError('no native stage end observed; not a verified completion')
        assert native['cobs']==0 and wave['alive']>0
        if getattr(a,'fight_hooks',False):
            assert rt and rt.get('fightExit')=='survival-transition' and error is None and len(life)==2,(rt,error,life)
            assert life[0]['native']['boardSession']==life[1]['native']['boardSession'] and life[0]['native']['round']==99 and not life[1]['native']['active'],life
        if a.late_ready:
            assert c.process.returncode==0
            if native['outcome']=='stage-transition':
                assert fmt['nextChooser'] and fmt['nextChooser']['sameBoard'] and fmt['nextChooser']['stage']==100 and fmt['nextChooser']['wave']==0,fmt['nextChooser']

def main():
    p=argparse.ArgumentParser();p.add_argument('game',type=pathlib.Path);p.add_argument('driver',type=pathlib.Path);p.add_argument('dotnet');p.add_argument('base',type=pathlib.Path);p.add_argument('mode',choices=['create','play']);p.add_argument('--kind',choices=KINDS,action='append');p.add_argument('--jobs',type=int,default=2);p.add_argument('--cxx',default='g++');p.add_argument('--late-ready',action='store_true');p.add_argument('--fight-hooks',action='store_true');a=p.parse_args()
    a.game=a.game.resolve(strict=True);a.driver=a.driver.resolve(strict=True);a.base=a.base.resolve();a.dotnet=str(pathlib.Path(a.dotnet).resolve(strict=True))
    if a.base.parent!=pathlib.Path(tempfile.gettempdir()) or not a.base.name.startswith('pvz-fogcobless2000-') or a.jobs not in (1,2):p.error('isolated temp only, 1 or 2 jobs')
    if a.late_ready!=a.base.name.startswith('pvz-fogcobless2000-late-'):p.error('late-ready is a separate fixture; mode/root must agree')
    if a.fight_hooks and not a.late_ready:p.error('fight hooks require late-ready native transition observation')
    kinds=a.kind or KINDS
    if len(set(kinds))!=len(kinds):p.error('duplicate gameplay case')
    os.environ.setdefault('SDL_VIDEODRIVER','offscreen');os.environ.setdefault('SDL_AUDIODRIVER','dummy');os.environ.setdefault('ALSOFT_DRIVERS','null');os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1');os.environ.setdefault('DOTNET_PROCESSOR_COUNT','2');os.environ.setdefault('LP_NUM_THREADS','2')
    a.base.mkdir(exist_ok=True)
    if a.mode=='play':
        a.executables={}
        for kind in kinds:
            exe=a.base/('trusted-'+kind)
            if exe.exists():raise FileExistsError(exe)
            subprocess.run([a.cxx,'-std=c++20','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),'-DQA_CLASS='+str(KINDS.index(kind)),str(SDK/'entry.cpp'),str(HERE/('strategy_late.cpp' if a.late_ready else 'strategy.cpp')),*([str(HERE/'fight_round.cpp')] if a.fight_hooks else []),'-o',str(exe)],check=True)
            a.executables[kind]=exe
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results={kind:pool.submit(create if a.mode=='create' else play,a,kind) for kind in kinds}
        failures=[]
        for kind,f in results.items():
            try:f.result()
            except Exception as e: print('FAIL',kind,repr(e),flush=True);failures.append((kind,str(e)))
        if failures:raise RuntimeError(failures)
if __name__=='__main__':main()
