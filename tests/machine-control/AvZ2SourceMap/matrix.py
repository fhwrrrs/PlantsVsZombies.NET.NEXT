"""Pinned public original migration matrix: compiler and linker only, NEVER execute.
Source data remain in a temporary directory outside the product repository.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import zipfile
ROOT=Path(__file__).resolve().parents[3]
SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(SDK))
import source_map
PIN='AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f/tutorial/scripts/'
ALLOW={'avz.h','iomanip','unordered_map','vector','cstdlib','algorithm','array','dsl/shorthand.h','mod/mod.h','SetZombiesPlus/main.h',
       'GetZombieAbscissa.h','PlantOperator.h','TickPlanterPlus.h','judge.h','processor.h'}
old=json.loads(Path(sys.argv[2]).read_text())
with zipfile.ZipFile(sys.argv[1]) as z:
    sources={n[len(PIN):]:z.read(n) for n in z.namelist() if n.startswith(PIN) and n.endswith(('.cpp','.h','.hpp'))}
assert len(old)==14==sum(n.endswith('.cpp') for n in sources)
for row in old:assert hashlib.sha256(sources[row['script']]).hexdigest()==row['sha256'],row['script']
for name,data in sources.items():
    assert PurePosixPath(name).name and '..' not in PurePosixPath(name).parts
    for include in re.findall(rb'(?m)^\s*#\s*include\s*[<"]([^>"]+)[>"]',data):
        assert include.decode() in ALLOW,(name,include)

def audit(row):
    name=row['script'];folder=PurePosixPath(name).parent
    with tempfile.TemporaryDirectory(prefix='avz-source-map-compile-only-') as tmp:
        t=Path(tmp);edits=[];findings=[];hashes=[]
        group={PurePosixPath(n).name:data.decode("utf-8") for n,data in sources.items() if PurePosixPath(n).parent==folder}
        legacy_context=source_map.verify_legacy_save_context(group)
        legacy_effects=[]
        context=source_map.verify_unused_replay_context(group) if '--exclude-unused-replay-debug' in sys.argv[4:] else frozenset()
        motion_context=source_map.verify_private_motion_context(group) if "--private-motion-estimate" in sys.argv[4:] else frozenset()
        reisen_context=source_map.verify_private_reisen_context(group) if "--private-reisen-scenario" in sys.argv[4:] else frozenset()
        hud_context=source_map.verify_original_hud_context(group) if "--original-hud-map" in sys.argv[4:] else frozenset()
        preprocessor_verified=False
        if context:
            # Verify exact standalone compile context after ordinary source maps,
            # but before removing the unused debug function: preprocessing must
            # succeed and expose exactly one Replay token (its definition).
            for file,text in group.items():
                mapped,_=source_map.convert(text,True,private_compat='--private-compat-observations' in sys.argv[4:],legacy_save_context=legacy_context,compile_audit_only=True)
                (t/file).write_bytes(mapped.encode("utf-8"))
            audit=subprocess.run(['g++','-std=c++23','-E','-P','-I'+str(SDK/'include'),str(t/PurePosixPath(name).name)],
                                 capture_output=True,text=True,timeout=120)
            preprocessor_verified=audit.returncode==0 and len(re.findall(r'\bReplay\b',audit.stdout))==1
            if not preprocessor_verified:context=frozenset()
        for n,data in sources.items():
            if PurePosixPath(n).parent!=folder:continue
            original=data.decode('utf-8')
            risk=source_map.inspect_legacy_file_effects(original)
            legacy_effects.extend(dict(file=PurePosixPath(n).name,**x) for x in risk)
            if risk and not legacy_context:raise ValueError(f"unknown legacy filesystem effects: {name}")
            if '--raw' in sys.argv[4:]:
                v=original;r=dict(input_sha256=source_map.DIGEST(original),output_sha256=source_map.DIGEST(original),edits=[],findings=[])
            else:v,r=source_map.convert(original,True,private_compat='--private-compat-observations' in sys.argv[4:],unused_replay_context=context,private_maid="--private-maid-debug" in sys.argv[4:],private_motion_context=motion_context,private_reisen_context=reisen_context,original_hud_context=hud_context,legacy_save_context=legacy_context,compile_audit_only=True)
            if risk and "--raw" not in sys.argv[4:] and not r["legacy_copy_retained_for_compile_audit"]:raise ValueError(f"legacy effect not covered by exact compile-only audit: {n}")
            (t/PurePosixPath(n).name).write_bytes(v.encode('utf-8'))
            hashes.append(dict(file=PurePosixPath(n).name,original=r['input_sha256'],converted=r['output_sha256']))
            edits.extend(dict(file=PurePosixPath(n).name,**x) for x in r['edits'])
            findings.extend(dict(file=PurePosixPath(n).name,**x) for x in r['findings'])
        source=t/PurePosixPath(name).name
        cmd=['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-I'+str(SDK/'include')]
        if reisen_context and '--reisen-demo' in sys.argv[4:]:cmd.append('-DDEMO')
        p=subprocess.run(cmd+['-fsyntax-only',str(source)],capture_output=True,text=True,timeout=120)
        errors=[s.replace(str(t)+'/','') for s in p.stderr.splitlines() if 'error:' in s]
        linked=False;diagnostics='';exe=t/'link-only-not-executed'
        if p.returncode==0:
            q=subprocess.run(cmd+['-Werror',str(SDK/'entry.cpp'),str(source),'-o',str(exe)],capture_output=True,text=True,timeout=120)
            linked=q.returncode==0 and exe.is_file()
            diagnostics=q.stderr.replace(str(t)+'/','')
        result=dict(script=name,original_errors=len(row['errors']),original_sha256=row['sha256'],
                    converted_errors=errors,syntax=p.returncode==0,linked=linked,executed=False,
                    optional_unused_debug_excluded=any(e['rule']=='exclude-unused-replay-debug' for e in edits),preprocessor_verified=preprocessor_verified,
                    compile_audit_only=True,legacy_save_group_verified=bool(legacy_context),
                    legacy_file_output_forbidden=bool(legacy_effects),legacy_file_effects=legacy_effects,
                    legacy_copy_retained_for_compile_audit=bool(legacy_effects and legacy_context),
                    runtime_migration_claim=False,
                    warnings=sum('warning:' in s for s in p.stderr.splitlines()),
                    link_diagnostics=diagnostics,edits=edits,findings=findings,hashes=hashes)
        print(f'{name}: syntax={result["syntax"]} link={linked} errors {len(row["errors"])}->{len(errors)}, edits {len(edits)}',flush=True)
        return result
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(audit,old))
print('TOTAL',len(rows),'translated syntax',sum(r['syntax'] for r in rows),'linked',sum(r['linked'] for r in rows),'external executed',sum(r['executed'] for r in rows),'legacy-file default source output blocked',sum(r['legacy_file_output_forbidden'] for r in rows),'errors',sum(r['original_errors'] for r in rows),'->',sum(len(r['converted_errors']) for r in rows),flush=True)
Path(sys.argv[3]).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
