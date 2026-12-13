"""Inspect the selected 1707 original maps offline. No writes to the client or web cache."""
import json
import struct
from pathlib import Path

from map_region_assets import decode_static_sct, sha, require

CANDIDATES = '015 021 031 033 035 036 038 050 052 060 066 067 081 082 083 084 085 086 087 131 160 161'.split()


def review(root, ids=CANDIDATES):
    from build_world import parse_map
    source = Path(root)/'data'
    rows = decode_static_sct((source/'script/map.sct').read_bytes()).splitlines(keepends=True)
    maps = {}
    for key in ids:
        raw = (source/f'map/{key}.xmp').read_bytes()
        decoded = parse_map(raw)
        tail = decoded['tail']
        end = 1 + tail[0]*10
        require(len(tail) >= end+1, 'Region data truncated')
        count, = struct.unpack_from('<I', raw, 21+decoded['width']*decoded['height']*5)
        line, = [n for n,row in enumerate(rows) if row.startswith(str(int(key)).encode()+b'\t')]
        row = rows[line]
        fields = row.decode('gb18030').strip().split('\t')
        require(len(fields)==8 and fields[5]=='0', 'Unknown static label')
        spec = {k: decoded[k] for k in ('header_flag','width','height','tile_set','second_set','tail_offset')}
        spec.update(bytes=len(raw), sha256=sha(raw), name_count=count, object_count=len(decoded['objects']),
                    tail_sha256=sha(tail), region_count=tail[0], background_byte=tail[end],
                    suffix_bytes=len(tail)-end-1, suffix_sha256=sha(tail[end+1:]),
                    sct_row=dict(line=line+1, offset=sum(map(len,rows[:line])), hex=row.hex()),
                    label=fields[1], music=int(fields[4]))
        maps[key] = spec
    return dict(maps=maps)


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path,required=True)
    result=review(parser.parse_args().client_root)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
