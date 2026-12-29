"""Real native fog chooser: ten actual slots, one first-party C++ legal action."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,shutil,json
here=pathlib.Path(__file__).resolve().parent;root=here.parents[2];sdk=root/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('native_select_cards_host',sdk/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
sys.path.insert(0,str(root/'tools/machine-control'));from client import Client
class Trace(Client):
    def __init__(self,*a,**kw):
        self.qa=[];self.native=[];super().__init__(*a,**kw)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                else:
                    text=line.decode('utf-8','replace').strip()
                    if line.startswith(b'SELECTQA '):self.qa.append(text);print(text,flush=True)
                    elif any(x in text.lower() for x in ('selected gpu','supported vulkan api','vulkan instance version','first_present_return','first_draw_enter')):
                        self.native.append(text);print(text,flush=True)
                    elif b'error' in line.lower() or b'exception' in line.lower():print(text,flush=True)
        finally:self._answers.put(None)
def main(game,driver,dotnet,output=None,backend='existing',compiler='g++'):
    game=pathlib.Path(game).resolve(strict=True);driver=pathlib.Path(driver).resolve(strict=True)
    if backend=='windows-vulkan':
        if os.name!='nt' or not (game/'mgruntime.dll').is_file() or not (game/'Content'/'resources.xml').is_file():
            raise ValueError('Windows Vulkan candidate and matching Content required')
        for k in ('SDL_VIDEODRIVER','SDL_AUDIODRIVER','ALSOFT_DRIVERS','LIBGL_ALWAYS_SOFTWARE','LP_NUM_THREADS','VK_ICD_FILENAMES','VK_DRIVER_FILES','VK_ADD_DRIVER_FILES','PVZ_DSL_CHOOSER_QA'):
            os.environ.pop(k,None)
    elif backend!='existing':raise ValueError('unsupported backend')
    os.environ['PVZ_SELECT_QA_GRACEFUL_EXIT']='1'
    proof={'backendRequested':backend,'externalExecuted':0,'passed':False}
    with tempfile.TemporaryDirectory(prefix='pvz-selectcards-real-') as d:
        d=pathlib.Path(d);exe=d/('trusted.exe' if os.name=='nt' else 'trusted')
        if compiler=='g++':
            args=['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'-o',str(exe)]
            proof['compilerMode']='GCC C++20 strict warnings'
        elif compiler=='msvc':
            if os.name!='nt' or not shutil.which('cl.exe'):raise ValueError('use existing x64 MSVC developer shell')
            args=['cl.exe','/nologo','/std:c++latest','/permissive-','/Zc:__cplusplus','/Zc:preprocessor','/EHsc','/utf-8','/W4','/WX','/D_CRT_SECURE_NO_WARNINGS','/I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'live.cpp'),'/Fe:'+str(exe)]
            proof['compilerMode']='MSVC C++ latest strict warnings; not an exact C++23 pin'
        else:raise ValueError('unsupported compiler')
        subprocess.run(args,check=True,cwd=d);assert exe.is_file()
        c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        events=[];frames=[]
        def trace(e):
            if e['kind'] in ('preview-roster','deck-intent','deck-started','preview-bound','deck-confirmed','ack'):
                events.append(e);print(e['kind'],e,flush=True)
            if e['kind']=='frame':
                f=e['frame'];assert f['enemiesHidden'] and not f['zombies']
                assert len(f['seeds'])==10
                frames.append(dict(epoch=f['epoch'],tick=f['tick'],count=len(f['seeds'])))
        try:
            r=h.run_live(c,exe,150,.05,1200,trace,preview_roster=True,select_cards=True,deck_warning_wait=60 if backend=='windows-vulkan' else 0)
            assert r['requests']==r['receipts']==1
            chosen=next(e['seeds'] for e in events if e['kind']=='deck-intent');confirmed=next(e['seeds'] for e in events if e['kind']=='deck-confirmed')
            assert chosen==confirmed and len(chosen)==10 and len(set(chosen))==10
            final=c.ask('snapshot');puff=[p for p in final['state']['plants'] if p['type']=='Puffshroom' and p['row']==1 and p['col']==4]
            assert puff and frames and all(f['count']==10 for f in frames)
            proof.update(passed=True,stats=r,chosen=chosen,confirmed=confirmed,events=events,frames=frames,puff=puff)
            print('PASS native 10-choice ordered deck, actual start, same board, confirmed small puff',r,flush=True)
        finally:
            # Only the fresh fixture can observe this in-profile request. Normal
            # game executable does not have the first-party test driver logic.
            if (d/'saves').is_dir() and c.process.poll() is None:(d/'saves'/'select-qa-exit.request').write_text('exit fixture only')
            c.close()
            try:c.process.wait(15);graceful=c.process.returncode==0
            except subprocess.TimeoutExpired:c.process.terminate();c.process.wait(15);graceful=False
            proof.update(gracefulExit=graceful,processExitCode=c.process.returncode,nativeGpuLines=list(c.native),managedAdapter=[x for x in c.qa if 'managed graphics device adapter=' in x],qa=list(c.qa))
            if output:pathlib.Path(output).write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main(*sys.argv[1:])
