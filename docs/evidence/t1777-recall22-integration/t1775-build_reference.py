from pathlib import Path
import hashlib,json
R=Path.cwd();s=(R/'var/t1757/reentry_assets.py').read_text().replace('t1757','t1775').replace('t1754','t1772').replace('961','986').replace('962','987').replace('90669','102369').replace('82839','94539').replace('13476166','17973959').replace('len(rows)==419','len(rows)==96').replace('==615','==616').replace('[177,140]','[196,135]')
s=s.replace('root_actual986_level21_observed_with_missing_BA_payload','root_actual986_pet22_observed_with_missing_ignored_BA')
s=s.replace("r['failure']['message']=='Every cumulative RX needs exact captured body: 0xba'", "r['failure']['message']=='Unreviewed current event type; metadata retained, no further business'")
s=s.replace("post['second_captured_settlement']", "post['captured_settlement']")
s=s.replace("active['level']==21", "active['level']==22").replace("p['level']==21", "p['level']==22").replace("level=21,active_slot=0", "level=22,active_slot=0")
s=s.replace('[196,60,196,60]','[79,17,211,62]').replace('Strict saved196/60','Strict saved79/17').replace('Lv21 HP196/MP60/XP84169','Lv22 HP79/MP17/XP102369')
s=s.replace("'zone:send:141':2,'zone:send:122':2,'zone:send:140':1", "'zone:send:141':1,'zone:send:122':1")
s=s.replace("['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/attack','/api/logout']", "['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/logout']")
s=s.replace('Exactly two sent attacks, two summons and one recall','One sent attack and summon, no recall').replace('Exactly eight actual HTTP200','Exactly five actual HTTP200').replace("a['second_attack_sent']", "a['attack_sent']").replace("a['second_cycle_accepted']", "a['cycle_accepted']")
a=s.index('def origin_bytes(p):');b=s.index('\ndef entry_proof',a)
s=s[:a]+'''def origin_bytes(p):
 """Only fixed986's canonical B8 transition may differ from immutable origin."""
 try:return _same_level_origin_bytes(p)
 except AssertionError:
  origin=p.get('origin',{});raw=bytes.fromhex(origin.get('record_hex',''))
  require(len(raw)==120 and sha(raw)==origin.get('raw_hash')=='ec04c63c30bae1814b1a0f99416532c3ba413b24e3366948e445e4e0f6888bcc','Exact actual986 immutable Lv21 origin')
  require(origin['storage']==origin['slot']==1 and raw[:2]==bytes((1,1)) and p['storage']==p['slot']==0 and p['generation']==7 and p['resource']==208 and p['variant']==0 and p['level']==22 and p['experience']=='102369','Only fixed observed986 current level22 identity')
  original=PetView.from_packet(bytes((0x67,))+raw).public()['view']
  require(original['level']==21 and original['experience']=='101069' and original['name']==p['name'],'Original21 source immediately before actual986 summon')
  return raw
''' +s[b:]
a=s.index(' origin=origin_bytes(p);expected=');b=s.index(" tail=[",a)
s=s[:a]+''' op=r['growth_cycles'][0]['summon'];summon=positive_lifecycle(op['before'],op['after'],op['body'],op['body']['request_id'],preparation_lifecycle(op['before'],rows),rows,summon=True,pocket_slot=1,active_slot=0)
 require(summon['receipt']['status']=='confirmed' and equal(summon['receipt'],w['pet_operation']),'Original sole summon remains actual latest lifecycle operation')
 origin=origin_bytes(p);require(origin==origin_bytes(op['before']['world']['pets']['1:1']),'Exact immutable actual source')
 import struct
 expected=bytearray(origin);expected[:2]=bytes((0,0));expected[35:37]=p['level'].to_bytes(2,'little');expected[61]=0
 for start,key in((37,'experience'),(45,'base_experience'),(53,'next_experience')):expected[start:start+8]=int(p[key]).to_bytes(8,'little')
 struct.pack_into('<14H',expected,62,*p['stats']);expected[100]=p['synergy']
 expectedview=view(p);expectedview['budget']=0
 require(equal(PetView.from_packet(bytes((0x67,))+expected).public()['view'],expectedview),'Expected serializer copy must decode to all observed current fields')
 original=[q for q in c.logical_rows(rows)if q['data']=='67'+origin.hex()];require(len(original)==1,'Unique current original67')
 updates=[q for q in c.logical_rows(rows)if original[0]['received_ms']<q['received_ms']<=last['bridge_ms']and q['data'][:4]in('bc00','bd00','b600','b800')]
 require([q['data'][:4]for q in updates]==['bc00','bd00','b800','b600','bc00','bd00','bd00']and updates[-2]['data']=='bd000a4f00'and updates[-1]['data']=='bd000b1100','Exact original current stats/level/XP/79HP17MP chain')
''' +s[b:]
s=s.replace("source_generation=p['generation'],resource=208,level=22,active_slot=0", "source_generation=p['generation'],resource=208,level=22,active_slot=0")
(R/'var/t1775/reentry_assets.py').write_text(s)
paths=['var/t1772-growth01/report.json','var/t1772-growth01/packets.ndjson','var/t1772-growth01/execution-sources.tar.gz','var/t1772/root-audit.json','var/t1772/root-replay/postfailure-replayed.json','var/t1772-lease01.json'];sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
(R/'var/t1775/pins.json').write_text(json.dumps({p:sha(p)for p in paths},indent=2)+'\n')
s=(R/'var/t1757/entry_after_fresh.py').read_text().replace('t1757','t1775').replace('T1757','T1775');a=s.index('PINS=');b=s.index('\nfor path,want',a);s=s[:a]+'PINS='+repr({p:sha(p)for p in ('var/t1775/reentry_assets.py','var/t1775/pins.json')})+s[b:];(R/'var/t1775/entry_after_fresh.py').write_text(s)
