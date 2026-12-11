"""Pinned actual974 zero-business continuation; preserves initial rejected snapshot.
No auth/transport/action. Rechecks later original snapshot against accepted972.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,hashlib
from owner_pet_positive_assets import _remote_monster_tail
from dye807_assets import command_writes
from live_owned_session import require
import counter_learning_assets as c
ROOT=Path(__file__).resolve().parents[2]
CONFIG='var/t1768/zero-reference.json'
config=json.loads((ROOT/CONFIG).read_text());PINS=config['pins'];FILES=config['files'];OPAQUE_EVIDENCE=(FILES['archive'],)
EXTRA=(__file__,CONFIG,*[p for p in PINS if p not in OPAQUE_EVIDENCE])
def fixed_bytes(path):
 import gzip
 data=(ROOT/path).read_bytes();require(hashlib.sha256(data).hexdigest()==PINS[path],'Pinned zero-business continuation changed')
 return gzip.decompress(data)if path.endswith(('.json.gz','.ndjson.gz'))else data
def fixed(path):return json.loads(fixed_bytes(path))
def verify(reference):
 for path in PINS:fixed_bytes(path)
 rb=fixed_bytes(FILES['report']);raw=fixed_bytes(FILES['raw']);r=json.loads(rb);a=fixed(FILES['audit']);lease=fixed(FILES['lease']);rows=[json.loads(q)for q in raw.splitlines()]
 require(r['status']=='failed'and r['failure']['message']=='Exact current visibility generation'and not r['errors']and r['actual_game_server']is True and r['synthetic_events']is False,'Original974 failed readonly entry only')
 require(a['status']=='root_actual974_visibility_race_and_later_zero_business_entry_verified'and a['full_assets_verified']is True and a['full_motion_verified']is True and a['original_candidate_accepted']is False and a['later_original_snapshot_verified']is True,'Exact bounded root acceptance')
 require(a['report_sha256']==lease['report_sha256']==hashlib.sha256(rb).hexdigest() and a['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==hashlib.sha256(raw).hexdigest()and a['source_archive_sha256']==PINS[FILES['archive']],'Original report/raw/archive bound')
 require(lease['status']=='released'and lease['slot']==2 and lease['normal_close_verified']is True and lease['offline_epoch']==a['offline_epoch']==975 and lease['root_audit_sha256']==hashlib.sha256(fixed_bytes(FILES['audit'])).hexdigest(),'Released975 exact root audit')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(q['http_status']==200 for q in r['requests'])and not r.get('dispatch_moves')and not r.get('dispatch_business')and not r.get('growth_cycles'),'Zero business, no replay')
 states=[q['state']for q in r['steps']if q['step']=='root_failed_current'];require(len(states)==1,'Unique later original complete snapshot');last=states[0]
 proof=reference.compare_fresh(last,rows,current_start=r['clock_start'],current_fresh=r['clock_end'])
 require(c.raw_equal(proof,fixed(FILES['proof']))and proof['full_assets_verified']is True and last['epoch']==974,'Original later complete snapshot independently replays')
 require(last['world']['player']['cell']==[196,135]and last['latest'][0]['cell']==last['latest'][0]['target']==[196,135]and len(last['latest'])==1,'New66 confirms exact latest saved cell')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']];require(c.raw_equal(tail,a['tail']),'Original tail retained')
 entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tailproof=[]
 for q in tail:generation,pf=_remote_monster_tail(entities,generation,974,q);tailproof.append(pf)
 require(c.raw_equal(tailproof,a['tailproof'])and a['tail_owned_assets_changed']is False,'Only verified remote tail')
 terminal=r['terminal_state'];require(terminal['epoch']==975 and terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and terminal['ready']is False and terminal['connected']is False,'Actual complete offline975')
 require(c.raw_equal(terminal['transport'],dict(last_close=dict(epoch=974,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))and all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget')),'Normal finite original close974')
 require(command_writes(terminal)==command_writes(last)=={'zone:send:100':1,'zone:send:105':1},'No hidden business')
 counts=Counter(int(q['data'][:2],16)for q in c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};require({k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1},'Complete actual payload accounting')
 return dict(terminal=terminal,proof=proof,clock_end=r['clock_end'],epoch=974,offline_epoch=975,persistence_verified=False,game_actions=0)
