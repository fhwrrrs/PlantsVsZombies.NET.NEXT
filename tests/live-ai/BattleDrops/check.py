from pathlib import Path
import sys,os,time,tempfile
import argparse,json,subprocess
parser=argparse.ArgumentParser(description="First-party disposable battle coverage via pvz_play (no real user's saves)")
parser.add_argument("--game-dir",type=Path,required=True);parser.add_argument("--driver",type=Path,required=True);parser.add_argument("--dotnet",default="dotnet");parser.add_argument("--out",type=Path,required=True)
a=parser.parse_args();game=a.game_dir.resolve();out=a.out.resolve()
if out.exists():raise ValueError("Output directory must be new; keep previous evidence.")
out.mkdir(parents=True);fixture_saves=out/"new-fixture"
play=Path(__file__).resolve().parents[3]/"tools"/"live-ai"/"pvz_play.py"
# QA launches this fixture instead of the normal game executable; it uses
# the same production live-v1 bridge, broker/mailbox and CLI on a real board.
# POSIX wrapper is generated only in new temporary output. Nothing enters release builds.
if os.name!="posix":raise SystemExit("Linux software-GL reference fixture only")
import shlex
wrapper=out/"launch-fixture"; driver=a.driver.resolve()
wrapper.write_text("#!/bin/sh\ncd "+shlex.quote(str(game))+"\nexec "+" ".join(shlex.quote(str(x)) for x in (a.dotnet,"exec","--runtimeconfig",game/"Lawn.runtimeconfig.json","--depsfile",game/"Lawn.deps.json",driver))+' "$@"\n');wrapper.chmod(0o700)
def call(argv,jsonl=True):
    cmd=[sys.executable,str(play),*(["--jsonl"] if jsonl else []),*map(str,argv)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=12)
    if not r.stdout:raise RuntimeError((r.returncode,r.stderr))
    return json.loads(r.stdout.splitlines()[0]) if jsonl else r.stdout
start=call(["start","--game",wrapper,"--saves",fixture_saves,"--exit-game-on-finish","--idle-seconds","90"]);assert start["ok"],start
session=start["session"];out=fixture_saves
def cmd(*args,jsonl=True):return call(["--session",session,*args],jsonl)
class Client:
    def state(self):return cmd("show")
    def control(self,owner):return cmd("control",owner)
    def finish(self,terminate=True):cmd("release")
    tail=()
c=Client()
for _ in range(200):
    if cmd("status").get("status")=="ready":break
    time.sleep(.1)
else:raise RuntimeError("broker startup failed: "+session)
def operator_request(_,req):
    return cmd("do",req["epoch"],req["snapshot"],req["id"],*(["--col100",req["col100"]] if "col100" in req else []))
seq=0
prev=''
def observe():
 global prev
 s=c.state()
 if s['phase']!=prev:
  print('PHASE',s['phase'],s.get('tick'),flush=True); prev=s['phase']
 return s
def wait(fn,secs=45):
 end=time.monotonic()+secs
 while time.monotonic()<end:
  v=fn()
  if v:return v
  time.sleep(.06)
 raise TimeoutError(f'waiting, last={prev} tail={list(c.tail)[-2:]}')
def act(k,pred=lambda a:True,extra={},ok=True):
 def seek():
  s=observe()
  if s['owner']!='ai':c.control('ai');return
  a=next((a for a in s['legal'] if a['kind']==k and pred(a)),None)
  if not a:return
  reply=operator_request(c,dict(op='act',epoch=s['epoch'],snapshot=s['snapshot'],id=a['id'],**extra))
  if reply.get('error')=='throttled':return
  assert reply.get('ok')==ok,(k,a,reply)
  return reply
 return wait(seek,18)
def selectdeck():
 wait(lambda:observe()['phase']=='chooser')
 for typ in [1,16,34,47,35,14,62,0,3]:
  ans=act('deck-pick',lambda a:a['type']==typ); assert ans.get('result')=='card-picked',ans
 ans=act('deck-start');assert ans.get('result')=='deck-started',ans
 wait(lambda:observe()['phase']=='playing')
