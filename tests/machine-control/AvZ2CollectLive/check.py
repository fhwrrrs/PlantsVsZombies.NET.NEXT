"""Real ordinary C++20 -> v2rt host -> fresh native 1-1. No preset pickups.
Use the resource-backed game output and previously built AdventureClear driver.
Only ordinary seed plant and automatic collector config commands reach game.
Sampling/status queries below never control the board, clock, sun or enemy state.
"""
import argparse, importlib.util, os, subprocess, sys, tempfile, time
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tools/machine-control'))
from client import Client
spec=importlib.util.spec_from_file_location('collector_runtime_host',SDK/'host.py')
host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
class AuditedClient(Client):
    def __init__(self,*args,**kw):
        self.configs=[];super().__init__(*args,**kw)
    def ask(self,*args,**kw):
        if args[:2]==('autocollect','config'):
            before=super().ask('autocollect','status',**kw)
            r=super().ask(*args,**kw)
            self.configs.append((tuple(map(int,args[2:])),before,r))
            print('CONFIG',self.configs[-1],flush=True);return r
        return super().ask(*args,**kw)

def run(game,driver,dotnet,cxx,case):
    with tempfile.TemporaryDirectory(prefix='avz2-collect-native-') as td:
        td=Path(td);exe=td/'collector'
        cmd=[cxx,'-std=c++20','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'collect.cpp'),'-o',str(exe)]
        if case=='default':cmd.insert(1,'-DDEFAULT_COLLECT')
        subprocess.run(cmd,check=True)
        c=AuditedClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(td/'saves')],cwd=game,version=2)
        last=-100; samples=[]; acks=[]; first=None
        def trace(e):
            nonlocal last,first
            if e['kind']=='ack':acks.append(e)
            if e['kind']!='frame':return
            f=e['frame']
            if first is None:first=f; assert f['sun']==150 and not f['plants']
            if f['tick']-last<50:return
            last=f['tick'];s=c.ask('snapshot');status=c.ask('autocollect','status')
            assert s['ok'] and status['ok']; st=s['state']
            coins=[coin for coin in st.get('coins',[]) if coin['type'] in ('Sun','Smallsun','Largesun')]
            samples.append((s['tick'],st['sun'],coins,status))
            if len(samples)==1 or (len(samples)%5)==0:print('SAMPLE',s['tick'],st['sun'],coins,status['enabled'],status['scans'],status['attempted'],status['collected'],flush=True)
        try:
            assert 'autocollect' in c.ask('capabilities')['capabilities']
            result=host.run_live(c,str(exe),timeout=180,poll_interval=.04,max_frames=3000,trace=trace)
            final=c.ask('snapshot');state=c.ask('autocollect','status')
            assert final['active'] and final['state']['sun']>50 and len(final['state']['plants'])==1,final
            assert state['enabled'] is False and state['collected']>0,state
            assert all(e['result'] in ('configured','planted') for e in acks),acks
            assert len([e for e in acks if e['result']=='planted'])==1,acks
            expect=[(0,10,56),(1,10,56),(0,10,56),(1,10,56),(0,10,63)] if case=='explicit' else [(1,10,63|(1<<16)|(1<<22)),(0,10,63)]
            assert [a for a,b,r in c.configs]==expect,c.configs
            assert all(r.get('ok') and r['result']=='configured' for a,b,r in c.configs)
            # Default/explicit collector starts from truly empty pickup set.
            assert samples and not samples[0][2] and samples[0][3]['attempted']==0,samples[0]
            if case=='explicit':
                assert c.configs[1][1]['attempted']==c.configs[1][1]['collected']==c.configs[1][1]['scans']==0,c.configs[1]
                waiting=[s for s in samples if not s[3]['enabled'] and s[3]['collected']==0 and s[2]]
                assert waiting,'first disabled period never witnessed waiting natural sun'
                frozen=c.configs[2][1];after=c.configs[3][1]
                assert frozen['collected']>0 and after['collected']==frozen['collected'] and after['attempted']==frozen['attempted'] and after['scans']==frozen['scans'],(frozen,after)
                assert any(s[2] and not s[3]['enabled'] and s[3]['collected']==frozen['collected'] for s in samples), 'second disabled period did not witness a natural sun'
                assert state['collected']>after['collected'],(state,after)
            else:
                # No explicit SDK config or fake operation ack: only automatic host default enable/cleanup.
                assert result['requests']==1 and result['receipts']==1,result
                assert any(s[3]['enabled'] and not s[2] and s[3]['scans']>0 and s[3]['attempted']==0 for s in samples),'enabled empty scan not observed'
            success=[r for r in state['receipts'] if r['result']=='collected']
            assert success and all(r['type'] in (4,5,6) for r in success),state
            assert len({r['id'] for r in success})==len(success),success
            print('PASS native C++20 collector',case,'result',result,'first tick',first['tick'],'final tick',final['tick'],'sun',final['state']['sun'],'receipts',success,flush=True)
        except Exception:
            print('PARTIAL',case,'configs',c.configs,'recent samples',samples[-4:],'acks',acks,flush=True);raise
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('driver',type=Path);p.add_argument('dotnet');p.add_argument('--case',choices=['explicit','default','both'],default='both');p.add_argument('--cxx',default='g++')
    a=p.parse_args();os.environ.setdefault('DOTNET_PROCESSOR_COUNT','2');os.environ.setdefault('LP_NUM_THREADS','2');os.environ.setdefault('SDL_VIDEODRIVER','offscreen');os.environ.setdefault('SDL_AUDIODRIVER','dummy');os.environ.setdefault('ALSOFT_DRIVERS','null');os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1')
    for case in ('explicit','default') if a.case=='both' else (a.case,):run(a.game.resolve(),a.driver.resolve(),a.dotnet,a.cxx,case)
