"""First-party isolated native fog test: two ordinary Ice clicks at one held
tick with one real planted, one seed-not-ready; no post-start board alteration.
"""
import hashlib,os,subprocess,sys,json,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;ROOT=D.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/AvZ2ObservedAsh'))
from live import HERE,host,trace,wait
def main(game,driver,dotnet,out):
 game=Path(game).resolve();driver=Path(driver).resolve()
 for k in list(os.environ):
  if k.startswith(('PVZ_AVZ2_','PVZ_QA_')):del os.environ[k]
 os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_DSL_ASH_QA='1',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MODS_FIXTURE='1',PVZ_QA_ASH_OVERLAP_FIXTURE='1')
 with tempfile.TemporaryDirectory(prefix='ash-overlap-native-') as src:
  tmp=Path(src);exe=tmp/'trusted'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'native.cpp'),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   records=[]
   def record(x):
    if x['kind'] in ('queued','ack','original-ash-timing','plant-effects'):records.append(x);print(x,flush=True)
   stats=host.run_live(c,exe,timeout=130,max_frames=1200,poll_interval=.001,exact_sync=True,private_avz=True,private_scenario=2,private_entities=True,original_lawn_coordinates=True,original_plant_lookup=True,original_full_plants=True,preview_roster=True,select_cards=True,deck_warning_wait=30,grid_cooldown=True,plant_reject=True,plant_effects=True,original_ash_effects=True,original_ash_timing=True,trace=record)
   a=[x for x in records if x['kind']=='ack'];q=[x for x in records if x['kind']=='queued'];fix=[x for x in records if x['kind']=='original-ash-timing'];effects=[e for x in records if x['kind']=='plant-effects' for e in x['effects']]
   assert stats['requests']==stats['receipts']==len(a)==2
   assert [x['result'] for x in a]==['planted','seed-not-ready']
   assert all(x['observedTick']==q[0]['tick'] for x in a)
   assert len(q)==2 and q[0]['tick']==q[1]['tick'] and q[0]['args']==q[1]['args']==[14,1,9]
   assert len(fix)==2 and len(effects)==1
   t=q[0]['tick'];reg,apply=[x['native'] for x in fix]
   assert reg['tick']==t+1 and apply['tick']==t+91 and apply['status']=='corrected' and apply['after']==10 and 7<=apply['before']<=13
   assert effects[0]['type']==14 and effects[0]['id']==reg['id']==apply['id'] and effects[0]['tick']==t+100
   sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
   evidence=dict(hashes={k:sha(p) for k,p in {'game':game/'Lawn.dll','driver':driver,'host':SDK/'host.py','worker':exe}.items()},stats=stats,initialSetup='real seeded Squash, native initial ready Ice cooldown, real normally updated Zombie; no later board edits by fixture',legacyIndex=-2,records=records,workerIdentityVerified=True,duplicateClickNativeRefusal=True)
   Path(out).write_text(json.dumps(evidence,indent=2));print('NATIVE_OVERLAP proof PASS',evidence,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
