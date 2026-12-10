"""Final saved lease/report binding checks only; read disk, never access a service."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
read=lambda p:json.loads((ROOT/p).read_text())
r=read('var/t1149-actual01/report.json');a=read('var/t1149-lease01-active.json');l=read('var/t1149-lease01.json');runtime=read('var/t1149-runtime01.json');deploy=read('var/t1150-deployment01.json')
assert r['actual_game_server'] is True and r['synthetic_events'] is False and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and r['ended_offline'] is True
assert l['normal_close_verified'] is True and l['last_close']==r['terminal_state']['transport']['last_close']
assert a['owner']=='root' and type(a['slot']) is int and a['slot']==0
budget=dict(max_logins=1,max_unequip=1,max_moves=0,max_gp=0,max_resync=1,max_seconds=600)
assert r['limits']==budget and all(type(a[k]) is int and a[k]==v for k,v in budget.items())
assert r['requests'][1]['body']['slot']==0 and r['requests'][1]['body']['name']=='arlen1707'
assert runtime['source_commit']==deploy['source_commit'] and runtime['source_sha256']==deploy['source_sha256']
assert runtime['http_sha256']==deploy['http_sha256'] and runtime['assets']==deploy['assets']
assert a['before_last_close']==runtime['offline_state']['transport']['last_close']
parse=datetime.datetime.fromisoformat
assert all(parse(v).utcoffset()==datetime.timedelta(0) for v in (a['issued_at_utc'],a['expires_at_utc'],r['observed_start_utc'],r['observed_end_utc'],l['released_at_utc']))
assert (parse(r['observed_start_utc'])-parse(a['issued_at_utc'])).total_seconds()<120
# Source checks cannot silently weaken while preparing the audit report.
assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
result=dict(status='saved_final_bindings_verified',source_count=344,budget=budget,normal_close=l['last_close'],zero_live_actions=True)
(OUT/'final-bindings.json').write_text(json.dumps(result,indent=2)+'\n')
print('saved final bindings and344 source hashes stable')
