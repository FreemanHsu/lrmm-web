"""Read-only T619 bounded source evidence; no network/config/game access."""
import hashlib
import json
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read

RANGES = {'server': [(0x8092a10, 0x8092b89), (0x809528b, 0x80952c0),
                     (0x8099ba3, 0x8099bbb), (0x8099bf9, 0x8099c09)],
          'client': [(0x409105, 0x409122), (0x409157, 0x40917b),
                     (0x4091e9, 0x409272), (0x41d400, 0x41d447)]}

def evidence():
    blobs = {}
    for name, path in [('client', CLIENT), ('server', SERVER), ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != HASHES[name]:
            raise ValueError('Original source hash differs: ' + name)
        blobs[name] = data
    windows = []
    for name, ranges in RANGES.items():
        lines = blobs[name + '_asm'].decode().splitlines()
        for start, end in ranges:
            selected = []
            for line in lines:
                try: address = int(line.strip().split(':', 1)[0].split()[0], 16)
                except (ValueError, IndexError): continue
                if start <= address < end: selected.append(line)
            raw = virtual_read(blobs[name], start, end-start)
            windows.append(dict(source=name,start=hex(start),end=hex(end),hex=raw.hex(),
                sha256=hashlib.sha256(raw).hexdigest(),assembly=selected))
    return dict(task='T619',kind='original_static_source_only',source_sha256=HASHES,windows=windows)

if __name__ == '__main__': print(json.dumps(evidence(),ensure_ascii=False,indent=2))
