"""Static, non-executing audit of an exact local author source input group."""
from pathlib import Path
import sys,tempfile,subprocess,re,json
M=Path(__file__).resolve().parent;SDK=M.parent/'v2rt';R=M.parents[2]
from temporal_convert import transform,sha
if len(sys.argv)!=3:raise SystemExit('usage: check_original_active_static.py INPUT_GROUP NEW_REPORT_JSON')
src=Path(sys.argv[1]).resolve(strict=True);output=Path(sys.argv[2]).resolve()
if output.exists() or output.is_relative_to(src):raise ValueError('distinct new report path required')
files,report=transform(src)
assert files['LICENSE']==(src/'LICENSE').read_bytes() and files['README.md']==(src/'README.md').read_bytes()
rules=['filesystem','ofstream','ifstream','fopen','open','CreateFile','WriteProcessMemory','ReadProcessMemory','CreateProcess','ShellExecute','execve','system','popen','fork','socket','connect','MessageBoxW','GetAsyncKeyState','AGetPvzBase','MRef','MPtr','GetModuleHandle','LoadLibrary','__asm','asm']
# Inspect actual preprocessed output only from the converted input files. The
# ordinary SDK and standard library are verified separately; comments are gone.
def active_source(text,root):
    out={p:[] for p in files if p.endswith(('.cpp','.h'))}
    current=None
    for line in text.splitlines():
        m=re.match(r'^#\s*\d+\s*"([^"]+)"',line)
        if m:
            q=Path(m.group(1));current=q.name if q.parent==root and q.name in out else None;continue
        if current is not None:out[current].append(line)
    return out
summary=[]
with tempfile.TemporaryDirectory(prefix='temporal-original-compile-only-') as td:
    t=Path(td)
    for n,b in files.items():(t/n).write_bytes(b)
    for std in ('c++20','c++23'):
      for mode in ('default','DEMO','TEST'):
        flags=['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(t),'-I'+str(SDK/'include')]
        if mode!='default':flags.append('-D'+mode)
        q=subprocess.run(flags+['-fsyntax-only',str(t/'main.cpp')],capture_output=True,text=True,timeout=180)
        row=dict(standard=std,mode=mode,syntax=q.returncode,executed=False)
        if mode=='TEST':
            row['explicitRefusal']='Original TEST save-overwrite/SL mode' in q.stderr;assert q.returncode!=0 and row['explicitRefusal'];summary.append(row);print(std,mode,'expected refusal',flush=True);continue
        if q.returncode:
            row['errors']=[l.replace(str(t),'TEMP') for l in q.stderr.splitlines() if 'error:' in l];summary.append(row);print(row,flush=True);continue
        pp=subprocess.run(flags+['-E',str(t/'main.cpp')],capture_output=True,text=True,check=True,timeout=180)
        owner=active_source(pp.stdout,t)
        assert len(owner['main.cpp'])>100 and len(owner['processor.h'])>100 and len(owner['global.h'])>20
        active='\n'.join('\n'.join(v) for v in owner.values())
        risks={rule:sum(len(re.findall(r'\b'+re.escape(rule)+r'\b',line)) for line in active.splitlines()) for rule in rules}
        # Words "open" and "connect" may occur in strategy identifiers only;
        # the exact calls case-sensitive are separately checked below.
        hits={k:v for k,v in risks.items() if v}
        direct={k:v for k,v in hits.items() if k not in ('open','connect')}
        assert not direct,direct
        assert not re.search(r'\b(?:open|connect)\s*\(',active)
        row['activeSourceLines']={k:len(v) for k,v in owner.items()};row['activeRiskTokens']=hits;row['preprocessedOwnedSha']=sha(active.encode())
        exe=t/(std+'-'+mode)
        linked=subprocess.run(flags+['-static',str(t/'main.cpp'),str(SDK/'entry.cpp'),'-o',str(exe)],capture_output=True,text=True,timeout=240)
        row['staticLink']=linked.returncode
        if linked.returncode==0:
            elf=subprocess.run(['readelf','-l','-d',str(exe)],capture_output=True,text=True,check=True).stdout
            assert 'INTERP' not in elf and '(NEEDED)' not in elf and 'There is no dynamic section' in elf
            row['staticElf']=True;row['staticExeSha']=sha(exe.read_bytes());row['staticSize']=exe.stat().st_size
        else:row['linkErrors']=[l.replace(str(t),'TEMP') for l in linked.stderr.splitlines() if 'error:' in l or 'undefined reference' in l]
        summary.append(row);print(std,mode,'syntax',q.returncode,'static link',linked.returncode,'active risk tokens',hits,flush=True)
        output.write_text(json.dumps(dict(conversion=report,results=summary,sdkCommit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),sdkHeaderSha=sha((SDK/'include/avz.h').read_bytes()),sdkEntrySha=sha((SDK/'entry.cpp').read_bytes()),isolationProbePassed=False,originalExecuted=0),ensure_ascii=False,indent=2))
output.write_text(json.dumps(dict(conversion=report,results=summary,sdkCommit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),sdkHeaderSha=sha((SDK/'include/avz.h').read_bytes()),sdkEntrySha=sha((SDK/'entry.cpp').read_bytes()),isolationProbePassed=False,originalExecuted=0),ensure_ascii=False,indent=2))
assert len(summary)==6 and sum(x.get('staticElf',False) for x in summary)==4 and sum(x.get('explicitRefusal',False) for x in summary)==2
