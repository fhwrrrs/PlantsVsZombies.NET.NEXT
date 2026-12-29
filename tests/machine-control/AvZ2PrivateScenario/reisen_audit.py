"""Compile/link-only audit of pinned external source; never execute it."""
import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[3];SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(SDK));import source_map
def run(archive,output):
    with zipfile.ZipFile(archive) as z:
        matches=[n for n in z.namelist() if n.endswith('/reisen__fe_24/reisen__fe_24.cpp')]
        assert len(matches)==1
        src=z.read(matches[0]);name='reisen__fe_24.cpp';text=src.decode('utf8')
    group={name:text}
    context=source_map.verify_private_reisen_context(group)
    assert context
    mapped,r=source_map.convert(text,True,True,private_maid=True,private_reisen_context=context)
    results=[]
    with tempfile.TemporaryDirectory(prefix='avz-reisen-compile-only-') as t:
        p=pathlib.Path(t);(p/name).write_bytes(mapped.encode())
        for variant,flags in [('default',[]),('DEMO',['-DDEMO']),('TEST',['-DTEST'])]:
            exe=p/'link-only'
            proc=subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),*flags,str(SDK/'entry.cpp'),str(p/name),'-o',str(exe)],capture_output=True,text=True,timeout=180)
            errors=[s.replace(str(p)+'/','') for s in proc.stderr.splitlines() if 'error:' in s]
            results.append(dict(variant=variant,linked=proc.returncode==0,errors=errors,executed=False))
            print(variant,proc.returncode,len(errors),flush=True)
    proof=dict(sha256=hashlib.sha256(src).hexdigest(),conversion=r,variants=results)
    pathlib.Path(output).write_text(json.dumps(proof,ensure_ascii=False,indent=2))
if __name__=='__main__':run(*sys.argv[1:])
