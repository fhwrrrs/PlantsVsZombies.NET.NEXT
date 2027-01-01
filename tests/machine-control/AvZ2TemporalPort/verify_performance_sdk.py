from pathlib import Path
import subprocess,json,hashlib,sys,os
d=Path(sys.argv[1]).resolve(strict=True)
exe=d/('sdk-performance.exe' if os.name=='nt' else 'sdk-performance')
for name,expected in [('true',0),('false',0),('missing',3),('wrong-pair',3),('no-startup',3),('after-start',3),('duplicate',3),('late-toggle',3)]:
 p=subprocess.run([str(exe),name],capture_output=True,text=True,timeout=10)
 assert p.returncode==expected,(name,p.returncode,p.stdout,p.stderr)
 print(json.dumps({'case':name,'exit':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}))
