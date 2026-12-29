"""Exact pinned LiangYi source migration validation. Compile/link only, NEVER execute."""
import json,pathlib,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt';sys.path.insert(0,str(SDK))
import source_map
with zipfile.ZipFile(sys.argv[1]) as z:
    group={name:z.read(next(n for n in z.namelist() if n.endswith('/liang_yi/'+name))).decode('utf-8') for name in source_map.ORIGINAL_HUD_GROUP}
context=source_map.verify_original_hud_context(group);assert len(context)==3
modified=dict(group);modified['processor.h']+='\n';assert not source_map.verify_original_hud_context(modified)
results={}
with tempfile.TemporaryDirectory(prefix='liang-yi-hud-link-only-') as d:
    t=pathlib.Path(d);metadata={}
    for name,source in group.items():
        mapped,r=source_map.convert(source,True,private_compat=True,original_hud_context=context)
        edits=[e for e in r['edits'] if e['rule'].startswith('original-hud-')]
        if name=='processor.h':
            assert len(edits)==4 and mapped.count('AvZNext::OriginalLawnToHud')==3 and mapped.count('AvZNext::OriginalLawnHudRect')==1
            # Literal UI anchors remain in the input unchanged; targeting
            # AGridToCoordinate outside Show is not touched by these four rules.
            assert 'AGridToCoordinate(gigaGrid.row, gigaGrid.col - 1, x, y);' in mapped
            assert all(e['line']>=439 and e['line']<=464 for e in edits)
        else:assert not edits
        metadata[name]=dict(input=r['input_sha256'],mapped=r['output_sha256'],edits=[dict(rule=e['rule'],line=e['line']) for e in edits])
        (t/name).write_bytes(mapped.encode())
    for std in ('c++20','c++23'):
        cmd=['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(t/'liang_yi.cpp'),'-o',str(t/'link-only')]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        results[std]=dict(link=p.returncode==0,diagnostics=p.stderr.replace(str(t)+'/',''),executed=False)
        print(std,results[std],flush=True)
    assert results['c++23']['link'],results
proof=dict(input_commit='b964abcc83fffcaa55334a3253abb6781b02772f',verified=True,tamper_rejected=True,metadata=metadata,standards=results,third_party_executed=False)
pathlib.Path(sys.argv[2]).write_text(json.dumps(proof,ensure_ascii=False,indent=2))
