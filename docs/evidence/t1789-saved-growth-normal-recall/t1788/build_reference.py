from pathlib import Path
import hashlib,json
R=Path.cwd();D=R/'var/t1788';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
s=(R/'var/t1775/reentry_assets.py').read_text().replace('t1775','t1788').replace('t1772','t1787').replace('986','997').replace('987','998')
s=s.replace('Strict saved79/17; missing BA body retained','Strict saved210/62; older986 BA debt retained').replace('[79,17,211,62]','[210,62,211,62]').replace("'102369'","'104969'").replace('HP79/MP17/XP102369','HP210/MP62/XP104969')
a=s.index('def origin_bytes(p):');b=s.index('\ndef entry_proof',a);s=s[:a]+'def origin_bytes(p):return _same_level_origin_bytes(p)\n'+s[b:]
a=s.index('def load_reference():');b=s.index('\ndef compare_fresh',a)
load='''def load_reference():
 """Fixed997 settled growth endpoint; second recall rejected, not replayable."""
 for path,h in PINS.items():require(file_sha(path)==h,'Pinned997 evidence changed: '+path)
 r=fixed(CASE+'/report.json');a=fixed(AUDIT);lease=fixed(LEASE);post=fixed('var/t1787/root-replay/partial-replayed.json')
 require(r['status']==a['original_status']=='failed' and r['failure']['message']=='HTTP operation rejected/unknown; stop without retry' and not r['errors'],'Preserve exact original HTTP409 failure')
 require(a['status']=='root_actual997_two_settlements_and_rejected_second_recall_verified' and all(a[k]is True for k in ('full_assets_verified','full_motion_verified','full_RX_payload_coverage','prior995_saved_fields_verified')),'Exact full root observation')
 require(a['normal_recall_count']==1 and a['second_recall_HTTP_status']==409 and a['second_recall_wire_sent']is False and a['complete_six_pockets']is False,'Second recall remains unfinished')
 require(a['source_count']==len(r['source_sha256'])==616 and a['report_sha256']==lease['report_sha256']==PINS[CASE+'/report.json'] and a['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'] and a['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'],'Exact original source/report/raw binding')
 require(lease['status']=='released' and lease['slot']==2 and lease['offline_epoch']==a['offline_epoch']==998 and lease['normal_close_verified']is True and lease['root_audit_sha256']==PINS[AUDIT],'Root fresh released998')
 require(post['last_full_proof']['full_assets_verified']is True and post['last_full_proof']['motion']['full_motion_verified']is True and post['original_second_HTTP409']is True and post['second_recall_no_wire']is True,'Full separate last-state replay')
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 last=one_state(r,'root_failed_current_candidate_unvalidated');w=last['world'];p=w['pets']['0:0']
 require(last['epoch']==997 and len(rows)==170 and set(w['pets'])==KEYS and p['level']==22 and p['experience']=='104969' and p['stats'][10:14]==[210,62,211,62] and w['player']['level']==21 and w['player']['experience']=='97139' and w['player']['gold']==18762232 and w['skill_points']==4 and w['player']['stats'][10:14]==[76,15,76,15],'Exact current997 complete values')
 require(command_writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1},'Two summons/attacks, only one recall')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select',*(['/api/pets/summon','/api/attack','/api/pets/recall']*2),'/api/logout'] and [q['http_status']for q in r['requests']]==[200]*7+[409,200],'Exact HTTP sequence; no second recall wire')
 require(len(r['root_settlement_checks'])==2 and len(r['cycle_checkpoints'])==1 and a['attacks']==2 and a['moves']==0,'Both attacks already settled; no reuse')
 life=preparation_lifecycle(last,rows);require(equal(_rows(life.snapshot()['records']),w['pets']),'All actual canonical pets')
 op=r['growth_cycles'][1]['summon'];summon=positive_lifecycle(op['before'],op['after'],op['body'],op['body']['request_id'],preparation_lifecycle(op['before'],rows),rows,summon=True,pocket_slot=1,active_slot=0)
 require(summon['receipt']['status']=='confirmed' and equal(summon['receipt'],w['pet_operation']),'Second actual summon remains latest lifecycle operation')
 origin=origin_bytes(p);require(origin==origin_bytes(op['before']['world']['pets']['1:1']),'Exact second summon immutable source')
 import struct
 expected=bytearray(origin);expected[:2]=bytes((0,0));expected[61]=0
 for start,key in((37,'experience'),(45,'base_experience'),(53,'next_experience')):expected[start:start+8]=int(p[key]).to_bytes(8,'little')
 struct.pack_into('<14H',expected,62,*p['stats']);expected[100]=p['synergy']
 expectedview=view(p);expectedview['budget']=0
 require(equal(PetView.from_packet(bytes((0x67,))+expected).public()['view'],expectedview),'Expected serializer copy decodes every observed field')
 original=[q for q in c.logical_rows(rows)if q['data']=='67'+origin.hex()];require(len(original)==1,'Unique source67 from first actual recall')
 updates=[q for q in c.logical_rows(rows)if original[0]['received_ms']<q['received_ms']<=last['bridge_ms']and q['data'][:4]in('bc00','bd00','b600','b800')]
 require(not any(q['data'].startswith('b8')for q in updates) and len([q for q in updates if q['data'].startswith('b600')])==1,'One second-cycle pet XP update, no level substitution')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']];require(equal(tail,a['tail']),'Exact observed997 tail')
 from owner_pet_positive_assets import _remote_monster_tail
 entities=deepcopy(w['entities']);generation=w['entity_generation'];proof=[]
 for row in tail:generation,item=_remote_monster_tail(entities,generation,997,row);proof.append(item)
 require(equal(proof,a['tailproof'])and a['tail_owned_assets_changed']is False,'Actual remote-only tail proofs')
 t=r['terminal_state'];require(t['epoch']==998 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and equal(t['transport'],dict(last_close=dict(epoch=997,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))and r['normal_close_verified']is True,'Normal close997/offline998')
 counts=Counter(int(q['data'][:2],16)for q in c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}
 require(gaps=={0x65:1,0xce:1},'Full997 RX payload coverage with entry metadata only')
 mapping=dict(classification='fixed997_settled_current_active208_next_expected67',source_generation=p['generation'],resource=208,level=22,active_slot=0,origin_hex=origin.hex(),expected_hex=bytes(expected).hex(),offsets=[i for i in range(120)if origin[i]!=expected[i]],raw_updates=deepcopy(updates),budget=dict(before=3,expected_new67=0,offset=61),received_new67=False,persistence_verified=False)
 return dict(state=last,rows=rows,tail=tail,prior_combat=deepcopy(w['combat']),prior_pet_operation=deepcopy(w['pet_operation']),online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},offline_epoch=998,source_sha256=deepcopy(PINS),active_origin_mapping=mapping,original_run_status='failed',historical_full_RX_payload_coverage=True,historical986_missing_BA_preserved=True,historical_opaque_rehashed=False,authorization_granted=False,persistence_verified=False)
'''
s=s[:a]+load+s[b:];s=s.replace('historical_full_RX_payload_coverage=False','historical_full_RX_payload_coverage=True')
(D/'reentry_assets.py').write_text(s)
paths=['var/t1787-growth01/'+v for v in ('report.json','packets.ndjson','execution-sources.tar.gz')]+['var/t1787/root-audit.json','var/t1787/root-replay/partial-replayed.json','var/t1787-lease01.json']
(D/'pins.json').write_text(json.dumps({p:sha(p)for p in paths},indent=2)+'\n')
s=(R/'var/t1781/entry_after_fresh.py').read_text().replace('t1781','t1788').replace('T1781','T1788');a=s.index('PINS=');b=s.index('\nfor path,want',a);s=s[:a]+'PINS='+repr({p:sha(p)for p in ('var/t1788/reentry_assets.py','var/t1788/pins.json')})+s[b:];(D/'entry_after_fresh.py').write_text(s)
E=R/'var/t1789';E.mkdir(exist_ok=True)
s=(R/'var/t1782/growth_root.py').read_text().replace('t1782','t1789').replace('T1782','T1789').replace('t1781','t1788').replace('strict991','strict997').replace('Fixed991','Fixed997').replace('fixed991','fixed997').replace('\nROOT_REVIEWED=True','\nROOT_REVIEWED=False')
s=s.replace('var/t1780-growth01/report.json','var/t1787-growth01/report.json').replace('var/t1780-lease01.json','var/t1787-lease01.json').replace('==992','==998').replace('close991/offline992','close997/offline998').replace('released992','released998').replace('Exact991 zero-business','Exact997 two-settlement partial-cycle')
(E/'growth_root.py').write_text(s)
for name in ('inspect_closure.py','root_combination.py'):
 s=(R/'var/t1782'/name).read_text().replace('t1782','t1789').replace('T1782','T1789').replace('t1781','t1788')
 # New reference is one HP below full. Synthetic natural changes clamp at the real maximum.
 if name=='root_combination.py':s=s.replace('(hp+2).to_bytes',"(min(hp+2,fixture.s['world']['pets']['0:0']['stats'][12])).to_bytes")
 (E/name).write_text(s)
print('Created fixed997 reference and disabled existing recall wrapper; no game access')
