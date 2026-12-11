"""Pinned T1768 zero-game auth cancellation; no transport or business actions."""
from pathlib import Path
import hashlib,json,gzip
from owned_auth_cancel import cancel_boundary
from live_owned_session import require
from counter_learning_assets import raw_equal as equal
ROOT=Path(__file__).resolve().parents[2];CONFIG='var/t1770/auth-reference.json'
config=json.loads((ROOT/CONFIG).read_text());PINS=config['pins'];FILES=config['files']
OPAQUE_EVIDENCE=(FILES['archive'],);EXTRA=(__file__,CONFIG,*[p for p in PINS if p not in OPAQUE_EVIDENCE])
def data(p):
 b=(ROOT/p).read_bytes();require(hashlib.sha256(b).hexdigest()==PINS[p],'Pinned auth-only evidence changed')
 return gzip.decompress(b)if p.endswith(('.json.gz','.ndjson.gz'))else b
def fixed(p):return json.loads(data(p))
def verify(previous):
 for p in PINS:data(p)
 r=fixed(FILES['report']);a=fixed(FILES['audit']);c=fixed(FILES['cancel']);lease=fixed(FILES['lease'])
 initial=next(q['state']for q in r['steps']if q['state']['phase']=='offline')
 keys=('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')
 require(all(equal(initial[k],previous['terminal'][k])for k in keys),'Exact prior zero-game offline975 boundary')
 require(r['status']=='failed_cleanup'and r['failure']['message']=='Authentication epoch/retry chain exceeds bound'and r['cleanup_error']['message']=='Every earlier pure-auth attempt needs an observed complete close','Original failed auth-only report retained')
 require(r['source_hashes_stable']is True and r['within_root_budget']is True and not r['normal_close_verified']and not r['ended_offline'],'Original failed cleanup not rewritten')
 require(not r.get('dispatch_business')and not r.get('dispatch_moves')and not r.get('growth_cycles')and data(FILES['raw'])==b'','Zero gameplay')
 proof=cancel_boundary(initial,c['before'],r['requests'],c['auth_events'])
 require(proof['context']['epoch']==980 and c['status']=='verified_owned_auth_cancel_no_zone'and c['earlier_close_observations_complete']is False and c['game_world_entered']is False,'Exact root cancel evidence')
 require(c['body']==dict(epoch=980,selection_id=proof['selection_id'])and c['http_status']==200 and c['response']==dict(offline=True,epoch=981)and c['normal_close_verified']is True,'Actual single guarded cancel result')
 end=c['after'];require(end['epoch']==981 and end['retry']==4 and end['mode']=='standalone'and end['phase']=='offline'and end['world']is None and end['pending']is None and end['connected']is False and end['ready']is False and end['latest']==[],'Complete actual offline981')
 require(equal(end['transport'],dict(last_close=dict(epoch=980,complete=True,roles=['login','manager']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])),'Current actual complete close980')
 rh=hashlib.sha256(data(FILES['report'])).hexdigest();rawh=hashlib.sha256(data(FILES['raw'])).hexdigest();ah=hashlib.sha256(data(FILES['audit'])).hexdigest()
 require(a['status']=='root_owned_auth976_980_cancel981_verified_no_zone'and a['report_sha256']==lease['report_sha256']==c['original_report_sha256']==rh and a['raw_sha256']==r['raw_sha256']==lease['raw_sha256']==rawh and a['source_archive_sha256']==PINS[FILES['archive']]and a['cancel_proof_sha256']==hashlib.sha256(data(FILES['cancel'])).hexdigest(),'Root immutable evidence bindings')
 require(a['character_selected']is False and a['game_actions']==0 and a['game_assets_changed']is False and a['new_game_persistence_verified']is False and a['current_normal_close_verified']is True and a['earlier_complete_close_observations_available']is False,'Only actual zero-game cancellation accepted')
 require(lease['owner']=='root'and lease['status']=='released'and lease['slot']==2 and lease['before_offline_epoch']==975 and lease['offline_epoch']==981 and lease['normal_close_verified']is True and lease['root_audit_sha256']==ah,'Actual root lease released981')
 return dict(terminal=end,closed_utc=c['cancel_utc'],proof=proof,game_actions=0,new_game_persistence_verified=False)
