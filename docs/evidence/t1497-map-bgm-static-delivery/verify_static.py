"""Read-only existing loopback delivery; no login/token API or process mutation."""
from pathlib import Path
import hashlib,json,subprocess,urllib.request,datetime
R=Path('/Users/jun/Repos/lrmm-web');OUT=R/'var/t1497';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=read(R/'var/t1478-deployment01.json');old=read(R/'var/t1492/assets-manifest-before.json')['files'];manifest=read(R/'assets-manifest.json')['files']
assert not(OUT/'delivery.json').exists()
for p,h in d['source_sha256'].items():assert sha(R/p)==h,p
for kind in ('gateway','ssh'):
 actual=subprocess.check_output(['ps','-p',str(d[kind+'_pid']),'-o','lstart='],text=True).strip();assert actual==d[kind+'_lstart'].strip(),kind
listeners=subprocess.check_output(['lsof','-nP','-a','-p',str(d['gateway_pid']),'-iTCP','-sTCP:LISTEN'],text=True);assert '127.0.0.1:18800' in listeners and '*:'not in listeners and '[::]:'not in listeners
assert len(old)==279 and len(manifest)==282 and all(manifest[k]==v for k,v in old.items())
for p,v in manifest.items():assert (R/'web'/p).stat().st_size==v['bytes']and sha(R/'web'/p)==v['sha256'],p
for name in ('t1489','t1484','t1477'):assert read(R/f'var/{name}-lease01.json')['status']=='released'
def get(p):
 with urllib.request.urlopen('http://127.0.0.1:18800/'+p,timeout=10)as res:
  assert res.status==200;data=res.read(16*1024*1024+1);assert len(data)<=16*1024*1024;return data
def state():
 s=json.loads(get('api/state'));assert s['mode']=='standalone'and s['phase']=='offline'and s['epoch']==886 and s['world']is None and s['pending']is None and s['latest']==[]and not s['ready']and not s['connected'];assert s['transport']['zone_connections']==0 and s['transport']['handoffs']==[]and s['transport']['last_close']==dict(epoch=885,complete=True,roles=['login','manager','zone']);return s
before=state();paths=set(d['http_sha256'])|{'index.html','world-player.js','map-bgm-ui.js','map-bgm/map-bgm-assets.js','map-bgm/101.mp3','map-bgm/manifest.json'};verified={}
for p in sorted(paths):
 b=get(p);assert b==(R/'web'/p).read_bytes(),p;verified[p]=hashlib.sha256(b).hexdigest()
after=state();assert all(before[k]==after[k]for k in ('epoch','phase','world','pending','transport','latest','ready','connected','entry_generation','retry'))
out=dict(status='verified_static_map057_music_delivery',verified_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),backend_load_commit=d['source_commit'],backend_sources_unchanged=len(d['source_sha256']),gateway_pid=d['gateway_pid'],ssh_pid=d['ssh_pid'],process_starts_unchanged=True,loopback_only=True,manifest_sha256=sha(R/'assets-manifest.json'),cache_count=len(manifest),old_cache_unchanged=len(old),http_sha256=verified,offline_epoch=886,last_close=after['transport']['last_close'],game_POSTs=0,service_restarted=False,live_music_playback_verified=False,windows_verified=False)
(OUT/'delivery.json').write_text(json.dumps(out,indent=2)+'\n');(OUT/'offline-after.json').write_text(json.dumps(after,indent=2)+'\n');print(json.dumps({k:out[k]for k in ('status','backend_sources_unchanged','cache_count','old_cache_unchanged','offline_epoch','game_POSTs','service_restarted')}));print('HTTP assets',len(verified))
