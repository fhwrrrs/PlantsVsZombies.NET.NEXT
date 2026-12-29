"""Copy only three pinned, audited ordinary FE functions into a temporary TU.
No third-party implementation is committed or executed wholesale. Source pins
and digest are checked before extraction; no headers/build scripts are loaded.
"""
from pathlib import Path
import hashlib, subprocess

PIN = "11217f6d6be5396e361edb6ac92584f47ee06297"
FILES = {"global.h":"03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd",
         "avz_more.h":"8ae7cb5b72f437cde4c37ddcd4fa7f445d712f77b1abe01d858c8c48dff8e29e"}


def generate(ref, output):
    ref = Path(ref).resolve()
    src = {}
    for name, digest in FILES.items():
        data = subprocess.check_output(["git", "-C", str(ref), "show", f"{PIN}:{name}"])
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("pinned FE source digest mismatch")
        src[name] = data.splitlines(keepends=True)
    # Byte-exact spans. Scoped declarations only surround the unchanged bodies.
    pieces = [
        b"#include <avz_fe_grid.h>\n#include <unordered_set>\n",
        b"namespace cresc {\n",
        b"".join(src["avz_more.h"][162:167]),
        b"}\nclass Judge { public:\n",
        b"".join(src["global.h"][59:71]),
        b"};\n",
        b"".join(src["global.h"][159:178]),
    ]
    output.write_bytes(b"".join(pieces))
