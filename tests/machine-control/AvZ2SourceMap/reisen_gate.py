"""Strict source-only audit of the historical Reisen default/DEMO gate.
Reads the pinned user/reference archive, never executes a third-party binary.
"""
import hashlib,json,pathlib,re,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt';sys.path.insert(0,str(SDK))
import source_map as m

def audit(archive,report):
 with zipfile.ZipFile(archive) as z:
  suffix='/reisen__fe_24/reisen__fe_24.cpp';matches=[n for n in z.namelist() if n.endswith(suffix)];assert len(matches)==1,matches
  members=[n for n in z.namelist() if pathlib.PurePosixPath(n).parent==pathlib.PurePosixPath(matches[0]).parent and pathlib.PurePosixPath(n).suffix.lower() in m.EXTENSIONS]
  assert members==matches,members
  original=z.read(matches[0]).decode('utf-8')
 context=m.verify_private_reisen_context({'reisen__fe_24.cpp':original});assert context==frozenset(m.PRIVATE_REISEN_GROUP.values())
 opts=dict(adaptations=True,private_compat=True,private_maid=True,private_reisen_context=context)
 baseline,old=m.convert(original,**opts);guarded,new=m.convert(original,**opts,reisen_default_demo_only=True)
 assert [f['code'] for f in old['findings'] if f['level']=='blocked']==['unsaved-return']
 assert new['status']=='requires-review' and not any(f['level']=='blocked' for f in new['findings'])
 assert new['reisen_supported_modes']==['default','DEMO'] and new['reisen_hard_rejected_modes']==['TEST']
 guards=[e for e in new['edits'] if e['rule']=='reisen-default-demo-compile-gate'];assert len(guards)==4
 unguarded=guarded
 for e in guards:assert unguarded.count(e['replacement'])==1;unguarded=unguarded.replace(e['replacement'],'',1)
 assert unguarded==baseline
 assert [e for e in new['edits'] if e['rule']!='reisen-default-demo-compile-gate']==old['edits']
 assert all(a==b or (a['code']==b['code']=='unsaved-return' and a['level']=='blocked' and b['level']=='review-required') for a,b in zip(old['findings'],new['findings']))
 bad=[dict(opts,private_maid=False),dict(opts,private_reisen_context=frozenset(m.PRIVATE_REISEN_LATEST.values())),dict(opts,private_reisen_context=frozenset()),dict(opts,adaptations=False)]
 for options in bad:
  try:m.convert(original,**options,reisen_default_demo_only=True)
  except ValueError:pass
  else:raise AssertionError('invalid opt-in context accepted')
 try:m.convert(original+'\n',**opts,reisen_default_demo_only=True)
 except ValueError:pass
 else:raise AssertionError('altered source accepted')
 proofs=[];negative=[]
 with tempfile.TemporaryDirectory(prefix='reisen-gate-compile-only-') as t:
  t=pathlib.Path(t);src=t/'reisen__fe_24.cpp';dest=t/'linked-not-executed';header=t/'forced-test.h';header.write_text('#define TEST 0\n')
  for std in ('c++20','c++23'):
   cmd=['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include')]
   for mode,defines in [('default',[]),('DEMO',['-DDEMO'])]:
    args=cmd+defines;src.write_bytes(baseline.encode('utf-8'));a=subprocess.run(args+['-E','-P',str(src)],capture_output=True,timeout=120,check=True).stdout
    src.write_bytes(guarded.encode('utf-8'));b=subprocess.run(args+['-E','-P',str(src)],capture_output=True,timeout=120,check=True).stdout
    assert a==b,(std,mode,len(a),len(b))
    # The SDK diagnostic string mentions ABackToMain(false); reject only an actual code call.
    for line in b.decode('utf-8').splitlines():
     if 'ABackToMain' in line and 'false' in line:
      code=m.lex(line)
      assert not any(m.match_at(code,i,'ABackToMain ( false )') for i in range(len(code))),(std,mode,line)
    assert not re.search(rb'\bcompletedFlags\b|\bloadCount\b',b),(std,mode)
    result=subprocess.run(args+['-fsyntax-only',str(src)],capture_output=True,text=True,timeout=120);assert result.returncode==0,result.stderr
    link=subprocess.run(args+[str(SDK/'entry.cpp'),str(src),'-o',str(dest)],capture_output=True,text=True,timeout=120);assert link.returncode==0 and dest.is_file(),link.stderr
    proofs.append(dict(standard=std,mode=mode,preprocessedSha256=hashlib.sha256(a).hexdigest(),identical=True,syntax=True,linked=True,executed=False));print('PASS',std,mode,'preprocessing identical, strict syntax/link no execution',flush=True)
   for label,flags in [('TEST',['-DTEST']),('TEST=0',['-DTEST=0']),('TEST+DEMO',['-DTEST=1','-DDEMO']),('forced-header',['-include',str(header)])]:
    src.write_bytes(guarded.encode('utf-8'));q=subprocess.run(cmd+flags+['-fsyntax-only',str(src)],capture_output=True,text=True,timeout=120)
    assert q.returncode!=0 and 'PVZ_NEXT_REISEN_TEST_UNSUPPORTED' in q.stderr,(std,label,q.stderr)
    negative.append(dict(standard=std,macro=label,hardRejected=True,diagnostic='PVZ_NEXT_REISEN_TEST_UNSUPPORTED'));print('HARD REJECT',std,label,flush=True)
 payload=dict(originalSha256=m.DIGEST(original),baselineSha256=m.DIGEST(baseline),guardedSha256=m.DIGEST(guarded),exactReverse=True,originalUnchanged=True,guardCount=len(guards),invalidContextRejected=len(bad)+1,proof=proofs,negative=negative,externalExecuted=0,compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],findings=new['findings'],runtimeCompatibilityClaim=False)
 pathlib.Path(report).write_text(json.dumps(payload,indent=2,ensure_ascii=False))
if __name__=='__main__':audit(*sys.argv[1:])