def setup(op,row,col,typ,prior=None):
 global seq
 pp=out/('setup'+str(seq));tmp=out/'prep'
 tmp.write_text(f'{op} {row} {col} {typ}');tmp.rename(pp);ack=out/('ack'+str(seq))
 ackline=wait(lambda:ack.read_text() if ack.is_file() else None,10);seq+=1
 if prior is not None:assert f'priorcollected={prior}' in ackline,ackline
 fields=ackline.split(); h,total=map(int,fields[1].split('/'));assert h==total,ackline
 ids=[] if total==0 else [int(x) for x in fields[2].split(',')]
 return ids
try:
 c.control('ai');selectdeck()
 print('START MATRIX',flush=True);last=None
 for coin in (1,2,3,4,5,6,16,20):
  setup('plant',2,3,coin,last);q=act('plant',lambda a:a['type']==0 and (a['row'],a['col'])==(2,3));assert q['result']=='planted'
  setup('shovel',2,3,coin,0);q=act('shovel',lambda a:a['type']==0 and (a['row'],a['col'])==(2,3));assert q['result']=='shoveled'
  setup('fire',1,3,coin,0)
  if coin==1:
   visible=cmd("show",jsonl=False);assert "玉米炮" in visible and "掉落物" in visible and "发炮" in visible and "--col100" in visible,visible[-500:]
   (out.parent/"Chinese-CLI-example.txt").write_text(visible)
  q=act('fire-cob',lambda a:a['row']==1 and a['targetRow']==2,{'col100':842});assert q['result']=='fired'
  ids=setup('collect',2,4,coin,0);q=act('collect',lambda a:a['coinId']==ids[0]);assert q['result']=='collected';last=1
  print('PASS native overlap plant/shovel/fire + explicit collect',coin,flush=True)
 # Verify the actual engine projectile, not just ready -> firing transitions.
 native_log=Path(session)/"game.log"
 wait(lambda:"POOLQA impact" in native_log.read_text(errors="replace"),15)
 assert "POOLQA projectile" in native_log.read_text(errors="replace"), "no real projectile"
 setup('layer',3,5,16,last);s=c.state(); sh=[a for a in s['legal'] if a['kind']=='shovel' and (a['row'],a['col'])==(3,5)]
 assert {a['type'] for a in sh}=={0,30},sh
 q=act('shovel',lambda a:a['type']==30 and (a['row'],a['col'])==(3,5));assert q['result']=='shoveled'
 s=c.state();remain={p['type'] for p in s['p']['frame']['plants'] if (p['row'],p['col'])==(3,5)};assert remain=={0,16},remain
 q=act('shovel',lambda a:a['type']==0 and (a['row'],a['col'])==(3,5));assert q['result']=='shoveled'
 s=c.state();assert any(a['kind']=='shovel' and a['type']==16 and (a['row'],a['col'])==(3,5) for a in s['legal'])
 print('PASS layer identity',flush=True)
 ids=setup('plant',2,3,15,0);special=c.state()['p']['specialDrops'];assert any(x['id']==ids[0] and x['reason']=='interactive-drop-not-ordinary' for x in special),special
 q=act('plant',lambda a:a['type']==0 and (a['row'],a['col'])==(2,3),ok=False);assert q['result']=='special-drop-occluded',q
 setup('shovel',2,3,15,0);q=act('shovel',lambda a:a['type']==0 and (a['row'],a['col'])==(2,3),ok=False); assert not q['ok'],q
 setup('fire',1,3,15,0);q=act('fire-cob',lambda a:a['row']==1 and a['targetRow']==2,ok=False);assert q['result']=='cob-source-occluded',q
 setup('target-special',1,3,15,0);q=act('fire-cob',lambda a:a['row']==1 and a['targetRow']==2,{'col100':842},ok=False);assert q['result']=='cob-target-occluded',q
 ids=setup('plant',2,3,8,0);q=act('plant',lambda a:a['type']==0 and (a['row'],a['col'])==(2,3),ok=False);assert q['result']=='special-drop-occluded'
 ids=setup('end-award',2,4,8,0);s=c.state();assert s['phase']=='award-on-board'  and not any(a['kind'] in ('plant','shovel','fire-cob','collect') for a in s['legal']),s.get('phase')
 assert s['p']['award']['id']==ids[0] and s['p']['award']['reason']=='explicit-collect-award'
 q=act('collect-award',lambda a:a['coinId']==ids[0]);assert q['result']=='award-collected',q
 print('PASS protected cases & isolated reward',flush=True)
finally:c.finish(terminate=True)
