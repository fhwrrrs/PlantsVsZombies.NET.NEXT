"""New mapper output through actual NEXT GL native game, isolated existing QA driver."""
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
sys.path.insert(0,str(SDK))
from check import wait
host_spec=importlib.util.spec_from_file_location('source_map_v2_host',SDK/'host.py')
host=importlib.util.module_from_spec(host_spec);host_spec.loader.exec_module(host)
spec=importlib.util.spec_from_file_location('cob_trace',ROOT/'tests/machine-control/CobSmoke/check.py')
trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)

def run(game,driver,dotnet):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix='avz37-native-source-map-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted';source=HERE/'live_input.cpp';out=tmp/'mapped';manifest=tmp/'map.json'
        original=source.read_bytes()
        # Exercise the user-facing CLI, not only its in-process Python helper.
        # Explicit review/partial for known semantic adaptations returns 2.
        cli=subprocess.run([sys.executable,str(SDK/'source_map.py'),str(source),'--adapt-observations',
                            '--write-partial','--out',str(out),'--report',str(manifest)],capture_output=True,text=True)
        assert cli.returncode==2 and manifest.is_file(),(cli.returncode,cli.stderr)
        summary=json.loads(manifest.read_text(encoding='utf-8'))
        assert summary['status']=='requires-review' and summary['output_written'] and len(summary['files'])==1,summary
        report=summary['files'][0];src=out/source.name
        assert len(report['edits'])==6 and not report['findings'],report
        assert source.read_bytes()==original and hashlib.sha256(original).hexdigest()==report['input_sha256']
        assert hashlib.sha256(src.read_bytes()).hexdigest()==report['output_sha256']
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(src),'-o',str(exe)],check=True)
        print('MAPQA authored converted SHA',report['input_sha256'],report['output_sha256'],'mappings',len(report['edits']),flush=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            deck=[1,16,3,30,14,62,35,36,0]
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            frames=[];changes=[];acks=[];rounds=[]
            def record(r):
                if r['kind']=='frame':frames.append((r['frame']['tick'],time.monotonic()))
                elif r['kind']=='script-pace':changes.append((r['tick'],r['milli']));assert r['hostOnly'];print('MAPQA requested pace',r,flush=True)
                elif r['kind']=='input-wire':
                    for line in r['records']:
                        if line.startswith('SURVROUND '):rounds.append(int(line.split()[1]))
                elif r['kind']=='ack':acks.append(r);print('MAPQA native ack',r,flush=True)
            res=host.run_live(c,exe,timeout=110,poll_interval=.002,max_frames=100,trace=record,exact_sync=True,script_pace=True,survival_round=True,fight_hooks=True)
            ticks=[x[0] for x in frames];assert len(ticks)==41 and ticks==list(range(ticks[0],ticks[0]+41)),ticks
            assert set(rounds)=={0} and len(rounds)==41
            assert changes==[(None,100),(ticks[0]+20,2000)],changes
            assert len([x for x in acks if x['result']=='planted'])==1,acks
            slow=frames[20][1]-frames[0][1];fast=frames[40][1]-frames[20][1]
            assert slow>=1.9 and fast<slow*.65,(slow,fast)
            print('PASS mapped native visible round and requested host pace; actual contiguous updates',ticks[0],ticks[-1],'timing',slow,fast,res,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
