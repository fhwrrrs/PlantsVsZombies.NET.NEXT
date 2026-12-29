"""Verify the R4.2 source snapshot (normalized LF); no game, user data or network."""
from pathlib import Path
from hashlib import sha256
import sys

ROOT = Path(__file__).resolve().parents[2]
R42 = {
    "Lawn_PCGL/MachineControl/GameBridge.cs": "b5db58063d3b6e290df1054871b817efc3c6e8d769c6a4e8320a0717326d0f81",
    "Lawn_PCGL/MachineControl/StdioChannel.cs": "cef3a30ed90c2a3ddb8e2679ee5e9874c4f9814d7252393802769157b0967da4",
    "tools/machine-control/client.py": "efea6ecc5ea8e0e42229945da938a7ae39f0a77b2040b72a21fad53b6dfe0ad5",
    "tools/avz-next/v2rt/host.py": "335f3e5cecc428984efb779e5065666c1012bf911201f5c83c5ee9d1a845ea9e",
    "tools/avz-next/v2rt/include/avz.h": "0c7ffc983ad3fe059de4130f0790828a0d31f7977acf89c5178b4680e3fb24ff",
}

def main():
    ok = True
    for name, expected in R42.items():
        path = ROOT / name
        digest = sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if path.is_file() else "missing"
        print("OK" if digest == expected else "MISMATCH", name, digest)
        ok &= digest == expected
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
