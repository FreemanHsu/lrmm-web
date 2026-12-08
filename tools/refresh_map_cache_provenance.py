"""Refresh only reviewed manifest provenance in existing map caches.

Run build_playable_maps for new maps first. Validate original region metadata,
all existing asset hashes, and the sole permitted byte substitution before any
writes. No game service, credentials, atlas rebuild or relaxed source guards.
"""
import argparse
import hashlib
import json
from pathlib import Path
from build_world import MAPS, parse_map
from decode import ROOT as DATA, OUT, PROJECT
import map_registered_regions as regions


def sha(raw):return hashlib.sha256(raw).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--previous-manifest-sha',required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh evidence output required')
    old=a.previous_manifest_sha.encode('ascii');new=regions.MANIFEST_SHA256.encode('ascii')
    if len(old)!=64 or any(c not in b'0123456789abcdef' for c in old) or old==new:p.error('Exact previous SHA required')
    manifest_path=PROJECT/'assets-manifest.json';manifest=json.loads(manifest_path.read_text())
    for name,meta in manifest['files'].items():
        raw=(OUT/name).read_bytes()
        assert sha(raw)==meta['sha256'] and len(raw)==meta['bytes'],name
    pending=[];maps=[]
    for mid in MAPS:
        folder=OUT if mid=='057' else OUT/'maps'/mid
        original=(DATA/'map'/f'{mid}.xmp').read_bytes()
        expected=regions.prepare(mid,original,parse_map(original),lambda relative:(DATA/relative).read_bytes(),profile=regions.PROFILE)
        for name in ('world.json','world-data.js','world-validation.json'):
            path=folder/name;raw=path.read_bytes();updated=raw
            if old in raw:
                assert raw.count(old)==1 and new not in raw,path
                updated=raw.replace(old,new,1)
            else:assert raw.count(new)==1,path
            if name=='world-data.js':
                prefix=('window.MAP_WORLDS = window.MAP_WORLDS || {}; window.MAP_WORLDS['+json.dumps(mid)+'] = ').encode()
                suffix=b';window.MAP_WORLD = window.MAP_WORLDS["057"];\n' if mid=='057' else b';\n'
                assert updated.startswith(prefix) and updated.endswith(suffix)
                value=json.loads(updated[len(prefix):-len(suffix)])
            else:value=json.loads(updated)
            assert value['map']==mid and value['region_metadata']==expected,path
            if updated!=raw:pending.append((path,updated,sha(raw)))
        maps.append(mid)
    for path,raw,_ in pending:path.write_bytes(raw)
    for mid in MAPS:
        folder=OUT if mid=='057' else OUT/'maps'/mid
        for name in ('world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'):
            path=folder/name;raw=path.read_bytes()
            manifest['files'][path.relative_to(OUT).as_posix()]={'bytes':len(raw),'sha256':sha(raw)}
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    for name,meta in manifest['files'].items():
        raw=(OUT/name).read_bytes();assert len(raw)==meta['bytes'] and sha(raw)==meta['sha256'],name
    report={'status':'passed','maps':maps,'manifest_sha256':regions.MANIFEST_SHA256,
            'changes':[{'path':str(path.relative_to(OUT)),'before_sha256':before,'after_sha256':sha(raw),'change':'manifest provenance only'} for path,raw,before in pending],
            'verified_cache_files':len(manifest['files']),'asset_manifest_sha256':sha(manifest_path.read_bytes())}
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'changed':len(pending),'verified_cache_files':len(manifest['files'])}))


if __name__=='__main__':main()
