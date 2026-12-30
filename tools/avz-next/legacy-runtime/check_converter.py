import os
if not __debug__:raise SystemExit("QA assertions disabled: run Python without -O/-OO")
from pathlib import Path
import hashlib,json,subprocess,tempfile
from convert_legacy import transform,digest,PINS,verified_sample_group
D=Path(__file__).resolve().parent
# Explicit sentinel immediately after version guard, the previous cross-line
# regex would delete it. No third party code is executed or copied into this test.
sample=b'#include "avz.h"\nvoid Script()\n#ifdef __AVZ_VERSION__\n#if __AVZ_VERSION__ == 220630\n{\nint sentinel=711;\n}\n#else\n#error blocked\n#endif\n#endif\n'
out,edits=transform(sample,"220630")
assert b'{\nint sentinel=711;\n}' in out and b'void AScript()' in out
assert b'#define PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES 0' in out
bad=sample.replace(b'220630',b'220631')
try:transform(bad,"220630")
except ValueError:pass
else:raise AssertionError("wrong source guard accepted")
# Fixed inventory independent of the count of matched files; no third-party fixtures.
from unittest.mock import patch
with tempfile.TemporaryDirectory() as wd:
 group=Path(wd);samples=[str(i).encode() for i in range(6)]
 with patch('convert_legacy.PINS',{digest(b):None for b in samples}):
  def rejected():
   try:verified_sample_group(group)
   except ValueError:return
   raise AssertionError('incomplete or duplicate fixture group accepted')
  rejected()
  flags=[]
  for i,data in enumerate(samples):
   parent=group/str(i);parent.mkdir();name=parent/'fixture.cpp';name.write_bytes(data);flags.append(name)
   if i<5:rejected()
  assert len(verified_sample_group(group))==6
  flags[-1].write_bytes(samples[0]);rejected()
  flags[-1].write_bytes(b'unknown marker');rejected()
rows=[]
for src,raw in verified_sample_group(Path(os.environ.get('PVZ_LEGACY_SAMPLE_ROOT',str(D.parent/'official-src/script')))):
 sha=digest(raw);v,_=PINS[sha]
 out,_=transform(raw,v)
 assert f'#define PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES {int(v!="220630")}'.encode() in out
 def plain(data):
  return [line for line in data.decode('utf-8-sig').splitlines(keepends=True)
         if not line.lstrip().startswith('#') and line.strip()!='using namespace AvZ;']
 a=[line.replace('void Script()','void AScript()') if line.strip()=='void Script()' else line for line in plain(raw)]
 assert a==plain(out),f"non-directive content diff: {v}"
 assert digest(src.read_bytes())==sha
 rows.append(dict(version=v,source_sha=sha,code_lines_preserved=len(a),bungees=v!="220630"))
 # CLI must reject unknown modification and decline writing original.
 with tempfile.TemporaryDirectory(dir=D,prefix='converter-negative-') as tmp:
  t=Path(tmp)
  modified=t/'modified.cpp';modified.write_bytes(raw+b'\n')
  dest=t/'no.cpp'
  p=subprocess.run(['python',str(D/'convert_legacy.py'),str(modified),'--output',str(dest),'--accept-unverified-port','--accept-private-exact-roster-port','--accept-fight-close-port'],text=True,capture_output=True)
  assert p.returncode==3 and not dest.exists() and 'REJECT_UNKNOWN_SOURCE' in p.stdout
  p=subprocess.run(['python',str(D/'convert_legacy.py'),str(src),'--output',str(dest)],text=True,capture_output=True)
  assert p.returncode==3 and not dest.exists()
(D/'converter-evidence.json').write_text(json.dumps({'rows':rows,'guard_sentinel_preserved':True,'wrong_version_rejected':True,'modified_source_rejected':True,'default_emission_rejected':True},indent=2))
print('6 exact inputs preserve non-directive original lines; guard sentinel preserved; modified source/mismatched version/no approval fail closed')
