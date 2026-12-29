"""Pinned source metadata-only gate checks. No third-party source execution."""
import hashlib,importlib.util,json,pathlib,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('source_map_gate',SDK/'source_map.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
P=pathlib.Path(sys.argv[1]);result={};prefix='AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f/tutorial/scripts/'
with zipfile.ZipFile(P) as z:
 files={n[len(prefix):]:z.read(n).decode('utf-8') for n in z.namelist() if n.startswith(prefix) and n.endswith(('.cpp','.h','.hpp'))}
 groups={}
 for n,text in files.items():groups.setdefault(str(pathlib.PurePosixPath(n).parent),{})[pathlib.PurePosixPath(n).name]=text
 for folder,g in groups.items():
  risks=[(n,e) for n,s in g.items() for e in m.inspect_legacy_file_effects(s)];context=m.verify_legacy_save_context(g)
  if not risks:
   assert not context,folder;result[folder]={'active_file_effects_detected':False};continue
  assert context and len(context)==len(g),folder
  calls=[(n,e['direction'],e['line']) for n,e in risks if e['kind']=='exact-copy-form'];assert [e[1] for e in calls]==['capture','restore'],(folder,calls)
  src=next(n for n,e in risks if e['kind']=='exact-copy-form')
  text=g[src];guarded,report=m.convert(text,True,legacy_save_context=context)
  assert guarded.startswith('#error ') and report['legacy_file_output_forbidden'] and not report['legacy_copy_retained_for_compile_audit']
  plan=report['legacy_ring_candidate_plan'];assert not plan['runtime_rewrite'] and not plan['slot_mapping_verified'] and not plan['complete_round_test'] and plan['status'].startswith('blocked-')
  assert plan['capture']['line']==calls[0][2] and plan['restore']['line']==calls[1][2]
  assert plan['flag_counter']['initial']==(-2 if src.startswith('shallow_') else 2020 if src.startswith('pokey8') else 0)
  assert not m.legacy_ring_candidate_plan(text+'\n// modified',True)

  assert report['input_sha256']==hashlib.sha256(text.encode('utf-8')).hexdigest() and report['status']=='blocked'
  guard=next(e for e in report['edits'] if e['rule']=='legacy-file-effects-compile-gate');assert guard['start']==guard['end']==0 and guard['original_sha256']==m.DIGEST('')
  audited,r=m.convert(text,True,legacy_save_context=context,compile_audit_only=True)
  assert not audited.startswith('#error ') and r['legacy_copy_retained_for_compile_audit'] and r['legacy_file_output_forbidden'] and r['status']=='blocked'
  changed=dict(g);changed[src]+='\n// changed group\n';assert not m.verify_legacy_save_context(changed)
  if len(g)>1:
   other=next(n for n in g if n!=src); modified_header=dict(g);modified_header[other]+='\n// changed header\n';assert not m.verify_legacy_save_context(modified_header)
   incomplete,rr=m.convert(text,True,legacy_save_context=frozenset([m.DIGEST(text)]),compile_audit_only=True);assert incomplete.startswith('#error ') and not rr['legacy_copy_retained_for_compile_audit']
  bad,bad_report=m.convert(changed[src],True,legacy_save_context=context,compile_audit_only=True)
  assert bad.startswith('#error ') and not bad_report['legacy_copy_retained_for_compile_audit']
  with tempfile.TemporaryDirectory(prefix='legacy-save-gate-') as td:
   tmp=pathlib.Path(td);input_dir=tmp/'input';input_dir.mkdir();dest=tmp/'out'
   for n,s in g.items():(input_dir/n).write_bytes(s.encode('utf-8'))
   base=[sys.executable,str(SDK/'source_map.py'),str(input_dir),'--adapt-observations']
   for args in (['--out',str(dest)],['--out',str(dest),'--write-partial']):
    proc=subprocess.run(base+args,capture_output=True,text=True,timeout=20);assert proc.returncode==2 and not dest.exists(),(folder,proc.stderr)
    meta=json.loads(proc.stdout);assert meta['legacy_file_output_forbidden'] and not meta['output_written']
   audit=subprocess.run(base+['--compile-audit-only'],capture_output=True,text=True,timeout=20);assert audit.returncode==2 and not dest.exists()
   meta=json.loads(audit.stdout);assert meta['legacy_save_group_verified'] and meta['compile_audit_only'] and meta['legacy_file_output_forbidden'] and any(f['legacy_copy_retained_for_compile_audit'] for f in meta['files'])
   bad_combo=subprocess.run(base+['--compile-audit-only','--out',str(dest)],capture_output=True,text=True,timeout=20);assert bad_combo.returncode==2 and not dest.exists()
   for n,s in g.items():assert (input_dir/n).read_bytes()==s.encode('utf-8')
   (input_dir/src).write_bytes(changed[src].encode('utf-8'))
   bad_group=subprocess.run(base+['--compile-audit-only'],capture_output=True,text=True,timeout=20);assert bad_group.returncode==2 and 'complete exact pinned' in bad_group.stderr and not dest.exists()
   single=base.copy();single[2]=str(input_dir/src)
   q=subprocess.run(single+['--out',str(dest),'--write-partial'],capture_output=True,text=True,timeout=20);assert q.returncode==2 and not dest.exists()
  result[folder]=dict(active_file_effects_detected=True,copy_directions=calls,legacy_save_group_verified=True,default_compile_guard=True,default_output_refused=True,partial_output_refused=True,compile_audit_report_only=True,tampered_rejected=True,source_unchanged=True)
assert sum(r['active_file_effects_detected'] for r in result.values())==5 and sum(n.endswith('.cpp') for n in files)==14 and len(result)==13
for text in ('AGetMainObject()->MPtr(0x160)->MRef<int>(0x6C); std::filesystem::copy(a,b);','void f(){std::filesystem::remove(p);}','namespace fs=std::filesystem; void f(){fs::copy(a,b);}','void f(){std::ofstream f(path);}','void f(){CopyFileA(a,b,false);}','void f(){std::rename(a,b);}','const char* p="game1_13.dat";'):
 out,r=m.convert(text,True,compile_audit_only=True);assert out.startswith('#error ') and r['legacy_file_output_forbidden'] and not r['legacy_copy_retained_for_compile_audit']
for text in ('// std::filesystem::copy(x,y);\nint x;','const char* s="std::filesystem::copy(x,y);";','/* fopen(\"game1_13.dat\"); */ int x;'):
 out,r=m.convert(text);assert out==text and not r['legacy_file_output_forbidden']
# Existing partial migration remains available for nonfilesystem unknowns.
with tempfile.TemporaryDirectory(prefix='partial-map-safe-regression-') as td:
 tmp=pathlib.Path(td);source=tmp/'source';source.mkdir();s=source/'sample.cpp';s.write_text('aReplay.StartPlay();');dest=tmp/'out'
 proc=subprocess.run([sys.executable,str(SDK/'source_map.py'),str(source),'--write-partial','--out',str(dest)],capture_output=True,text=True,timeout=20)
 assert proc.returncode==2 and (dest/'sample.cpp').is_file()
pathlib.Path(sys.argv[2]).write_text(json.dumps(dict(groups=result,blocked_groups=5,other_groups=8,other_samples=9,unknown_file_api_negative=7,comments_literals_regression=3,third_party_executed=0),ensure_ascii=False,indent=2))
print('LEGACY SAVE GATE PASS 5 pinned groups / 10 exact active copy operations, 9 other sample inputs (8 source directories) no detected file risks, default and partial outputs blocked, audit report only, tamper and unknown operations rejected, no third-party execution',flush=True)
