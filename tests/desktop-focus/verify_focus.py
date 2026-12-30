"""Linux native two-SDL-window game QA. Never use an existing save or release installation."""
from pathlib import Path
import argparse,csv,json,os,subprocess,sys,time
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tests/machine-control/PoolSmoke'))
from check import setup_pool
sys.path.insert(0,str(root/'tools/machine-control'))
from client import Client

def run(game, dotnet, out, mode):
    g=Path(game).resolve(strict=True);d=str(Path(dotnet).resolve(strict=True))
    fixture=(g/'FocusQa.dll').resolve(strict=True);o=Path(out).resolve()
    o.mkdir(exist_ok=False)
    os.environ.update(SDL_VIDEODRIVER='offscreen',ALSOFT_DRIVERS='null',SDL_AUDIODRIVER='dummy',
        LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='2',MESA_SHADER_CACHE_DISABLE='true',DOTNET_PROCESSOR_COUNT='2',
        LD_LIBRARY_PATH=str(g/'runtimes/linux-x64/native')+(':'+os.environ['LD_LIBRARY_PATH'] if os.getenv('LD_LIBRARY_PATH') else ''))
    os.environ.pop('PVZ_EXACT_COOPERATIVE_1X',None)
    argv=[d,'exec','--depsfile',str(g/'Lawn.deps.json'),'--runtimeconfig',str(g/'Lawn.runtimeconfig.json'),str(fixture),str(o),mode]
    c=None;proc=None;seq=0;result={}
    def latest():
        with (o/'samples.csv').open() as f:return list(csv.DictReader(f))[-1]
    def action(s):
        nonlocal seq
        p=o/('cmd'+str(seq));tmp=o/'next.tmp';tmp.write_text(s);tmp.replace(p)
        until=time.monotonic()+8
        while not (o/('ack'+str(seq))).exists():
            if proc.poll() is not None or time.monotonic()>until:raise TimeoutError(s)
            time.sleep(.02)
        seq+=1;time.sleep(.25)
    def measure(name):
        a=latest();time.sleep(1.3);b=latest()
        rate=(int(b['tick'])-int(a['tick']))/(float(b['time'])-float(a['time']))
        result[name]=dict(first=a,last=b,rate=rate)
        print(name,round(rate,2),b['IsActive'],b['paused'],b['dialogs'],flush=True)
    try:
        if mode=='plain':
            proc=subprocess.Popen(argv,cwd=g,stdin=subprocess.DEVNULL)
            until=time.monotonic()+120
            while time.monotonic()<until:
                if proc.poll() is not None:raise RuntimeError(proc.returncode)
                try:
                    if int(latest()['tick'])>10:break
                except (FileNotFoundError,IndexError):pass
                time.sleep(.1)
            else:raise TimeoutError('ordinary board')
        else:
            c=Client(argv,cwd=g,version=2);proc=c.process;setup_pool(c)
        measure('foreground')
        if c:
            x=c.ask('snapshot');q=c.ask('v1','at',x['epoch'],x['tick']+300,'seed',1)
            assert q['ok'] and c.ask('sync','arm')['ok'] and c.ask('sync','status')['held']
        action('blur');measure('unfocused')
        if c:
            reply=c.ask('sync','arm',timeout=3);result['unfocusedControl']=reply
            assert reply.get('error')=='desktop-unfocused',reply
        action('hide');measure('hidden')
        action('focus');measure('refocused')
        if c:
            old=c.ask('v1','result',q['id']);status=c.ask('sync','status')
            result.update(oldOrder=old,newLease=status)
            assert old['result']=='cancelled-state-changed' and not status['armed'],(old,status)
        if c:
            assert c.ask('sync','arm')['ok'] and c.ask('sync','status')['held']
        action('space');measure('manualPause')
        if c:
            result['manualPauseLease']=c.ask('sync','status')
            assert not result['manualPauseLease']['armed']
        action('blur');measure('manualPauseUnfocused')
        action('focus');measure('manualPauseRefocused');action('space');measure('resumed')
        action('escape');measure('explicitMenu');action('escape');measure('menuReturn')
        if c:
            # Exercise the game's own native debug toggle in a fixture, not
            # ASetGameSpeed. It must revoke, and cannot re-arm the lease.
            for debug in ('debugFast','debugSlow'):
                assert c.ask('sync','arm')['ok'] and c.ask('sync','status')['held']
                action(debug);a=c.ask('sync','status')
                refused=c.ask('sync','arm')
                time.sleep(.15);b=c.ask('sync','status')
                assert not a['armed'] and not b['armed'] and b['tick']>a['tick'],(a,b)
                assert refused.get('error')=='sync-unavailable',refused
                result[debug]=dict(before=a,after=b,refused=refused)
                action(debug) # restore normal game speed
        for n in ('foreground','unfocused','refocused','resumed','menuReturn'):
            assert result[n]['rate']>10 and result[n]['last']['dialogs']=='0',(n,result[n])
        for n in ('manualPause','manualPauseUnfocused','manualPauseRefocused','explicitMenu'):
            assert result[n]['rate']==0 and int(result[n]['last']['dialogs'])>0,(n,result[n])
        for n in ('unfocused','manualPauseUnfocused'):
            last=result[n]['last']
            assert last['IsActive']=='False' and int(last['keyboardFocusWindowId'])>0 and last['keyboardFocusWindowId']!=last['windowID']
        assert result['refocused']['last']['windowID']==result['refocused']['last']['keyboardFocusWindowId']
        assert result['hidden']['rate']==0 and result['hidden']['last']['dialogs']=='0'
        action('exit');assert proc.wait(10)==0;result['passed']=True
    finally:
        (o/'results.json').write_text(json.dumps(result,indent=2)+'\n')
        if c:c.close()
        if proc and proc.poll() is None:proc.terminate();proc.wait(10)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game');p.add_argument('dotnet');p.add_argument('new_output')
    p.add_argument('mode',choices=['plain','ordinary','private']);a=p.parse_args()
    run(a.game,a.dotnet,a.new_output,a.mode)
