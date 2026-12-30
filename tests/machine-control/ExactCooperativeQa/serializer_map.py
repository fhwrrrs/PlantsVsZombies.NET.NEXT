"""QA-only encoder provenance. Use on a NEW, CLEAN, DETACHED git worktree.
Never used in shipped builds. The map covers native writer bytes incl. arrays.
Dump files and maps are private diagnostic observations; no game assets are required in an export.
"""
from pathlib import Path
import functools, json, re, subprocess, sys, collections

def instrument(root):
 root=Path(root).resolve(strict=True)
 def git(*args):return subprocess.run(["git","-C",str(root),*args],capture_output=True,text=True)
 if Path(git("rev-parse","--show-toplevel").stdout.strip()).resolve()!=root or git("symbolic-ref","-q","HEAD").returncode==0 or git("status","--porcelain","--untracked-files=normal").stdout.strip():
  raise ValueError("use a fresh clean detached test worktree (never an active checkout)")
 sh=root/"Lawn_Shared"
 for f in sh.rglob('*.cs'):
  s=f.read_text(encoding='utf-8-sig'); lines=s.splitlines(keepends=True); changed=False;depth=0;active=False
  for i,l in enumerate(lines):
   if re.search(r'\b(?:SaveToFile|WriteBoardExtension)\s*\(\s*(?:Sexy\.)?Buffer b\)',l):active=True;depth=0
   if active:
    if 'b.Write' in l:
     lab=f.stem+':'+str(i+1)+':'+l.strip()
     lines[i]=l.replace('b.Write','global::R44QaMap.Tag(b,'+json.dumps(lab)+').Write');changed=True
    depth+=l.count('{')-l.count('}')
    if depth==0 and '}' in l:active=False
  if changed:f.write_text(''.join(lines))
 f=sh/"Lawn"/"Board"/"Board.cs"
 with f.open("a") as w:w.write('\npublic static class R44QaMap{\n public static Sexy.Buffer Target;\n public static readonly System.Collections.Generic.List<(int,string)> Tags=new();\n public static Sexy.Buffer Tag(Sexy.Buffer b,string key){if(object.ReferenceEquals(b,Target))Tags.Add(((int)b.mData.Position,key));return b;}\n public static void Begin(Sexy.Buffer b){Tags.Clear();Target=b;}\n\n static (int,string)[] old;\n static string prevPath;\n public static void End(string path, byte[] bytes){\n Target=null;bool same=old!=null&&old.Length==Tags.Count;\n if(same)for(int i=0;i<old.Length;i++)if(old[i]!=Tags[i]){same=false;break;}\n if(same){System.IO.File.WriteAllText(path,">"+prevPath);return;}\n using var o=new System.IO.StreamWriter(path);\n for(int i=0;i<Tags.Count;i++){var (off,k)=Tags[i];int end=i+1<Tags.Count?Tags[i+1].Item1:bytes.Length;o.WriteLine(off+"\\t"+(end-off)+"\\t"+k);}\n old=Tags.ToArray();prevPath=System.IO.Path.GetFileName(path);\n }\n}\n')
 f=root/'tests/machine-control/ExactCooperativeQa/Program.cs'
 s=f.read_text().replace('if(!b.SaveToFile(writer))','R44QaMap.Begin(writer);if(!b.SaveToFile(writer))').replace('if(tick<=3||tick==endTick)File.WriteAllBytes','R44QaMap.End(Path.Combine(traceRoot,"map-"+tick+".tsv"),bytes);File.WriteAllBytes')
 if 'R44QaMap.End' not in s:raise RuntimeError("unexpected QA fixture version")
 f.write_text(s)
@functools.lru_cache(None)
def getmap(p):
 with p.open() as f:
  first=f.readline().strip()
  if first.startswith('>'):return getmap(p.parent/first[1:])
  return tuple((int(x[0]),int(x[1]),x[2]) for line in [first,*f] if (x:=line.strip().split('\t',2)) and len(x)==3)
def compare(left,right,limit=720):
 a=Path(left);b=Path(right)
 counts=collections.Counter(); ex={};ndiff=0;equal=0
 for t in range(1,limit+1):
  (x,y)=[(z/f'board-{t}.bin').read_bytes() for z in [a,b]]
  if x==y:equal+=1;continue
  ma,mb=[getmap(z/f'map-{t}.tsv') for z in [a,b]]
  assert len(ma)==len(mb) and ma[0][0]==mb[0][0]==0,(t,len(ma),len(mb))
  assert sum(k[1] for k in ma)==len(x) and sum(k[1] for k in mb)==len(y)
  bad=set()
  for (oa,la,ka),(ob,lb,kb) in zip(ma,mb):
   assert ka==kb,(t,ka,kb)
   if x[oa:oa+la]!=y[ob:ob+lb]:bad.add(ka);ex.setdefault(ka,(t,oa,x[oa:oa+la].hex()[:100],y[ob:ob+lb].hex()[:100]))
  assert bad,t
  counts.update(bad)
 return dict(compare=[a.name,b.name],ticks=limit,raw_equal=equal,attributed=[dict(key=k,ticks=v,firstExample=ex[k]) for k,v in counts.most_common()])

if __name__=="__main__":
 if len(sys.argv)==3 and sys.argv[1]=="prepare":instrument(sys.argv[2])
 elif len(sys.argv) in (4,5) and sys.argv[1]=="compare":print(json.dumps(compare(*sys.argv[2:4],int(sys.argv[4]) if len(sys.argv)==5 else 720),indent=2))
 else:raise SystemExit("serializer_map.py prepare CLEAN_DETACHED_ROOT | compare OUT_A OUT_B [ticks]")
