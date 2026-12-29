from pathlib import Path
import json,tempfile,subprocess,os,shutil
from temporal_convert import transform,make_reverse_ledger,restore_bytes,PINS,sha
D=Path(__file__).resolve().parent
source=Path(os.environ.get('PVZ_TEMPORAL_SOURCE',str(D.parent.parent/'temporal-src')))
files,report=transform(source)
assert report['original_unchanged']
assert files['LICENSE']==(source/'LICENSE').read_bytes() and files['README.md']==(source/'README.md').read_bytes()
assert 'TemporalTryForecast(zombie->Id(), time)' in files['global.h'].decode()
assert '#error "Original TEST save-overwrite/SL mode' in files['temporal_port.h'].decode()
assert b'if (gigaPtr->State() != 70)' in files['processor.h']
assert b'UNKNOWN' not in files['temporal_port.h']
ledger=make_reverse_ledger(source,files)
assert all(b==(source/f).read_bytes() for f,b in restore_bytes(files,ledger).items())
try:restore_bytes(dict(files,**{"main.cpp":files["main.cpp"]+b"\n"}),ledger)
except ValueError:pass
else:raise AssertionError("mutated converted source accepted")
with tempfile.TemporaryDirectory(dir=D,prefix='converter-check-') as t:
 p=Path(t);bad=p/'changed';bad.mkdir()
 for f in PINS:shutil.copyfile(source/f,bad/f)
 (bad/'main.cpp').write_bytes((bad/'main.cpp').read_bytes()+b'\n')
 target=p/'port';rev=p/'local-ledger.json';restored=p/'restored'
 def run(*args):return subprocess.run(['python',str(D/'temporal_convert.py'),*map(str,args)],text=True,capture_output=True)
 no=run(source,'--output',target);assert no.returncode==3 and not target.exists()
 no=run(bad,'--output',target,'--accept-private-lifecycle-port');assert no.returncode==3 and not target.exists()
 yes=run(source,'--output',target,'--accept-private-lifecycle-port','--reverse-ledger',rev)
 assert yes.returncode==0,yes.stderr
 assert all((target/f).read_bytes()==b for f,b in files.items())
 back=run(target,'--output',restored,'--restore-ledger',rev)
 assert back.returncode==0 and all(sha((restored/f).read_bytes())==v for f,v in PINS.items()),back.stderr
 no=run(source,'--output',target,'--accept-private-lifecycle-port');assert no.returncode==3
assert all(sha((source/f).read_bytes())==v for f,v in PINS.items())
(D/'converter-evidence.json').write_text(json.dumps(dict(input_sha256=PINS,generated_sha256=report['generated_sha256'],
    original_unchanged=True,byte_exact_whole_group_reverse=True,modified_input_rejected=True,modified_output_restore_rejected=True,
    absent_approval_rejected=True,existing_output_rejected=True,executed=False),indent=2))
print('fixed whole file group verified; exact local reverse for all 7 source assets; mutated/no consent/overwrite rejected')
