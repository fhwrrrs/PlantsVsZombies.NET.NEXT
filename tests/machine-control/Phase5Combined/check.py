"""Compile the actual worker and replay all four phase-five extensions together."""
import importlib.util,os,pathlib,sys,subprocess,tempfile
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt';sys.path.insert(0,str(SDK))
import host as h, research_replay as rr
f=dict(epoch=2,tick=100,wave=1,waveStart=100,confirmedNextWaveIn=None,sun=1000,rows=6,scene=2,enemiesHidden=False,seeds=[dict(slot=1,type=0,ready=True,cooldown=0,active=True,initialCd=0,elapsedCd=0)],plants=[],zombies=[dict(id=11,type=23,row=5,x=500,hp=3000,existTime=10,slowCountdown=3,freezeCountdown=2,fixationCountdown=1,ordinate=420,state=70,stateCountdown=None,circulationRate=.5,geometry=dict(attackAbscissa=-29,attackWidth=70,bulletAbscissa=36,hurtWidth=42,effectiveAttackLeft=471,effectiveAttackWidth=70,effectiveHurtLeft=536,effectiveHurtWidth=42))],placeItemsHidden=False,placeItems=[],plantReject=dict(available=True,rows=[dict(type=0,cells='0'+'?'*53)]),gridCooldown=dict(columns='100000000',cells=[dict(row=1,col=1,ice=220,crater=100)]))
w=list(h._encode(f,[],True,True,True,grid_cooldown=True,zombie_state=True,zombie_geometry=True,plant_reject=True))
assert w[-8:]==['ZS 11 420 70 -1 0.5','ZGEOM 1','ZG 11 1 -29 70 36 42 471 70 536 42','REJECT 1','PR 0 '+'0'+'?'*53,'GRIDCD 100000000 1','GC 1 1 220 100','END']
rr.Sequence().input(w)
with tempfile.TemporaryDirectory() as tmp:
    exe=pathlib.Path(tmp)/'runner'
    subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'runner.cpp'),'-o',str(exe)],check=True)
    for roster,chooser,version in ((False,False,13),(True,False,14),(True,True,15)):
        env=dict(os.environ,PVZ_AVZ2_PLACE_ITEMS='1',PVZ_AVZ2_SEED_CD='1',PVZ_AVZ2_ZOMBIE_DETAIL='1',PVZ_AVZ2_ZSTATE='1',PVZ_AVZ2_ZOMBIE_GEOMETRY='1',PVZ_AVZ2_PLANT_REJECT='1',PVZ_AVZ2_GRID_COOLDOWN='1',PVZ_AVZ2_ROSTER=str(int(roster)),PVZ_AVZ2_SELECT_CARDS=str(int(chooser)))
        rows=(['ROSTER '+'0'*33] if roster else [])+w
        if roster:rows[0]='ROSTER '+'1'+'0'*32
        p=subprocess.run([str(exe)],input='\n'.join(rows)+'\n',env=env,capture_output=True,text=True)
        assert p.returncode==0 and p.stdout==f'READY {version}\n'+('DECK 0\n' if chooser else '')+'DONE\n',(p.stdout,p.stderr)
    file=pathlib.Path(tmp)/'case.jsonl'
    r=rr.Recorder(file);r(dict(kind='input-wire',records=w));r(dict(kind='output-wire',records=['DONE']));r.close(success=True)
    assert rr.replay(file,exe)['ok']
print('PASS combined READY13/14/15 and offline recorded replay with all zombie/public-grid/rejection fields preserved')
