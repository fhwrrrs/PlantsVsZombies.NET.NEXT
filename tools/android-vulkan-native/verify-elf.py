"""Verify class, machine, page alignment and file/virtual congruence in the output ELF files."""
from pathlib import Path
from struct import unpack_from
import sys

root = Path(sys.argv[1])
for name in ('libSDL2.so', 'libmgruntime.so', 'libpvzvkmanagedhost.so'):
    data = (root / name).read_bytes()
    if data[:6] != b'\x7fELF\x02\x01' or unpack_from('<HH', data, 16) != (3, 183):
        raise SystemExit(f'{name}: not ARM64 little-endian dynamic ELF')
    base, = unpack_from('<Q', data, 32)
    size, count = unpack_from('<HH', data, 54)
    alignments = []
    for n in range(count):
        typ, _, off, address, _, _, _, align = unpack_from('<IIQQQQQQ', data, base + n * size)
        if typ == 1:
            alignments.append(align)
            if align < 16384 or (address - off) % 16384:
                raise SystemExit(f'{name}: invalid 16 KiB PT_LOAD alignment')
    if not alignments:
        raise SystemExit(f'{name}: no loadable segments')
    print(f'{name}: ARM64, 16 KiB PT_LOAD pass ({len(alignments)} segments)')
