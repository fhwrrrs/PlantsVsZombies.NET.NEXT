#!/usr/bin/env python3
"""Assemble a clean self-contained Release publish; abort rather than packaging unknown root content."""
from pathlib import Path
import argparse, json, shutil, tarfile, xml.etree.ElementTree as ET, zipfile, hashlib
p=argparse.ArgumentParser()
p.add_argument('rid',choices=('win-x64','linux-x64'));p.add_argument('publish',type=Path);p.add_argument('packages',type=Path,help='NuGet global packages directory')
p.add_argument('out',type=Path);p.add_argument('--version',default='0.14.0')
a=p.parse_args()
here=Path(__file__).resolve().parent;root=here.parent.parent;src=a.publish.resolve()
name=f'PvZ-NEXT-{a.version}-{a.rid}'; dest=a.out.resolve()/name
dest.mkdir(parents=True,exist_ok=False)
for required in ('Lawn.exe' if a.rid=='win-x64' else 'Lawn','Lawn.dll','coreclr.dll' if a.rid=='win-x64' else 'libcoreclr.so','mgruntime.dll' if a.rid=='win-x64' else 'libmgruntime.so'):
    if not (src/required).is_file():raise ValueError('Missing self-contained release file: '+required)
for f in src.rglob('*'):
    if f.is_symlink():raise ValueError('Unexpected link: '+str(f))
    if not f.is_file():continue
    rel=f.relative_to(src);top=rel.parts[0];lower=f.name.lower()
    if top not in ('lib','Graphics') and len(rel.parts)>1: raise ValueError('Unexpected directory: '+top)
    if top=='Graphics' and f.suffix!='.mgfxo':raise ValueError('Unexpected shader asset: '+str(rel))
    if top not in ('lib','Graphics') and f.suffix.lower() not in ('.dll','.so','.exe','.json') and top not in ('Lawn','createdump'):raise ValueError('Unexpected publish file: '+str(rel))
    if f.suffix.lower() in ('.pdb','.xnb','.mp3','.ogg','.wav','.png','.jpg','.bmp','.ico','.pak') or lower in ('users.dat','resources.xml'):raise ValueError('Unexpected resource/debug file: '+str(rel))
    (dest/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest/rel)
# Deliberately opt out of the optional network script console. No test profile, test launcher, or bundled assets.
(dest/'config.json').write_text('{"ironpython_enabled":false}\n',encoding='utf-8')
shutil.copy2(here/'PLAY.txt',dest/'PLAY.txt');shutil.copy2(root/'native/PvzDesktopVulkan/README.md',dest/'OPTIONAL-GRAPHICS.md')
lic=dest/'licenses';lic.mkdir()
for f in ('LICENSE','LICENSE-MIT','LICENSE-NEXT'):shutil.copy2(root/f,lic/f)
shutil.copytree(root/'tools/android-vulkan-native/licenses',lic/'native-components')
shutil.copy2(root/'native/PvzDesktopVulkan/LICENSE-MonoGame.txt',lic/'native-components'/'Windows-Vulkan-runtime.txt')
shutil.copytree(here/'notices',lic/'additional')
deps=json.loads((src/'Lawn.deps.json').read_text())
index=[]
libs=dict(deps['libraries'])
# Content-only packages (IronPython's standard library) are absent from .deps.json.
libs['IronPython.StdLib/3.4.0']={'type':'package'}
for pair,info in libs.items():
    if info['type'].lower() not in ('package','runtimepack'):continue
    n,v=pair.split('/')
    pack=a.packages/n.removeprefix('runtimepack.').lower()/v.lower()
    ns=next(pack.glob('*.nuspec'),None)
    if not ns:raise ValueError('Missing package metadata: '+pair)
    t=ET.parse(ns);field=lambda k:next((e.text or '' for e in t.iter() if e.tag.rsplit('}',1)[-1]==k),'')
    index.append(' | '.join((n,v,field('authors'),field('copyright'),field('license') or field('licenseUrl'),field('projectUrl'))))
    for f in pack.iterdir():
        if f.is_file() and any(w in f.name.lower() for w in ('license','notice','copying','copyright')):
            sub=lic/'nuget'/n;sub.mkdir(parents=True,exist_ok=True);shutil.copy2(f,sub/f.name)
(lic/'PACKAGES.txt').write_text('Package | Version | Author | Copyright | License | Project\n'+'\n'.join(sorted(index))+'\n',encoding='utf-8')
if a.rid=='win-x64':
    path=dest.parent/(name+'.zip')
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for f in sorted(dest.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(dest.parent))
else:
    path=dest.parent/(name+'.tar.gz')
    with tarfile.open(path,'x:gz',compresslevel=6) as z:z.add(dest,arcname=name)
print(path,hashlib.sha256(path.read_bytes()).hexdigest())
