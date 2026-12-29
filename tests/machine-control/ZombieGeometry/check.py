"""Self-written ordinary geometry parser and SDK regression; no original code executes."""
import importlib.util, os, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]; SDK=ROOT/'tools/avz-next/v2rt'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
h=load('zgeom_host',SDK/'host.py'); rp=load('zgeom_replay',SDK/'research_replay.py')
def frame():
    return dict(kind='full',epoch=1,tick=10,wave=1,waveStart=10,confirmedNextWaveIn=None,rows=6,scene=2,sun=50,active=True,complete=True,enemiesHidden=False,seeds=[],plants=[],zombies=[dict(id=11,type=0,row=2,x=500.9,hp=200,existTime=10,slowCountdown=0,freezeCountdown=0,fixationCountdown=0,geometry=dict(attackAbscissa=-29,attackWidth=70,bulletAbscissa=36,hurtWidth=42,effectiveAttackLeft=471,effectiveAttackWidth=70,effectiveHurtLeft=536,effectiveHurtWidth=42))])
def main():
    f=frame(); converted=list(h._encode(f,[],zombie_detail=True,zombie_geometry=True));legacy=list(h._encode(f,[]));assert converted[-5:]==['ZDETAIL 1','ZD 11 10 0 0 0','ZGEOM 1','ZG 11 1 -29 70 36 42 471 70 536 42','END']; assert legacy[-1]=='END' and all(not x.startswith('ZG') for x in legacy)
    assert rp.Sequence().input(converted)==(1,10)
    for x in ['ZG 11 1 -29 -1 36 42 471 70 536 42','ZG 44 1 -29 70 36 42 471 70 536 42','ZG 11 0 -29 0 0 0 0 0 0 0','ZG 11 1 -4097 70 36 42 471 70 536 42']:
        try:rp.Sequence().input(converted[:-2]+[x,'END']);raise AssertionError(x)
        except ValueError:pass
    for mutate in (lambda x:x['zombies'][0]['geometry'].update(attackWidth=-1),lambda x:x['zombies'][0]['geometry'].pop('hurtWidth'),lambda x:x.update(enemiesHidden=True),lambda x:x.update(scene=3)):
        x=frame();mutate(x)
        try:list(h._encode(x,[],zombie_geometry=True));raise AssertionError(x)
        except ValueError:pass
    unknown=frame();unknown['zombies'][0]['geometry']=None;unknown=list(h._encode(unknown,[],zombie_geometry=True));assert unknown[-2]=='ZG 11 0 0 0 0 0 0 0 0 0'
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/'sdk';subprocess.run(['g++','-std=c++20','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(exe)],check=True)
        for records,mode in ((converted,'present'),(legacy,'legacy'),(unknown,'unknown')):
            env=dict(os.environ,PVZ_AVZ2_ZOMBIE_GEOMETRY='1',ZGEOM_CASE=mode)
            r=subprocess.run([str(exe)],input='\n'.join(records)+'\n',capture_output=True,text=True,env=env,check=True);assert r.stdout=='READY 11\nDONE\n',r
        bad=converted[:-2]+['ZG 44 1 -29 70 36 42 471 70 536 42','END'];r=subprocess.run([str(exe)],input='\n'.join(bad)+'\n',capture_output=True,text=True,env=dict(os.environ,PVZ_AVZ2_ZOMBIE_GEOMETRY='1'));assert r.returncode==2,r
        rec=rp.Recorder(Path(td)/'geometry.jsonl');rec(dict(kind='input-wire',records=converted));rec(dict(kind='output-wire',records=['DONE']));rec.close(success=True)
        before=os.environ.get('ZGEOM_CASE');os.environ['ZGEOM_CASE']='present'
        try:
            replay=rp.replay(Path(td)/'geometry.jsonl',exe,timeout=10);assert replay['ok'] and replay['framesCompared']==1,replay
        finally:
            if before is None:os.environ.pop('ZGEOM_CASE',None)
            else:os.environ['ZGEOM_CASE']=before
    print('PASS wire: local signed offsets, widths, native effective distinct, legacy/unknown fail-closed, hidden and malformed rejected, READY11')
if __name__=='__main__':main()
