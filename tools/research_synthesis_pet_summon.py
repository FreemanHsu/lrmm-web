"""T675 bounded original summon/zero-HP evidence; offline, read-only sources.

No game, configuration or database access. Explicit source overrides permit
reproduction without relying on the historical research paths.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import research_inventory as original

WINDOWS = (
    ('client', 0x48395c, 0x483ba6, '9b973dd36c7170c059f30565a840a43d699781e4013712d9514aba3e9c27a688'),
    ('client', 0x48b053, 0x48b19e, '4ae8146c716cf062b8fd3a9dc01665812d4f373a2f0e98fb0943d2982baf8e5e'),
    ('client', 0x46cff0, 0x46d0c2, '2a13c4e4e8d8b7f33fb5047c8c97581d8f6c1d234dd771fdd1a80550266aa8f0'),
    ('server', 0x80b3c70, 0x80b4104, '6a3a7655c906016778f4305f25af707db5932e1e3f6d239353a4b6a07fab6c3b'),
    ('server', 0x80cb932, 0x80cbac0, 'c83361741ab7dd2d8fa453f55fd388839a51b587a896b5ceaa6d1810e472df59'),
    ('server', 0x8093500, 0x8093651, 'cdbcbecaeee170c8e60f742ecacab3b201ddd7238115abebf5a7c82637b081bf'),
    ('server', 0x8099870, 0x8099923, 'c461ad59ca27bbfe4d1fe093453625a946f5c40473c492321c6442435e7894f6'),
    ('server', 0x8090900, 0x80909d9, 'f5fe292f9e7bf6020a31825c04384b3cb3dcc2d1c89c6ac2832b909afac85c88'),
)


def inspect(paths):
    data = {name: path.read_bytes() for name, path in paths.items()}
    hashes = {name: hashlib.sha256(blob).hexdigest() for name, blob in data.items()}
    if hashes != original.HASHES:
        raise ValueError('Original source fingerprint differs')
    rows = []
    for source, start, end, expected in WINDOWS:
        code = original.virtual_read(data[source], start, end-start)
        if hashlib.sha256(code).hexdigest() != expected:
            raise ValueError('Reviewed machine code differs')
        excerpt = []
        for line in data[source+'_asm'].decode().splitlines():
            match = re.match(r'^\s*([0-9a-f]{7,8})[: ]', line)
            if match and start <= int(match[1], 16) < end:
                excerpt.append(line)
        if not excerpt:
            raise ValueError('Missing original disassembly window')
        rows.append(dict(source=source, start=f'{start:08x}', end_exclusive=f'{end:08x}',
                         sha256=expected, code_hex=code.hex(), disassembly=excerpt))
    return dict(scope='Static original evidence only; no live summon or healing claim',
                source_sha256=hashes, windows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in original.HASHES:
        parser.add_argument('--'+name.replace('_', '-'), type=Path,
                            default=getattr(original, name.upper()))
    args = parser.parse_args()
    print(json.dumps(inspect(vars(args)), ensure_ascii=False, indent=2))
