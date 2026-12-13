"""Read 1707 S_Data static records. Reject unexpected blocks, truncation or count drift."""
from pathlib import Path
import sys
import struct
from snapshot import DB, digest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'b'))
from schema import parse

def text(raw):
    for encoding in ('utf8', 'gb18030'):
        try:
            return raw.decode(encoding)
        except UnicodeError:
            continue
    return 'hex:' + raw.hex()

def packed(raw, fields):
    numbers = sum(c['code'] != 15 for c in fields)
    size = (numbers + 7) // 8
    zero = int.from_bytes(raw[:size], 'little')
    head = fields[0]['row_offset']
    nulls = int.from_bytes(raw[size:size + head], 'little')
    at, result = size + head, {}
    for c in fields:
        if c['code'] == 15:
            length = raw[at]
            at += 1
            assert length < c['bytes']
            value = text(raw[at:at + length])
            at += length
        else:
            if zero & 1:
                value = 0
            else:
                part = raw[at:at+c['bytes']]
                at += c['bytes']
                if c['code'] == 4:
                    value = struct.unpack('<f', part)[0]
                else:
                    value = int.from_bytes(part, 'little', signed=bool(int(c['flag'],16)&1))
            zero >>= 1
        if c['nullable']:
            if nulls & 1:
                value = None
            nulls >>= 1
        result[c['name']] = value
    assert at == len(raw) and not zero, (at, len(raw), zero)
    return result

def read(fs, t):
    frm, idx, data = [fs.load(DB + t + '.' + ext) for ext in ('frm','MYI','MYD')]
    fields, _ = parse(frm)
    count = int.from_bytes(idx[28:36], 'big')
    deleted = int.from_bytes(idx[36:44], 'big')
    split = int.from_bytes(idx[44:52], 'big')
    assert idx[:4] == bytes.fromhex('fefe0701') and not deleted and split == count
    records = []
    pos = 0
    width = max(7, int.from_bytes(frm[16:18], 'little'))
    while pos < len(data):
        flag = data[pos]
        if idx[5] & 1:
            assert flag in (1,3), (t,pos,flag)
            length = int.from_bytes(data[pos+1:pos+3], 'big')
            start = pos + (3 if flag == 1 else 4)
            end = start + length + (0 if flag == 1 else data[pos+3])
            assert end % 4 == 0 and end <= len(data) and not any(data[start+length:end])
            row = packed(data[start:start+length], fields)
        else:
            assert flag == 255 and pos + width <= len(data)
            end, row = pos + width, {}
            for c in fields:
                i = pos + c['row_offset']
                raw = data[i:i+c['bytes']]
                row[c['name']] = (text(raw.rstrip(b' ')) if c['code']==254 else
                                  int.from_bytes(raw,'little', signed=bool(int(c['flag'],16)&1)))
        records.append(dict(offset=pos,**row))
        pos = end
    assert len(records)==count and pos==len(data), (t,len(records),count)
    return records, dict(id=t,source='SNAP:'+DB+t+'.MYD',status='verified',size=pos,
        mode='dynamic' if idx[5]&1 else 'fixed',blocks=split,deleted=deleted,active=count,
        decoded=len(records),MYD=digest(data),MYI=digest(idx),frm=digest(frm))
