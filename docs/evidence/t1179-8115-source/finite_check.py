"""Finite original8115/type gate verification. No server/client execution."""
import hashlib,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import virtual_read
from pet_synthesis import synthesis_query_request
from pet_synthesis_execution import synthesis_execute_request
h=lambda b:hashlib.sha256(b).hexdigest()
d=json.loads((OUT/'source-evidence.json').read_text());rows={r['item']:r for r in d['item_rows']};checks=[]
for item,nonzero,effect in [(8115,dict(idx=8115,type=4,maxCnt=999,equip_type=5,ech_type0=6,ech_typenum0=11,restrict_type=262),['6','11','0']),(8114,dict(idx=8114,type=8,equip_type=1,ech_type0=9,ech_typenum0=3,ech_x0=110,restrict_type=262),['9','3','110'])]:
 nums={k:int(v) for k,v in rows[item]['fields'].items() if k!='name'}
 assert len(nums)==49 and {k:v for k,v in nums.items() if v}==nonzero
 assert len(rows[item]['effects'])==1 and rows[item]['effects'][0]['values'][2:5]==effect
 checks.append(dict(check='complete49_and_single_actual_effect',item=item,status='pass'))
client={r[0]:r for r in d['client_rows']};assert client['8115'][7]=='999' and client['8115'][9]=='4' and client['8115'][13]=='5';assert client['8114'][9]=='8'
checks.append(dict(check='client_catalog_correspondence',status='pass'))
windows=[]
for kind,label,lo,hi in [('client','material_type8_gate',0x4a0894,0x4a08ae),('server','material_type8_gate',0x80cafb7,0x80caff0),('server','material_invalid_return_minus1',0x80cb14e,0x80cb15a),('server','query_minus1_stops_normal_rate',0x80cc4a6,0x80cc4b4),('server','execute_requires1_before_random',0x80cb624,0x80cb641),('server','material_effect9_dispatch',0x80cb036,0x80cb081),('server','random_draw_later',0x80cb81f,0x80cb83a),('server','material_consumption_later',0x80cbd12,0x80cbe10)]:
 path=next(Path(p) for p in d['sources'] if p.endswith('MixMaster.exe' if kind=='client' else '/ZoneServer'))
 binary=path.read_bytes();assert h(binary)==d['sources'][str(path)]
 raw=virtual_read(binary,lo,hi-lo)
 enclosing=next(w for w in d['windows'] if w['source']==kind and int(w['start'],16)<=lo and int(w['end'],16)>=hi)
 pattern=r'^([0-9a-f]{8}) ' if kind=='client' else r'^\s*([a-f0-9]+):'
 lines=[l for l in enclosing['assembly'].splitlines() if (m:=re.match(pattern,l)) and lo<=int(m[1],16)<hi]
 windows.append(dict(source=str(path),label=label,start=hex(lo),end_exclusive=hex(hi),hex=raw.hex(),sha256=h(raw),assembly='\n'.join(lines)))
assert 'cmp byte ptr [edx + 0xd2e6db], 8' in windows[0]['assembly']
assert '0x83ccfb1], 0x8' in windows[1]['assembly'] and '0x80cb14e' in windows[1]['assembly']
checks.append(dict(check='client_and_server_original_type8_reject_type4_before_effects',status='pass'))
assert synthesis_query_request(1,0,1)==bytes.fromhex('c10100015050')
assert synthesis_execute_request(1,100,0,1)==bytes.fromhex('a0016400015050')
checks.append(dict(check='existing_default_codecs_remain_no_material80_80',status='pass'))
(OUT/'precise-windows.json').write_text(json.dumps(windows,indent=2)+'\n')
(OUT/'finite-checks.json').write_text(json.dumps(dict(status='pass',checks=checks,scope='source_consistency_not_game_execution',original_sources=d['sources'],static_image='/Users/jun/Documents/lrmm/server-test/run/root-read.raw',static_members={f'/var/lib/mysql/S_Data/{k}':v for k,v in d['static_table_sha256'].items()},image_whole_hash_claimed=False),indent=2)+'\n')
print(json.dumps(dict(status='pass',checks=len(checks),exact_binary_windows=len(windows),conclusion='8115_type4_not_synthesis_material'),indent=2))
