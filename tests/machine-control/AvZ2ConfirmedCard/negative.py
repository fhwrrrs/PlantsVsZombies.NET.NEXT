"""Native lease expiry/revocation before and after a real action; no retry."""
import os
import pathlib
import subprocess
import tempfile
import time
import sys
from live import HERE,ROOT,SDK,trace,host,wait

class Interceptor:
    def __init__(self,c,mode):
        self.c=c;self.mode=mode;self.calls=[];self.revoked=False;self.awarded=False
    def ask(self,*fields,timeout):
        self.calls.append(fields)
        r=self.c.ask(*fields,timeout=timeout)
        if self.mode=="after-ack" and fields[0]=="ack" and r.get("result")=="planted":
            assert not self.revoked
            self.awarded=True
            result=self.c.ask("sync","end",timeout=2)
            assert result.get("result")=="ended"
            self.revoked=True
        return r

def run(game,driver,dotnet):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix='avz38-native-negative-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'negative.cpp'),'-o',str(exe)],check=True)
        for mode in ('before-revoke','lease-expired','after-ack','unsupported-prefix'):
            c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/mode),'--isolated-maintenance-fixture'],cwd=game,version=2)
            try:
                deck=[1,16,3,30,14,62,35,36,0]
                ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
                assert ready()['slots']==9
                for i,s in enumerate(deck,1):
                    ready();r=c.ask('deckpick',s)
                    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                    assert r.get('result')=='card-picked' and r.get('slot')==i,r
                ready();assert c.ask('deckstart').get('result')=='deck-started'
                wrap=Interceptor(c,mode);records=[]
                def record(e):
                    records.append(e)
                    if e['kind']=='input-wire' and not wrap.revoked:
                        if mode=='before-revoke':
                            assert c.ask('sync','end',timeout=2).get('result')=='ended'
                            wrap.revoked=True
                        elif mode=='lease-expired':
                            time.sleep(2.25)
                            wrap.revoked=True
                if mode=='unsupported-prefix':os.environ['CONFIRMED_QA_PREFIX']='1'
                else:os.environ.pop('CONFIRMED_QA_PREFIX',None)
                try:
                    host.run_live(wrap,exe,timeout=70,poll_interval=.001,max_frames=40,trace=record,exact_sync=True,confirmed_card=True)
                except (RuntimeError,ValueError) as e:
                    assert ('unsupported mixed prefix' in str(e)) if mode=='unsupported-prefix' else ('native held tick lost' in str(e)),(mode,e)
                    print('CONFCARDQA correct abort',mode,str(e),flush=True)
                else:raise AssertionError('lost lease or invalid prefix accepted')
                finally:os.environ.pop('CONFIRMED_QA_PREFIX',None)
                calls=[x for x in wrap.calls if x[:2]==('sync','nowop')]
                assert len(calls)==(1 if mode=='after-ack' else 0),(mode,calls)
                assert not any(e['kind']=='confirmed-card' for e in records)
                state=c.ask('snapshot')['state']
                present=[p for p in state['plants'] if p['type']=='Sunflower' and p['row']==1 and p['col'] in (1,2)]
                assert len(present)==(1 if mode=='after-ack' else 0),(mode,present)
                if present:assert present[0]['col']==1 and wrap.awarded
                print('PASS',mode,'actual click requests',len(calls),'native visible plant',len(present),'no confirmed reply',flush=True)
            finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
