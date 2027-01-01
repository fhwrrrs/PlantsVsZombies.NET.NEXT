"""User-local fixed original FE one-round acceptance, no bundled author files/resources.
Default --verify-only never creates game processes. --run requires a fresh
external result dir, non-elevated Windows token and actual typed consent.
"""
from pathlib import Path
import argparse,collections,ctypes,hashlib,json,os,queue,shutil,subprocess,sys,threading,time,traceback
ROOT=Path(__file__).resolve().parents[3];RT=ROOT/'tools/avz-next/v2rt';HERE=Path(__file__).resolve().parent
DEFINES=("PVZ_NEXT_STRICT_AUTHOR_FORECAST","PVZ_NEXT_STRICT_AUTHOR_PERFORMANCE","PVZ_NEXT_STRICT_AUTHOR_ZOMBIE_PROVENANCE","PVZ_NEXT_STRICT_AUTHOR_ASH","PVZ_NEXT_STRICT_AUTHOR_COROUTINE","PVZ_NEXT_STRICT_AUTHOR_PLANTS","PVZ_NEXT_STRICT_AUTHOR_SLOT_PROVENANCE","PVZ_NEXT_STRICT_AUTHOR_LEGALITY","PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True);ap.add_argument("--game",type=Path)
    ap.add_argument("--dotnet",default="dotnet");mode=ap.add_mutually_exclusive_group();mode.add_argument("--run",action="store_true");mode.add_argument("--verify-only",action="store_true",help="default: prepare and link only")
    x=ap.parse_args();out=x.output.resolve();src=x.source.resolve(strict=True)
    if out.exists() or ROOT in out.parents or out==ROOT or out==src or src in out.parents:ap.error("fresh external result directory only")
    if os.name!="nt":ap.error("original physical fixture currently requires Windows PCGL")
    if x.run and ctypes.windll.shell32.IsUserAnAdmin():ap.error("an ordinary non-elevated Windows token is required")
    cl=shutil.which("cl")
    if not cl:ap.error("run in an ordinary x64 MSVC developer shell")
    if x.run:
        if x.game is None:ap.error("--game must name dedicated external PCGL runtime directory")
        game=x.game.resolve(strict=True)
        if ROOT in game.parents or game==ROOT or out==game or out in game.parents or game in out.parents:ap.error("external game runtime separate from output and repository required")
        for n in ("Lawn.dll","Lawn.runtimeconfig.json","Lawn.deps.json","FogCobless.dll","Content"):
            if not (game/n).exists():ap.error("missing runtime/first-party fixture/resource: "+n)
        dotnet=shutil.which(x.dotnet) or str(Path(x.dotnet).resolve(strict=True))
    out.mkdir(parents=False,exist_ok=False)
    gen=out/'generated';subprocess.run([sys.executable,"-IB",str(RT/'temporal-port/prepare_sources.py'),str(src),str(gen)],check=True)
    exe=out/'author-worker.exe'
    args=[cl,"/nologo","/std:c++latest","/permissive-","/utf-8","/EHsc","/W4","/D_CRT_SECURE_NO_WARNINGS",*("/D"+n for n in DEFINES),"/I"+str(RT/'include'),str(gen/'main.cpp'),str(RT/'entry.cpp'),"/Fe"+str(exe)]
    p=subprocess.run(args,cwd=gen,capture_output=True);(out/'worker-build.log').write_bytes(p.stdout+p.stderr)
    if p.returncode:raise RuntimeError("worker compile/link failed")
    build=dict(mode="original fixed-source mapping",worker=sha(exe),sdk=sha(RT/'include/avz.h'),authorExecuted=False)
    if x.run:build.update(game=sha(game/'Lawn.dll'),fixture=sha(game/'FogCobless.dll'))
    (out/'build.json').write_text(json.dumps(build,indent=2),encoding="utf8")
    if not x.run:
        print("VERIFY ONLY: source mapping + link passed; no game or author code executed");return 0
    print("Reviewed third-party native code, ordinary Windows account (not an OS sandbox). Fresh isolated QA save only; no normal save. This fixed author round remains scoped, no desktop input or focus changes. One round only.")
    if input("Type RUN-DESKTOP to launch this one reviewed test: ").strip()!="RUN-DESKTOP":
        print("Cancelled; no game started");return 4
    # Consent applies to this one process only, not an environment-wide setting.
    for k in list(os.environ):
        if k.upper().startswith(("PVZ_","SDL_","ALSOFT_","LIBGL_","VK_","DOTNET_","CORECLR_","COMPLUS_","COR_","PYTHON")):del os.environ[k]
    os.environ.update(TEMP=str(out),TMP=str(out),DOTNET_CLI_HOME=str(out/'dotnet-home'),DOTNET_GENERATE_ASPNET_CERTIFICATE="false",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",DOTNET_MULTILEVEL_LOOKUP="0",ALSOFT_DRIVERS="null",PVZ_FE_ORIGINAL_AUTHOR_VM_QA="1",PVZ_TEMPORAL_PRIVATE_PORT="1")
    os.chdir(out)
    # Same local verified authority and dedicated non-switched desktop as the
    # first-party native acceptance harness. Import only after manual consent.
    sys.path[:0]=[str(RT),str(ROOT/'tools/machine-control'),str(HERE)]
    from client import Client
    import host
    from owned_desktop import Child,desktop,close_desktop,ch
    pr=out/'pvz-fogcobless2000-original-author-reviewed'/'isolated';pr.parent.mkdir()
    events=(out/'events.jsonl').open('x',encoding='utf8',buffering=1);lock=threading.Lock()
    def record(kind,data):
        with lock:events.write(json.dumps(dict(kind=kind,data=data),ensure_ascii=True,separators=(',',':'))+'\n')
    class Real(Client):
        def __init__(self):
            self._prefix=b'PVZCTL2 ';self._answers=queue.SimpleQueue();self._lock=threading.Lock();self._closed=False;self.qa={};self.waves=[];self.j={};self.tail=collections.deque(maxlen=20)
            self.process=Child([dotnet,'exec','--runtimeconfig',game/'Lawn.runtimeconfig.json','--depsfile',game/'Lawn.deps.json',game/'FogCobless.dll','run-original-author-round','slow',pr],game)
            self.th=threading.Thread(target=self._read,daemon=True);self.th.start()
        def _read(self):
            try:
                for line in self.process.stdout:
                    if line.startswith(self._prefix):self._answers.put(json.loads(line[len(self._prefix):]))
                    elif line.startswith(b'FOGLESSQA '):
                        _,tag,s=line.decode('utf8').split(' ',2);q=json.loads(s);self.qa[tag]=q;record('fixture-'+tag,q)
                        if tag=='WAVE':self.waves.append(q)
                    else:
                        text=line.decode(errors='replace').strip()
                        if text:self.tail.append(text[:1500]);record('game-output',text[:1500])
            finally:self._answers.put(None)
        def ask(self,*parts,timeout=30):
            r=super().ask(*parts,timeout=timeout)
            if parts[0] in ('avz-debug-slotjournal','avz-debug-zombieslotjournal'):self.j[r.get('profile')]=r
            return r
    def wait(c,tag,seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            if tag in c.qa:return c.qa[tag]
            if c.process.poll() is not None:raise RuntimeError((tag,c.process.returncode,list(c.tail)))
            time.sleep(.05)
        raise TimeoutError(tag)
    r=dict(passed=False,ordinary=True,frameCount=0,gaps=0);c=None
    try:
        c=Real();r['pid']=c.process.pid
        ready=wait(c,'PREFLIGHT_READY',90)
        if (ready['kind'],ready['seed'],ready['stage'],ready['flags'],ready['sun'],ready['slots'],ready['selected'])!=('slow',3,99,198,5000,10,0):raise RuntimeError("original fixture preflight mismatch")
        if not all(abs(c.qa['AUTHOR_VOLUME'][key]-.01)<1e-5 for key in ('music','effects')):raise RuntimeError("isolated sound level not proven")
        def auth(client,j,epoch,tick):
            return client is c and c.process.poll() is None and not ctypes.windll.shell32.IsUserAnAdmin() and j.get('profile') in ('native-zombie-slot-source-v1','native-slot-source-v2') and c.j.get(j['profile']) is j and j['held'] is True and (j['epoch'],j['tick'])==(epoch,tick)
        def trace(row):
            k=row['kind']
            if k=='frame':
                t=row['frame']['tick']
                if r['frameCount'] and t!=r['lastFrame']+1:r['gaps']+=1
                r['lastFrame']=t;r['frameCount']+=1
                if r['lastFrame']%250==0:record('frame-summary',dict(tick=r['lastFrame']))
            elif k=='worker-exit':r['workerExit']=row;record('host',row)
            elif k not in ('input-wire','output-wire','strict-native-plants','strict-native-legality','private-motion-estimate'):
                record('host',row)
        opts=dict(timeout=3600,max_frames=140000,preview_roster=True,select_cards=True,private_avz=True,private_scenario=26,
          private_entities=True,original_lawn_coordinates=True,original_plant_lookup=True,original_full_plants=True,original_full_zombies=True,
          original_zombie_extras=True,original_full_grid=True,original_private_startup_sun=True,plant_geometry=True,grid_centers=True,
          plant_reject=True,grid_cooldown=True,exact_sync=True,script_pace=True,plant_effects=True,original_ash_effects=True,
          original_ash_timing=True,strict_author_legality=True,strict_slot_authority=auth,strict_zombie_slots=True,fight_hooks=True,
          board_keys=True,reload_metadata=True,reload_cancel_key=81,background=False,author_optimization_parity=True,
          poll_interval=.001,trace=trace,worker_diagnostics=out/'worker.stderr')
        r['host']=host.run_live(c,exe,**opts)
        r['terminal']=wait(c,'TERMINAL',25)
        if r['terminal']['outcome']=='stage-transition':r['chooser']=wait(c,'NEXT_CHOOSER',55)
        r['gameExit']=c.process.wait(15)
        t=r['terminal'];h=r['host'];r['waves']=c.waves
        r['passed']=bool(t['wave']==20 and t['outcome']=='stage-transition' and not t['missingPermanent'] and len(t['ladders'])==4
            and r.get('chooser',{}).get('sameBoard') and r['chooser'].get('stage')==100 and r['chooser'].get('flags')==200
            and r['chooser'].get('missingPermanent')==[] and r['chooser'].get('ladders')==ready['ladders'] and r['gameExit']==0 and h['requests']==h['receipts']
            and r['gaps']==0 and h['frames']==r['frameCount'] and [w['wave'] for w in c.waves]==list(range(21))
            and all(not w['missingPermanent'] and w['ladders']==ready['ladders'] for w in c.waves)
            and r.get('workerExit',{}).get('beforeCleanup')==0 and r['workerExit'].get('afterCleanup')==0)
        # Natural transition is the acceptance criterion; t['remaining'] remains
        # recorded and is deliberately not required to be zero.
    except BaseException:r['error']=traceback.format_exc()
    finally:
        if c:
            try:c.close()
            except OSError:pass
            try:c.process.wait(4)
            except TimeoutError:
                if c.process.poll() is None:c.process.terminate();r['cleanupOwnedPidOnly']=c.process.pid;c.process.wait(8)
            c.th.join(3);r['exitAfterCleanup']=c.process.poll();ch(c.process.handle)
        close_desktop(desktop);events.close();(out/'result.json').write_text(json.dumps(r,indent=2),encoding='utf8')
    print(json.dumps(dict(passed=r['passed'],output=str(out))));return 0 if r['passed'] else 4
if __name__=='__main__':raise SystemExit(main())
