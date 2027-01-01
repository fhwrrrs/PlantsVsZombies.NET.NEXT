import sys,os,json,subprocess
from pathlib import Path
d=Path(sys.argv[1]).resolve(strict=True);b=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(b/'tools/avz-next/v2rt'),str(b/'tools/machine-control')]
import host
def node(id,slot,count,ordinal,row=2,state=True,eligible=True,proof=1058):
 return dict(id=id,slot=slot,ordinal=ordinal,countdown=count,state2=state,eligible=eligible,row=row,col=9,proof=proof)
def run_host(nodes,wrong_ack=False,stale=False,mismatch=False,duplicate=False):
 owners=[{k:v for k,v in x.items() if k not in ('slot','proof')} for x in nodes]
 entries=[[x['id'],x['slot'],14,x['row'],x['col']] for x in nodes]
 selected=min((x for x in nodes if x['state2']),key=lambda x:x['slot'],default=None)
 if selected:
  ident,r,c,pt,cd=(selected[k] for k in ('id','row','col','proof','countdown'))
  status='eligible' if 7<=cd<=13 else 'outside-tolerance'
 else:ident=r=c=pt=cd=-1;status='no-candidate'
 requests={77:(700,pt,14,r,c)} if pt>=0 else {}
 if duplicate:requests[78]=(701,pt,14,r,c)
 calls=[]
 def ask(*a):
  calls.append(a)
  if a[:2]==('sync','status'):return dict(ok=True,held=True,epoch=2,tick=1148)
  if a[:2]==('avz-debug-ash-timing','inspect'):return dict(ok=True,profile='private-original-ash-inspect-v2',type=14,epoch=2,tick=1148,owners=owners)
  if a[0]=='ack':return dict(ok=True,id=a[1],observedTick=pt,result='seed-not-ready' if wrong_ack else 'planted')
  q=dict(ok=True,epoch=2,tick=1148,type=14,row=1,col=9,id=2251,target=1158,status=status,selectedId=ident,selectedRow=r,selectedCol=c,proofTick=pt,before=cd,after=cd)
  if a[:2]==('avz-debug-ash-timing','inspect-delayed'):
   if mismatch:q['selectedId']=9999
   return q
  assert a[:2]==('avz-debug-ash-timing','apply-delayed')
  assert a[-3:]==(ident,pt,cd),a
  if status=='eligible':q.update(status='corrected',after=10)
  return q
 try:return host._delayed_ash_resolution(ask,2,1148,14,1,9,2251,1158,certified_slots=dict(epoch=3 if stale else 2,tick=1148,complete=True,entries=entries),ash_requests=requests),calls
 except Exception:
  assert not any(a[:2]==('avz-debug-ash-timing','apply-delayed') for a in calls)
  raise
cases=[('none',[],('no-candidate',-1,-1,-1)),('not-state2',[node(2252,64,10,0,state=False)],('no-candidate',-1,-1,-1))]
for cd in (6,7,10,13,14):
 status='corrected' if 7<=cd<=13 else 'outside-tolerance'
 cases.append(('boundary-'+str(cd),[node(2252,64,cd,1),node(2253,65,10,0)],(status,2252,cd,10 if status=='corrected' else cd)))
# Native list ordering must remain valid even when its ordinals invert original slot:
for name,nodes,expect in cases:
 nodes.sort(key=lambda x:x['ordinal'])
 result,calls=run_host(nodes);assert result[:4]==expect,(name,result)
 print(json.dumps(dict(test=name,host=result[:4],nativeApply=sum(a[:2]==('avz-debug-ash-timing','apply-delayed') for a in calls))))
for name,kw in [('wrong-ack',dict(wrong_ack=True)),('stale-slots',dict(stale=True)),('native-selection-mismatch',dict(mismatch=True)),('duplicate-ack',dict(duplicate=True))]:
 try:run_host([node(2252,64,7,0)],**kw)
 except (ValueError,RuntimeError) as e:print(json.dumps(dict(test=name,refused=str(e))))
 else:raise AssertionError(name)
env=dict(os.environ,PVZ_AVZ2_ORIGINAL_ASH_TIMING='1')
for name,nodes,expect in cases:
 status,ident,count,after=expect
 mode='corrected' if status=='corrected' else 'normal'
 inp=f'ASH_DELAYED_RESULT 2 1058 49 registered-observation 2251 -1 -1\nASH_DELAYED_RESULT 2 1148 49 {status} {ident} {count} {after}\n'.replace('\\n','\n')
 r=subprocess.run([str(d/('delayed-test.exe' if os.name=='nt' else 'delayed-test')),mode],input=inp,text=True,capture_output=True,env=env,timeout=8)
 assert r.returncode==0 and 'TEST_DONE' in r.stdout and 'ASH_DELAYED_RESOLVE 49 14 1 9 2251 1158' in r.stdout,(name,r.returncode,r.stdout,r.stderr)
 print(json.dumps(dict(test=name,sdkExit=r.returncode,stdout=r.stdout,stderr=r.stderr)))
for mode in ('noack','cross','bad-effect'):
 inp='ASH_DELAYED_RESULT 2 1058 49 registered-observation 2251 -1 -1\nASH_DELAYED_RESULT 2 1148 49 corrected 2252 7 10\n'.replace('\\n','\n')
 r=subprocess.run([str(d/('delayed-test.exe' if os.name=='nt' else 'delayed-test')),mode],input=inp,text=True,capture_output=True,env=env,timeout=8);assert r.returncode==3,(mode,r.stdout,r.stderr)
 print(json.dumps(dict(test=mode,sdkExit=r.returncode,stdout=r.stdout,stderr=r.stderr)))
r=subprocess.run([str(d/('delayed-test.exe' if os.name=='nt' else 'delayed-test')),'other'],input='ASH_DELAYED_RESULT 2 1058 49 registered-observation 2251 -1 -1\nASH_DELAYED_RESULT 2 1148 49 no-candidate -1 -1 -1\n'.replace('\\n','\n'),text=True,capture_output=True,env=env,timeout=8)
assert r.returncode==0,(r.stdout,r.stderr)
print(json.dumps(dict(test='unrelated-same-type-at-call-not-bound',sdkExit=r.returncode,stdout=r.stdout,stderr=r.stderr)))