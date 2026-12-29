"""Exact two reviewed source blobs, isolated plan-export rejection only.

Linux bubblewrap is mandatory. Do not run other sources, a modified SDK, or
an unisolated binary. The audit records hashes/diagnostics, not the sources.
No game, user save, script file, home, external process, or network is connected.
"""
from __future__ import annotations
import argparse
import hashlib
import os
from pathlib import Path,PurePosixPath
import resource
import selectors
import shutil
import subprocess
import tempfile
import time
import zipfile

ROOT=Path(__file__).resolve().parents[3]
SDK=ROOT/"tools/avz-next"
SOURCES={
    "classic12.cpp":("d7ef2a7781b09519881c7bbe5ca19a77b2ea724ff674a1b5edf653c4f80ac57e",873,
        {"research-only-prescribed-roster"},
        {"deck":10,"list":1,"fire":41,"card":1,"recover":12}),
    "PD+ICE2+PSD=1.cpp":("31145ad5c6a11beee67821d94716c44e95158b8afc3f3494fe6ca202d8d5cfa4",1569,
        {"research-only-prescribed-roster","ice3-timing"},
        {"deck":10,"auto":1,"ice":1,"fire":91,"coffee":6}),
}
SDK_DIGESTS={
    "include/avz.h":"80cfa943b07e9f93cb9f5564b7b2a084fc6ceef31779a52a3a8cb4f5c2517b8c",
    "entry.cpp":"6afcab5580303a132c0edcea864267715ecb955fcd6b2c3d005f8f30c0a22197",
}
TOOL_PATH="/usr/bin:/bin"
COMPILE_ENV={"PATH":TOOL_PATH,"LC_ALL":"C","LANG":"C"}

# Own tiny probe, executed with the EXACT same sandbox settings as the two
# exports: no process/filesystem inspection outside its empty root namespace.
PROBE=r'''
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
extern char **environ;
int main(void) {
  char cwd[8];
  if (!getcwd(cwd,sizeof(cwd)) || strcmp(cwd,"/") || (environ && environ[0])) return 11;
  DIR *d=opendir("/");
  if(!d) return 12;
  struct dirent *entry;
  int seen=0;
  while((entry=readdir(d))) {
    if(!strcmp(entry->d_name,".") || !strcmp(entry->d_name,"..")) continue;
    if(strcmp(entry->d_name,"entry")) {closedir(d);return 13;}
    seen++;
  }
  closedir(d);
  if(seen!=1) return 14;
  int fd=open("/entry",O_WRONLY);
  if(fd>=0){close(fd);return 15;}
  if(errno!=EROFS && errno!=EACCES && errno!=ETXTBSY) return 16;
  fd=open("/private-root-check",O_WRONLY|O_CREAT|O_EXCL,0600);
  if(fd>=0){close(fd);return 17;}
  if(errno!=EROFS) return 18;
  struct ifaddrs *net,*p;
  if(getifaddrs(&net)!=0) return 19;
  int loop=0;
  for(p=net;p;p=p->ifa_next){
    if(!p->ifa_name || strcmp(p->ifa_name,"lo") || (p->ifa_flags & IFF_UP)){
      freeifaddrs(net); return 20;
    }
    loop++;
  }
  freeifaddrs(net);
  if(!loop)return 21;
  puts("PASS private root only /entry, no environment, root read-only, isolated loopback down");
  return 0;
}
'''

def require(condition,reason):
    if not condition:raise RuntimeError(reason)

def sha(data):return hashlib.sha256(data).hexdigest()

def tool(name):
    value=shutil.which(name,path=TOOL_PATH)
    require(value is not None,"required local tool missing: "+name)
    return value

def originals(path):
    require(path.stat().st_size<=1024*1024,"archive exceeds exact-source audit bound")
    with zipfile.ZipFile(path) as archive:
        infos=archive.infolist()
        require(len(infos)==len(SOURCES),"archive must contain exactly the two reviewed source entries")
        verified={}
        for info in infos:
            name=PurePosixPath(info.filename.replace(chr(92),"/")).name
            require(name in SOURCES and name not in verified,"unreviewed/duplicate source entry")
            digest,size,_,_=SOURCES[name]
            require(info.file_size==size,"unexpected exact-source byte count: "+name)
            data=archive.read(info)
            require(sha(data)==digest,"source SHA does not match reviewed bytes: "+name)
            verified[name]=data
        require(set(verified)==set(SOURCES),"missing reviewed source")
        return verified

def sdk_copy(destination):
    # Verify own reviewed header and entry bytes, then compile from private
    # copies so the audited content cannot drift underneath the compiler.
    include=destination/"include";include.mkdir(mode=0o700)
    for rel,wanted in SDK_DIGESTS.items():
        data=(SDK/rel).read_bytes()
        require(sha(data)==wanted,"SDK revision differs from reviewed source: "+rel)
        (destination/rel).write_bytes(data)

def command(args,cwd,data=None):
    # Local compiler/readelf only, no shell, no inherited proxy/API variables.
    return subprocess.run(args,cwd=cwd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        env=dict(COMPILE_ENV,TMPDIR=str(cwd)),timeout=60,check=True)

def verify_static(exe,temp):
    result=command([tool("readelf"),"-l","-d",str(exe)],temp)
    text=result.stdout.decode("ascii",errors="replace")
    require("INTERP" not in text and "(NEEDED)" not in text and "There is no dynamic section" in text,
            "compiled executable is not self-contained static ELF")

