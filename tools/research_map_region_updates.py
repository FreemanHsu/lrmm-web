"""T319 bounded offline EE/region research. No production/session/network IO.

The cell model covers only +0, +1/+4/+7 and +0xa: it is not a complete
collision engine (secondary counters, NPC/entity effects and native 54 00
reaction are deliberately outside this model). Every packet is applied in
order, including identical payloads. Mode 0 does not clear prior state.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/map-region-1707/evidence.json'
FIXTURE_SHA256 = '53b5507b81e42a9e3e5028d31ee4cb2a53e7fa09dfc9d8d9f640487ea0b56797'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse_packet(body):
    """Complete decrypted body, including EE; strict length, native branches.

    Unknown modes map to apply=False in the original handler, and unknown
    operations are ignored by 44ec10. Reporting these facts is not approval
    for a production receiver to accept unreviewed traffic.
    """
    if not isinstance(body, bytes) or len(body) < 4 or body[0] != 0xee:
        raise ValueError('Expected complete EE body')
    count = int.from_bytes(body[2:4], 'little')
    if len(body) != 4 + 4 * count:
        raise ValueError('EE record count/length mismatch')
    return dict(opcode=0xee, mode=body[1], native_apply=body[1] in (0, 1),
                mode_reviewed=body[1] in (0, 1, 2), count=count,
                records=[dict(label=body[i], operation=body[i+1], value=body[i+2],
                    opaque=body[i+3], native_effect={1:'attribute',2:'primary_counters'}.get(body[i+1], 'none'))
                    for i in range(4, len(body), 4)])


def _regions(regions, width, height):
    if type(width) is not int or type(height) is not int or not (1 <= width <= 256 and 1 <= height <= 256):
        raise ValueError('Unsupported dimensions')
    for r in regions:
        values = [r[k] for k in ('label','xmin','xmax','ymin','ymax')]
        if not all(type(v) is int for v in values):
            raise ValueError('Expected integer region')
        label,x0,x1,y0,y1=values
        if not (0 <= label <= 255 and 0 <= x0 <= x1 < width and 0 <= y0 <= y1 < height):
            raise ValueError('Invalid bounded region')


def _indices(regions, label, height):
    # Do not union overlapping rectangles: native loops visit every match.
    for r in regions:
        if r['label'] == label:
            for x in range(r['xmin'], r['xmax']+1):
                for y in range(r['ymin'], r['ymax']+1):
                    yield x * height + y


def initial_cells(flags, attrs, width, height, regions, static_label=0):
    """Pure x-major subset: tuple(+0, count1, count2, count4, attr16)."""
    _regions(regions, width, height)
    if len(flags) != width*height or len(attrs) != width*height:
        raise ValueError('Cell length mismatch')
    if type(static_label) is not int or not 0 <= static_label <= 255:
        raise ValueError('Invalid static label')
    if not all(type(f) is int and 0 <= f <= 255 for f in flags) or not all(type(a) is int and 0 <= a <= 65535 for a in attrs):
        raise ValueError('Invalid flags/attributes')
    cells=[[0, int(bool(f&1)), int(bool(f&2)), int(bool(f&4)) + int(101<=a<=32767), a]
           for f,a in zip(flags,attrs)]
    if static_label:
        for i in _indices(regions, static_label, height):cells[i][0]=1
    return tuple(tuple(c) for c in cells)


def native_apply(cells, width, height, regions, body):
    """Offline native subset, including uint8 wrap and non-restoring attr clear.

    Returns a new tuple; fully validates before touching the input. Caller
    owns entry identity and one-time delivery; this function has no sessions.
    """
    packet=parse_packet(body)
    _regions(regions, width, height)
    if len(cells) != width*height or any(len(c)!=5 or any(type(v) is not int or not 0<=v<=255 for v in c[:4]) or type(c[4]) is not int or not 0<=c[4]<=65535 for c in cells):
        raise ValueError('Invalid model cells')
    output=[list(c) for c in cells]
    for record in packet['records']:
        op,value=record['operation'],record['value']
        if op not in (1,2):continue
        for i in _indices(regions,record['label'],height):
            c=output[i]
            if op==1:
                c[4]=value if packet['native_apply'] else 0
                if c[4]>=101:c[3]=(c[3]+1)&255
            else:
                for channel,mask in enumerate((1,2,4),1):
                    if value&mask:
                        c[channel]=((c[channel]+1)&255 if packet['native_apply'] else max(0,c[channel]-1))
    return tuple(tuple(c) for c in output)


def decode_sct_slice(raw, offset, table):
    if len(table)!=512 or type(offset) is not int or offset<0:
        raise ValueError('Invalid SCT decoder input')
    return bytes(v ^ table[511-2*((offset+i)&255)] ^ table[247] ^ table[500] for i,v in enumerate(raw))


def evidence(client=None,server=None,client_asm=None,server_asm=None,map_sct=None):
    raw=FIXTURE.read_bytes()
    if sha(raw)!=FIXTURE_SHA256:raise ValueError('Unreviewed evidence fixture')
    f=json.loads(raw)
    windows=f['windows']+f['constants']
    for w in windows:
        data=bytes.fromhex(w['hex'])
        if len(data)!=w['end']-w['start'] or sha(data)!=w['sha256']:
            raise ValueError('Invalid evidence window')
    for source,path in dict(client=client,server=server).items():
        if path is None:continue
        from research_inventory import virtual_read
        data=Path(path).read_bytes()
        if sha(data)!=f['sources'][source]:raise ValueError('Unreviewed binary: '+source)
        for w in windows:
            if w['source']==source and virtual_read(data,w['start'],w['end']-w['start']).hex()!=w['hex']:
                raise ValueError('Binary window differs')
    for source,path in dict(client=client_asm,server=server_asm).items():
        if path is None:continue
        data=Path(path).read_bytes()
        if sha(data)!=f['sources'][source+'_asm']:raise ValueError('Unreviewed assembly')
        indexed=[]
        for line in data.decode().splitlines():
            m=re.match(r'^([0-9a-f]{8}) ',line) if source=='client' else re.match(r'^ ([0-9a-f]+):',line)
            if m:indexed.append((int(m[1],16),line))
        for w in f['windows']:
            if w['source']==source and [line for a,line in indexed if w['start']<=a<w['end']]!=w['disassembly']:
                raise ValueError('Assembly window differs')
    def read(source,address,size):
        matches=[w for w in windows if w['source']==source and w['start']<=address and address+size<=w['end']]
        if len(matches)!=1:raise ValueError('Ambiguous evidence read')
        w=matches[0];return bytes.fromhex(w['hex'])[address-w['start']:address-w['start']+size]
    if read('client',0x415024+0xee,1)!=b'\x6e' or struct.unpack('<I',read('client',0x414e3c+110*4,4))[0]!=0x414d2b:
        raise ValueError('EE jump table differs')
    for source,address,target in [('client',0x414d30,0x405ba0),('client',0x405c38,0x44ec10),('client',0x42f4f0,0x425460),('server',0x808853a,0x80e1330),('server',0x80e13a8,0x80d5dc0),('server',0x80d63c0,0x80ce130)]:
        b=read(source,address,5)
        if b[0]!=0xe8 or address+5+struct.unpack('<i',b[1:])[0]!=target:raise ValueError('Evidence call differs')
    table_raw=(Path(__file__).resolve().parents[1]/'gateway/cipher-table.json').read_bytes()
    if sha(table_raw)!=f['map_sct']['cipher_table_sha256']:raise ValueError('Cipher table differs')
    table=bytes(json.loads(table_raw))
    row=f['map_sct']['rows'][0]
    plain=decode_sct_slice(bytes.fromhex(row['encrypted_hex']),row['offset'],table)
    if plain.hex()!=row['plain_hex'] or plain.decode('gb18030')!=row['text'] or row['fields'][5]!='0':
        raise ValueError('176 row differs')
    if map_sct is not None:
        b=Path(map_sct).read_bytes()
        if sha(b)!=f['map_sct']['sha256'] or len(b)!=f['map_sct']['bytes']:raise ValueError('Unreviewed map SCT')
        p=decode_sct_slice(b,0,table)
        if sha(p)!=f['map_sct']['plain_sha256'] or b[row['offset']:row['offset']+row['bytes']].hex()!=row['encrypted_hex']:
            raise ValueError('SCT row/source differs')
        if [line for line in p.splitlines() if line.startswith(b'176\t')]!=[plain.rstrip(b'\r\n')]:
            raise ValueError('Ambiguous map176 configuration')
    return dict(scope=f['scope'],fixture_sha256=sha(raw),windows=len(f['windows']),
                window_bytes=sum(w['end']-w['start'] for w in f['windows']),opcode=238,
                initial_static_label_176=0,initial_ee_after_client69=True,empty_initial_ee_omitted=True,
                originals_checked={k:v is not None for k,v in dict(client=client,server=server,client_asm=client_asm,server_asm=server_asm,map_sct=map_sct).items()},
                synthetic_packets=[dict(label=p['label'],parsed=parse_packet(bytes.fromhex(p['hex']))) for p in f['synthetic_packets']])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('client','server','client-asm','server-asm','map-sct'):parser.add_argument('--'+name,type=Path)
    args=parser.parse_args()
    print(json.dumps(evidence(**vars(args)),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
