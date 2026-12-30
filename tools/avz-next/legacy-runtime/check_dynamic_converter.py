if not __debug__:raise SystemExit("QA assertions disabled: run Python without -O/-OO")
from pathlib import Path
import os,re,json,tempfile,subprocess
from dynamic_convert import dynamic_transform,reverse_ledger,restore_bytes,mask_code,PIN
from convert_legacy import digest
D=Path(__file__).resolve().parent
source=Path(os.environ.get('PVZ_LEGACY_DYNAMIC_SOURCE',str(D.parent.parent/'official-src/script/200915/PEChuanTong4.cpp')))
raw=source.read_bytes();out,edits,moved=dynamic_transform(raw)
old=mask_code(raw.decode('utf-8-sig'));new=mask_code(out.decode())
def calls(s,name):return len(re.findall(r'\b'+name+r'[ \t]*\(',s))
assert calls(old,'WaitUntil')==4 and len(re.findall(r'\bco_await ATime\(',new))==4
assert calls(old,'Card')+calls(old,'cardNotInQueue')==calls(new,'Card')
assert calls(old,'shovelNotInQueue')==calls(new,'Shovel')
for n in ('coffee','pao','recoverPao','start','resetPaoList','resetFixHp','pushFunc','SetZombies','SelectCards'):
    assert calls(old,n)==calls(new,n),n
assert not calls(new,'DealWave') and 'mainObject()->' not in new
assert any(e.get('operation')=='inline original helper at sole callsite' and e['new_sha256']==moved for e in edits)
ledger=reverse_ledger(raw,out)
assert restore_bytes(out,ledger)==raw
try:restore_bytes(out+b'\n',ledger)
except ValueError:pass
else:raise AssertionError("changed conversion accepted for restore")
with tempfile.TemporaryDirectory(dir=D,prefix='dynamic-converter-check-') as tmp:
    t=Path(tmp);dst=t/'converted.cpp';rev=t/'local-inverse.json';restored=t/'original.cpp'
    def run(*args):return subprocess.run(['python',str(D/'dynamic_convert.py'),*map(str,args)],text=True,capture_output=True)
    blocked=run(source,'--output',dst);assert blocked.returncode==3 and not dst.exists()
    changed=t/'modified.cpp';changed.write_bytes(raw+b'\n')
    blocked=run(changed,'--output',dst,'--accept-dynamic-private-port')
    assert blocked.returncode==3 and not dst.exists()
    good=run(source,'--output',dst,'--accept-dynamic-private-port','--reverse-ledger',rev)
    assert good.returncode==0 and dst.read_bytes()==out and rev.exists(),good.stderr
    reverse=run(dst,'--output',restored,'--restore-ledger',rev)
    assert reverse.returncode==0 and restored.read_bytes()==raw,reverse.stderr
    again=run(source,'--output',dst,'--accept-dynamic-private-port')
    assert again.returncode!=0 and dst.read_bytes()==out
assert digest(source.read_bytes())==PIN
(D/'dynamic-converter-evidence.json').write_text(json.dumps(dict(source_sha256=PIN,converted_sha256=digest(out),moved_helper_sha256=moved,
    wait_count=4,action_call_inventory_preserved=True,unknown_input_rejected=True,absent_approval_rejected=True,
    no_overwrite=True,local_reverse_byte_exact=True,modified_conversion_reverse_rejected=True,executed=False),indent=2))
print('4 exact waits, action inventory preserved, 200915 local reverse byte-exact; no-approval/tamper/overwrite rejected')