def sandbox_args(binary):
    return [tool("bwrap"),"--unshare-user","--unshare-ipc","--unshare-pid","--unshare-net","--unshare-uts",
        "--unshare-cgroup","--disable-userns","--assert-userns-disabled","--clearenv","--cap-drop","ALL",
        "--die-with-parent","--new-session","--tmpfs","/","--ro-bind",str(binary),"/entry",
        "--remount-ro","/","--chdir","/","--","/entry"]

def limits():
    # Parent captures a short exact diagnostic, not an arbitrary program stream.
    resource.setrlimit(resource.RLIMIT_CPU,(3,3))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))

def _sandbox_exec(binary):
    """Bounded pipes; timeout/oversize kills bwrap and its sandbox child."""
    p=subprocess.Popen(sandbox_args(binary),cwd="/",env={},stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,preexec_fn=limits)
    out={"stdout":bytearray(),"stderr":bytearray()}
    deadline=time.monotonic()+8.0
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(p.stdout,selectors.EVENT_READ,"stdout")
            selector.register(p.stderr,selectors.EVENT_READ,"stderr")
            while selector.get_map():
                left=deadline-time.monotonic()
                require(left>0,"isolated execution timeout")
                for key,_ in selector.select(left):
                    data=os.read(key.fileobj.fileno(),4096)
                    if not data:selector.unregister(key.fileobj);continue
                    out[key.data].extend(data)
                    require(len(out[key.data])<=8192,"isolated diagnostic exceeds limit")
            code=p.wait(timeout=max(.01,deadline-time.monotonic()))
        return code,*(bytes(out[k]).decode("ascii",errors="strict") for k in ("stdout","stderr"))
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=3)
        p.stdout.close();p.stderr.close()

def structured_diagnostics(stderr):
    missing=set();recognized={}
    for line in stderr.splitlines():
        if line.startswith("unsupported: "):
            reason=line[len("unsupported: "):]
            require(reason not in missing and reason,"duplicate/empty unsupported reason")
            missing.add(reason)
        elif line.startswith("recognized: "):
            body=line[len("recognized: "):]
            verb,part=body.split(" (",1)
            number=part.split()[0]
            require(verb not in recognized and number.isdecimal(),"invalid recognized diagnostic")
            suffix=" slots)" if verb=="deck" else " operations)"
            require(part==number+suffix,"invalid recognized count format")
            recognized[verb]=int(number)
        else:raise RuntimeError("unexpected diagnostic (not an exporter receipt): "+line[:120])
    return missing,recognized

# The public helper refuses accidental direct execution before the exact
# private-root/network probe has passed in THIS audit process.
_isolation_verified=False
def probe_isolation(temp):
    global _isolation_verified
    _isolation_verified=False
    probe=temp/"probe"
    command([tool("gcc"),"-x","c","-","-static","-Wall","-Wextra","-Werror","-o",str(probe)],
            temp,PROBE.encode("ascii"))
    verify_static(probe,temp)
    code,out,err=_sandbox_exec(probe)
    require(code==0 and not err and out=="PASS private root only /entry, no environment, root read-only, isolated loopback down\n",
            "strict isolation probe failed; STOP without running either source: "+repr((code,out,err))[:500])
    _isolation_verified=True
    print(out.strip(),flush=True)

def isolated(binary):
    require(_isolation_verified,"mandatory isolation probe has not passed")
    verify_static(binary,Path(binary).parent)
    return _sandbox_exec(binary)

def run(archive):
    verified=originals(archive)
    with tempfile.TemporaryDirectory(prefix="exact-avz1-offline-audit-") as tmp:
        temp=Path(tmp)
        sdk_copy(temp)
        compiled=[]
        # Preserve useful compile evidence even if sandbox policy blocks launch.
        for index,(name,data) in enumerate(verified.items()):
            digest,_,_,_=SOURCES[name]
            obj=temp/f"source-{index}.o";exe=temp/f"export-{index}"
            common=[tool("g++"),"-std=c++17","-Wall","-Wextra","-Werror","-I"+str(temp/"include")]
            command([*common,"-c","-x","c++","-","-o",str(obj)],temp,data)
            command([*common,str(temp/"entry.cpp"),str(obj),"-static","-o",str(exe)],temp)
            verify_static(exe,temp)
            print(f"COMPILED {name}: unchanged sha256={digest}, self-contained static ELF; not executed",flush=True)
            compiled.append((name,exe))
        probe_isolation(temp)
        for name,exe in compiled:
            digest,_,missing,recognized=SOURCES[name]
            code,stdout,stderr=isolated(exe)
            require(code==2 and stdout=="","source exported executable plan or wrong exit: "+name)
            reasons,counts=structured_diagnostics(stderr)
            require(reasons==missing and counts==recognized,"unexpected compatibility diagnostic: "+name+repr((reasons,counts)))
            print(f"PASS {name}: unchanged sha256={digest}, static link, isolated exit=2, stdout=0 bytes",flush=True)
            for line in stderr.splitlines():print("  "+line,flush=True)
    print("PASS exactly two reviewed sources; 0 executable plans, 0 game launches, 0 script connections.",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path,help="Local original user archive; no network.")
    run(p.parse_args().archive)
