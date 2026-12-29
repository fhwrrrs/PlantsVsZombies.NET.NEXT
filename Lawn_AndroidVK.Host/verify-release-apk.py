"""Offline gates for the release Android package, not a phone play test."""
import hashlib, re, struct, subprocess, sys, zipfile
from pathlib import Path

apk, tools = map(Path, sys.argv[1:])
def require(condition, message):
    if not condition:
        raise SystemExit(message)
def run(cmd):
    return subprocess.check_output(list(map(str, cmd)), text=True)
data = apk.read_bytes()
with zipfile.ZipFile(apk) as z:
    names = z.namelist()
    require(z.testzip() is None and len(names)==len(set(names)), "Corrupt or duplicate ZIP entries")
    require(data[z.start_dir-16:z.start_dir] != b"APK Sig Block 42", "APK v2+ signing block present")
    require(set(("AndroidManifest.xml","classes.dex","resources.arsc")) <= set(names), "Missing core application files")
    require(all(n in ("AndroidManifest.xml","classes.dex","resources.arsc") or
                re.fullmatch(r"lib/arm64-v8a/[\w.-]+\.so|(?:assets|META-INF)/licenses/[\w.-]+",n) for n in names),
            "Unexpected package content: game assets, QA resources, signatures and extra ABIs are not shipped")
    libs = [n for n in names if n.endswith(".so")]
    require({n.rsplit("/",1)[-1] for n in libs} >= {"libSDL2.so","libmgruntime.so","libpvzvkmanagedhost.so","libassemblies.arm64-v8a.blob.so"},"Missing native components")
    for n in libs:
        b=z.read(n)
        require(b[:6]==b"\x7fELF\x02\x01",f"{n}: not a little-endian 64-bit ELF")
        h=struct.unpack_from("<HHIQQQIHHHHHH",b,16)
        require(h[1]==183, f"{n}: not arm64")
        segs=[struct.unpack_from("<IIQQQQQQ",b,h[4]+i*h[8]) for i in range(h[9])]
        loads=[s for s in segs if s[0]==1]
        require(loads and all(s[7]>=16384 and (s[3]-s[2])%s[7]==0 for s in loads),f"{n}: PT_LOAD not 16 KiB compatible")
badging=run([tools/"aapt","dump","badging",apk])
manifest=run([tools/"aapt","dump","xmltree",apk,"AndroidManifest.xml"])
require("package: name='net.pvznext.lawnvk'" in badging and "launchable-activity: name='net.pvznext.lawnvk.LauncherActivity'" in badging,"Incorrect app/launcher")
require("sdkVersion:'29'" in badging and "targetSdkVersion:'36'" in badging and "native-code: 'arm64-v8a'" in badging,"Unexpected SDK/ABI")
require("android.intent.action.MAIN" in manifest and "android.intent.category.LAUNCHER" in manifest and 'android.hardware.vulkan.version' in manifest and "version='4198400'" in badging,"Missing production main/Vulkan entry")
require("uses-permission" not in manifest and "android:debuggable" not in manifest and "net.pvznext.qa" not in manifest,"Unexpected permission, debug or QA declaration")
run([tools/"zipalign","-c","-P","16","4",apk])
check=subprocess.run([str(tools/"apksigner"),"verify","--verbose",str(apk)],capture_output=True,text=True)
require(check.returncode!=0 and "MISSING META-INF/MANIFEST.MF" in (check.stdout+check.stderr).upper(),"Expected a genuinely unsigned APK")
print(f"PASS: production launcher, no game assets/QA/signatures/permissions, {len(libs)} 16-KiB ARM64 ELF files. SHA256 {hashlib.sha256(data).hexdigest()}")
