"""One brief native late-repick proof, separate from all four frozen scores."""
import argparse,json,pathlib,shutil,subprocess,os,sys
from check import HERE,SDK,hashfile,file,wait,Trace,host
from inspect_save import FogReader

def main():
    p=argparse.ArgumentParser();p.add_argument('game',type=pathlib.Path);p.add_argument('driver',type=pathlib.Path);p.add_argument('dotnet',type=pathlib.Path);p.add_argument('base',type=pathlib.Path);a=p.parse_args()
    a.game=a.game.resolve(strict=True);a.driver=a.driver.resolve(strict=True);a.dotnet=a.dotnet.resolve(strict=True);a.base=a.base.resolve()
    if a.base.parent!=pathlib.Path('/tmp') or not a.base.name.startswith('pvz-fogcobless2000-ready-') or a.base.exists():p.error('fresh short-proof directory only')
    a.base.mkdir();source=a.base/'source'/'isolated';reader=a.base/'run'/'isolated';source.parent.mkdir();reader.parent.mkdir();exe=a.base/'trusted-ready'
    for k,v in [('SDL_VIDEODRIVER','offscreen'),('SDL_AUDIODRIVER','dummy'),('ALSOFT_DRIVERS','null'),('LIBGL_ALWAYS_SOFTWARE','1'),('DOTNET_PROCESSOR_COUNT','2'),('LP_NUM_THREADS','2')]:os.environ.setdefault(k,v)
    subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'ready.cpp'),'-o',str(exe)],check=True)
    def start(mode,path,log):return Trace([str(a.dotnet),'exec','--runtimeconfig',str(a.game/'Lawn.runtimeconfig.json'),'--depsfile',str(a.game/'Lawn.deps.json'),str(a.driver),mode,'slow',str(path)],cwd=a.game,version=2,log=log)
    with (source.parent/'trace.log').open('x') as log:
        c=start('create-ready',source,log)
        try:
            plan=wait(lambda:c.qa['PLAN'][-1] if c.qa['PLAN'] else None);deck=plan['deck']
            ready=lambda:wait(lambda:s if (s:=c.ask('deckstate')).get('ready') else None)
            assert ready()['slots']==10
            for i,seed in enumerate(deck):
                ready();r=c.ask('deckpick',seed);c.write('DECK_PICK',r)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',seed);c.write('DECK_PICK_RETRY',r)
                assert r.get('ok') and r['slot']==i+1,r
            ready();r=c.ask('deckstart');assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
            c.process.wait(90);c.finished.wait(2);assert c.process.returncode==0 and c.qa['CREATED'],list(c.recent)
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(10)
    before=FogReader(file(source)).parse();assert before['stage']==99 and all(s['active'] and not s['refreshing'] and s['refreshTime']==s['refreshCounter']==0 for s in before['seeds']),before['seeds']
    seal=hashfile(file(source));shutil.copytree(source,reader)
    with (reader.parent/'trace.log').open('x') as log:
        c=start('play-ready',reader,log);queued=[];acks=[];seen={};first=None
        def trace(e):
            nonlocal first
            if e['kind']=='queued':queued.append(e);c.write('QUEUED',e)
            elif e['kind']=='ack':acks.append(e);c.write('ACK',e)
            elif e['kind']=='frame':
                f=e['frame'];assert f['enemiesHidden'] and not f['zombies']
                if first is None:first=f
                for p in f['plants']:
                    if (p['row'],p['col']) in ((1,7),(4,7)) and p['type'] in (14,15,16,48):seen.setdefault((p['type'],p['row'],p['col']),f['tick'])
        error=None;result=None
        try:result=host.run_live(c,str(exe),timeout=100,poll_interval=.04,max_frames=4000,trace=trace)
        except Exception as ex:error=str(ex);c.write('HOST_STOP',error)
        finally:
            c.finished.wait(4)
            if c.process.poll() is None:c.process.terminate();c.process.wait(10)
            c.finished.wait(3)
            try:c.close()
            except BrokenPipeError:pass
        assert hashfile(file(source))==seal and c.process.returncode==0
        assert c.qa['SHORT_END'] and c.qa['FREEZE'] and c.qa['CRATER'],dict(c.qa)
        assert result=={'frames':result['frames'],'requests':3,'receipts':3} and len(queued)==len(acks)==3 and all(r['result']=='planted' for r in acks),(result,acks)
        proof=dict(sourceSha256=seal,sourceSeedPackets=before['seeds'],wave=c.qa['WAVE'][-1],acks=acks,queued=queued,freeze=c.qa['FREEZE'],crater=c.qa['CRATER'],seen=[{'type':k[0],'row':k[1],'col':k[2],'firstTick':v} for k,v in seen.items()],outcome='bounded proof stop, not victory',shortEnd=c.qa['SHORT_END'][0],host=result,hostError=error,traceSha256=hashfile(reader.parent/'trace.log'))
        (a.base/'proof.json').write_text(json.dumps(proof,sort_keys=True,indent=2));print('PASS ready proof',json.dumps({k:proof[k] for k in ('wave','acks','freeze','crater','seen','outcome','host')},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
