from pathlib import Path
import hashlib,json,difflib,shutil
R=Path.cwd(); B=R/'var/t1491'; C=B/'candidate'
files=['tools/build_preview.py','tests/assets/test_stun_assets.py','assets-manifest.json']
for n in files:
 p=B/'before'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/n).read_bytes())
shutil.copyfile(R/'var/t1483/candidate/tools/build_map_bgm_assets.py',C/'tools/build_map_bgm_assets.py')
p=(R/files[0]).read_text(); needle="    build_world_map(CLIENT, OUT/'world-map')\n";assert p.count(needle)==1
(C/files[0]).write_text(p.replace(needle,needle+"    from build_map_bgm_assets import build as build_map_bgm\n    build_map_bgm(CLIENT, OUT/'map-bgm')\n"))
p=(R/files[1]).read_text();needle="            'decode': [], 'map_registered_regions': [],";assert p.count(needle)==1
(C/files[1]).write_text(p.replace(needle,"            'build_map_bgm_assets': ['build'],\n"+needle))
m=json.loads((R/'assets-manifest.json').read_text());assert len(m['files'])==279
old=dict(m['files']); new={}
for p in sorted((R/'var/t1483/build02').iterdir()):
 n='map-bgm/'+p.name;assert n not in old
 new[n]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
m['files'].update(new);m['files']=dict(sorted(m['files'].items()))
m['description']+=' Includes pinned original map057 BGM track101 bytes and source manifest; playback lifecycle and original loop-count semantics are verified separately.'
(C/'assets-manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
assert {n:m['files'][n] for n in old}==old
(B/'new-cache-entries.json').write_text(json.dumps(new,indent=2)+'\n')
# Read-only verification, no rebuild of existing cache.
actual={}
for n,v in old.items():
 p=R/'web'/n;raw=p.read_bytes();actual[n]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()};assert actual[n]==v,n
(B/'old279-cache-before.json').write_text(json.dumps(actual,indent=2)+'\n')
print('candidate prepared; original 279 cache bytes verified')
