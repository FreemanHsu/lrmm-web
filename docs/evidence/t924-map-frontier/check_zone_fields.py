#!/usr/bin/env python3
"""Root-requested bounded s_zone field evidence, three pinned original payloads.

No SQL/network/config access. Not a full active MyISAM row inventory.
"""
import hashlib,json,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from research_hp_item import RawExt
from research_basic_shop import lp_fields
PINS={'s_zone.frm':'717849678b3ef89e02b3de7c8885110faf3394aebc905a25aab755b6da1de1bd',
      's_zone.MYD':'f592e11c8f340ad2f2cc6f4d27117d884dba7344c7b80d055d6832ba3b639bb0'}
FIELDS=['idx','name','mob_able','revive_zone_layernum','nonPkZoneLayernum',
        'dual_zone_layernum','min_mob','max_mob','mob_peruser','min_level','max_level',
        'restriction','item_idx','CollisionLayer','RootZone','Ability','mob_damage_rate',
        'PkZoneFlag','dropitemidx','dropItemCond']
PAYLOADS=[(150,'013312e9a9ace59089e588a9e5a194e58c97e983a8013103323534013001300334303003363030013201310431303030013001300130013001300131013001300130'),
          (367,'013615e9a9ace59089e588a9e5a194e8a5bfe6b5b7e5b2b8013103323534013001300334303003363030013201310431303030013001300130013001300131013001300130'),
          (1259,'02323318e7b1b3e6a0bce7919ee5a194e58d97e983a8e88d89e58e9f013103323534013001300331333003313830013201310431303030013001300130013001300131013001300130')]
fs=RawExt(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
tables={}
try:
    for name in PINS:
        parent=2
        for part in ('var','lib','mysql','S_Data',name):
            raw,at=fs.content(parent),0
            while at<len(raw):
                child,length,count,_=struct.unpack_from('<IHBB',raw,at)
                assert length>=8 and at+length<=len(raw)
                if child and raw[at+8:at+8+count]==part.encode():
                    parent=child
                    break
                at+=length
            else:raise FileNotFoundError(part)
        data=fs.content(parent)
        assert hashlib.sha256(data).hexdigest()==PINS[name]
        tables[name]=data
finally:fs.f.close()
field_bytes=b'\xff'.join(f.encode() for f in FIELDS)+b'\xff'
assert tables['s_zone.frm'][13302:13302+len(field_bytes)]==field_bytes
rows=[]
for offset,hexd in PAYLOADS:
    payload=bytes.fromhex(hexd)
    assert tables['s_zone.MYD'][offset:offset+len(payload)]==payload
    values=lp_fields(payload,20)
    rows.append({'offset':offset,'hex':hexd,'fields':dict(zip(FIELDS,values))})
print(json.dumps({'scope':'three fixed original payloads and pinned FRM column names; not current deployment or complete active rows',
    'source_sha256':PINS,'frm_column_offset':13302,'columns':FIELDS,'rows':rows,
    'semantic_boundary':'Field names/values only. No new interpretation of entry predicates or bit flags.'},ensure_ascii=False,indent=2))
