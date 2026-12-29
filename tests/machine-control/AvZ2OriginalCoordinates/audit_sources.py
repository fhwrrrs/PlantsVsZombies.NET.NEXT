"""Read-only metadata audit of pinned public samples; never executes or emits source."""
import hashlib,json,pathlib,re,subprocess,sys,zipfile
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);ext=root/'research-external'
terms=('Abscissa','abscissa','Ordinate','ordinate','AGridToCoordinate','GridToCoordinate','AMouseRow','AMouseCol','AGetZombieAbscissas','GetZombieAbscissa','GetPlantCoord','AttackAbscissa','AttackWidth','BulletAbscissa','HurtWidth','RawFire','Fire','Pao','pao','paoRoof','roofPao','recoverPao')
def inspect(path,raw):
    source=raw.decode('utf-8-sig',errors='replace')
    # Remove comments without joining adjacent tokens; metadata only.
    source=re.sub(r'/\*[\s\S]*?\*/',lambda m:'\n'*m.group().count('\n')+' ',source)
    source=re.sub(r'//[^\n]*','',source)
    by={}
    for term in terms:
        found=[i for i,l in enumerate(source.splitlines(),1) for _ in re.finditer(r'\b'+term+r'\s*\(',l)]
        if found:by[term]=found
    return dict(path=path,sha256=hashlib.sha256(raw).hexdigest(),uses=by)
groups=[]
with zipfile.ZipFile(root/'reference.zip') as z:
    names=z.namelist()
    for sample in json.loads((root/'reference-phase36.json').read_text()):
        path=sample['script'];n=next(s for s in names if '/tutorial/scripts/' in s and s.split('/tutorial/scripts/',1)[1]==path)
        raw=z.read(n);assert hashlib.sha256(raw).hexdigest()==sample['sha256']
        prefix=n.rsplit('/',1)[0]
        related=[q for q in names if q.startswith(prefix+'/') and q.endswith(('.h','.hpp'))]
        groups.append(dict(repo='vector-wlc/AsmVsZombies',commit='b964abcc83fffcaa55334a3253abb6781b02772f',sample=path,files=[inspect(path,raw),*[inspect(q.split('/tutorial/scripts/',1)[-1],z.read(q)) for q in related]]))
for sample in json.loads((ext/'avzscript_audit.json').read_text()):
    path=sample['path'];raw=subprocess.check_output(['git','-C',str(ext/'avzscript'),'show',sample['commit']+':'+path]);assert hashlib.sha256(raw).hexdigest()==sample['sha256']
    groups.append(dict(repo=sample['repo'],commit=sample['commit'],sample=path,files=[inspect(path,raw)]))
for sample in json.loads((ext/'legacy_runtime_port/compile-audit-phase56.json').read_text()):
    path=sample['source'];raw=(ext/'official-src'/'script'/path).read_bytes();assert hashlib.sha256(raw).hexdigest()==sample['sha256']
    groups.append(dict(repo='vector-wlc/AsmVsZombies historical script',commit='locally pinned source hash',sample=path,files=[inspect(path,raw)]))
commit='11217f6d6be5396e361edb6ac92584f47ee06297'
files=[inspect(name,subprocess.check_output(['git','-C',str(ext/'temporal'),'show',commit+':'+name])) for name in ('main.cpp','processor.h','global.h','avz_more.h','util.h')]
groups.append(dict(repo='TemporalShards/PvZ-Intelligent-Cobless-script',commit=commit,sample='main.cpp + maintained helpers',files=files))
assert len(groups)==31,len(groups)
result=dict(sample_count=len(groups),third_party_executed=False,source_emitted=False,samples=groups)
out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
for g in groups:
    fields={k:sum(len(f['uses'].get(k,[])) for f in g['files']) for k in terms}
    print(g['repo'],g['sample'],{k:v for k,v in fields.items() if v})
