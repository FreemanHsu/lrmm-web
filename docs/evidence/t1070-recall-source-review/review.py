"""Fixed local read-only T1070 source/actual evidence, writes only sibling artifacts."""
from copy import copy
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway'), str(ROOT/'tests/browser')]
from research_inventory import virtual_read
from protocol import crypt, TABLE
from test_pet_target_live import preparation_lifecycle, preparation_frames, PetRecall, _rows

BASE = Path('/Users/jun/Repos/lrmm-web')
OUT = Path(__file__).parent
paths = {
    'server': BASE/'var/research-sources/ZoneServer',
    'asm': BASE/'var/research-sources/ZoneServer.asm',
    'item_sct': Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/item.sct'),
    'actual_report': BASE/'var/t1068-preparation01/report.json',
    'actual_raw': BASE/'var/t1068-preparation01/packets.ndjson',
}
pins = dict(server='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
    asm='dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea',
    item_sct='57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323',
    actual_report='4b73e80bc340911aa827550bdd3fe750955a3ea88c0de2c2998f15a0f76c988d',
    actual_raw='c4b8316ae58460028d4b38d3eba89c815d6ff465db2c208b5b0fe7adc41355c7')
blobs = {k:p.read_bytes() for k,p in paths.items()}
for k,b in blobs.items(): assert hashlib.sha256(b).hexdigest()==pins[k], k+' SHA drift'
source = {k:dict(path=str(paths[k]),size=len(b),sha256=pins[k]) for k,b in blobs.items()}
asm = blobs['asm'].decode().splitlines(); server=blobs['server']
windows = []
for label,start,end in (
    ('BattleOff source defaults refresh and BC',0x80ab620,0x80ab74d),
    ('BattleOff remaining synergy branch',0x80ab74d,0x80ab8b2),
    ('Recall calls BattleOff then copies full H then removes active',0x80abbfb,0x80abc65),
    ('Recall 8E enqueue then full pocket67',0x80abd3b,0x80abd6a),
    ('Refresh starts with zero maximums and base attributes',0x8098ea0,0x8098f53),
    ('Refresh base maxMP plus accumulated maxMP',0x809963b,0x809966c),
    ('Refresh optional maxMP effect when bool true',0x8099767,0x80997be),
    ('Battle Refresh calls Info Refresh false false',0x8099870,0x80998a9),
    ('Replace hero effect vector and merge with own effect',0x80958f0,0x80959a3),
    ('Apply combined HP MP percent truncate and cap',0x80a2ba0,0x80a2c9e),
    ('Default effects percent branch and dispatch',0x806b0c0,0x806b0e1),
    ('Percent merge sum minus100',0x806b040,0x806b083),
    ('BC clamp writes original object then serializes stats',0x8092b90,0x8092c81),
    ('LimitWord addition ceiling',0x80904f0,0x809050b),
):
    raw=virtual_read(server,start,end-start)
    lines=[line for line in asm if (m:=re.match(r'\s*([0-9a-f]+):',line)) and start<=int(m[1],16)<end]
    windows.append(dict(label=label,start=hex(start),end_exclusive=hex(end),size=len(raw),
                        sha256=hashlib.sha256(raw).hexdigest(),hex=raw.hex(),assembly=lines))
constants={}
for name,addr,fmt in (('default_effect27_branch',0x812af88+27*4,'<I'),
                      ('match_effect27_branch',0x812aee4+27*4,'<I'),('percent_divisor',0x8127bc0,'<f')):
    raw=virtual_read(server,addr,4);constants[name]=dict(address=hex(addr),hex=raw.hex(),value=struct.unpack(fmt,raw)[0])
assert constants['default_effect27_branch']['value']==0x806b0d6
assert constants['match_effect27_branch']['value']==0x806b060
assert constants['percent_divisor']['value']==100.0
items={}
for line in crypt(blobs['item_sct'],123,TABLE[500]).decode('gb18030').splitlines():
    cols=line.split('\t')
    if cols[0] in ('3709','9002','9005'):
        items[cols[0]]=dict(columns=cols,line_sha256=hashlib.sha256(line.encode()).hexdigest(),
                            authority='original_client_description_not_current_server_SQL')
report=json.loads(blobs['actual_report']);steps={r['step']:r['state'] for r in report['steps']}
before,after=steps['recall_confirm_before_0'],steps['recall_confirmed_0']
rows=[json.loads(line) for line in blobs['actual_raw'].splitlines()]
prefix=[r for r in rows if r['epoch']==744 and r['received_ms']<=before['bridge_ms']]
suffix=[r for r in rows if r['epoch']==744 and before['bridge_ms']<r['received_ms']<=after['bridge_ms']]
requests=[r for r in report['requests'] if r['path']=='/api/pets/recall'];assert len(requests)==1
body=requests[0]['body'];assert body['expected_source']==before['world']['pets']['0:0']
life=preparation_lifecycle(before,prefix);tracker=PetRecall(body['request_id'],0,life);events=[]
for row in preparation_frames(suffix,744,before['world']['player']['entity_id']):
    prior=copy(life);seq=life.snapshot()['last_sequence']+1;packet=bytes.fromhex(row['data'])
    life.apply(packet,744,seq);result=tracker.observe(packet,prior,life,744,seq)
    events.append(dict(raw=row,result=result))
assert result=='confirmed' and _rows(life.snapshot()['records'])==after['world']['pets']
old=body['expected_source'];new=after['world']['pets']['1:0']
changes=[dict(index=i,before=a,after=b) for i,(a,b) in enumerate(zip(old['stats'],new['stats'])) if a!=b]
assert [x['index'] for x in changes]==[11,13]
assert old['stats'][4]+10==new['stats'][13]==211 and old['stats'][11]==old['stats'][13]==295
assert new['stats'][11]==min(old['stats'][11],new['stats'][13])
assert int(211*140/100)==295
assert all(p==after['world']['pets'][k] for k,p in before['world']['pets'].items() if k!='0:0')
actual=dict(status_unchanged=report['status'],original_failure=report['failure'],before=before,after=after,
    body=body,suffix=suffix,pure_events=events,pure_receipt=dict(tracker.public(),status='confirmed'),
    changed_stat_indices=changes,non_source_seven_exact=True,persistence_verified=False,
    source_old_raw_hash=old['raw_hash'],source_new_raw_hash=new['raw_hash'],
    inferred_percent=dict(base=211,hero_items=[9002,9002],client_description_percent_each=20,
                         combined_percent=140,truncated_active=295,removed_hero_percent=100),
    source_profiles={k:dict(resource=p['resource'],stats=p['stats'],equipment_slots=p['equipment_slots'],
                           equipment_items=p['equipment_items'],synergy=p['synergy'])
                     for k,p in before['world']['pets'].items() if k.startswith('0:')})
result=dict(scope='local static and archived actual evidence only; no DB/network/process/runtime execution',
    sources=source,windows=windows,constants=constants,client_items=items,actual=actual,
    current_server_config_directly_verified=False,runtime_instruction_trace=False,persistence_verified=False)
(OUT/'source-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
for k,p in paths.items(): assert hashlib.sha256(p.read_bytes()).hexdigest()==pins[k]
print(json.dumps(dict(source_SHA_checks=len(pins),native_windows=len(windows),pure_actual_744='confirmed',
    changed_indices=[11,13],original_status=report['status'],all_inputs_unchanged=True,persistence_verified=False)))
