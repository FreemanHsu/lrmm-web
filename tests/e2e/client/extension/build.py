"""Generate isolated S9-A editions from the pinned candidate using data-only Go overlays."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from tests.e2e.client.source_catalog import source_catalog
from tests.e2e.client.lab import LAB, ROOT, CONTENT, PINS, BINARY, binary_for, digest, owned, restricted_env, save

GO = '/opt/homebrew/bin/go'
SOURCE = ROOT/'server/content/extension.json'
CATALOG = ROOT/'server/content/v010.json'
MISSION = dict(id=901, title='药圃来客', npc='药师阿竹', map='001', cell=[64,187], level=1,
               category='side', repeat=False, dialog='药圃里有只山参在翻土。去看看它，再回来告诉我。',
               route='在 001 牧场 (55,188) 击败山参一次，回站交付。', kill=232, kills=1, xp=9)


def edition(source, tag):
    pack = json.loads(source)
    assert tag in ('old','new','read')
    assert not any(q['id']==901 for q in pack['quests'])
    pet, = (p for p in pack['pets'] if p['id']==232)
    spawn, = (s for s in pack['spawns'] if s['kind']==232)
    assert pet==dict(id=232, name='山参', race=5, level=5, core=True)
    assert spawn['map']=='001' and spawn['cell']==[55,188]
    if tag=='old':
        pack['pets'].remove(pet)
        pack['spawns'].remove(spawn)
    else:
        pack['quests'].append(MISSION)
        if tag=='read':
            # Disable future core drops while preserving the species and quest.
            # The graph requires an alternate obtainable route.
            pet['core'] = False
            pack['recipes'].append([5,113,232,0,0,200])
    return pack


def compare(a, b):
    assert a['id']!=b['id'] and CONTENT not in (a['id'], b['id'])
    assert b['counts']==dict(a['counts'], **{k:a['counts'][k]+1 for k in ('monsters','encounters','pets','quests')})
    for tag, pub in [('old',a), ('new',b)]:
        c = pub['catalog']
        assert ('232' in c['companions']['pets']) == ('232' in c['companions']['cores']) == (tag=='new')
        assert any(q['id']==901 for q in c['quests']) == (tag=='new')
        assert any(q['id']==401 for q in c['quests']) and '5' in c['companions']['cores']
    for k in ('maps','gates','atlas','resources','skills','market','pace','travel'):
        assert a['catalog'][k]==b['catalog'][k], k


def go(*args):
    env = dict(restricted_env(), GOPATH=str(ROOT/'var/s1/go'), GOCACHE=str(ROOT/'var/s1/buildcache'),
               GOENV='off', GOPROXY='off', GOWORK='off', GOTOOLCHAIN='local', GOSUMDB='off')
    return subprocess.check_output([GO,*args], cwd=ROOT/'server', env=env)


def catalogs(folder):
    assert go('run','./cmd/catalog')==CATALOG.read_bytes()
    assert json.loads(CATALOG.read_bytes())['id']==CONTENT
    return _editions(folder)


def source_catalogs(folder):
    # Isolated offline tests only. build() always goes through catalogs()
    # and the installation's original pin, even in a different checkout.
    assert go('run','./cmd/catalog')==CATALOG.read_bytes()
    source_catalog()
    # Reserve species 232 for this synthetic add/remove exercise. In HEAD it
    # also appears in 161, which would keep its core alive in the old edition.
    habitats = ROOT/'server/internal/combat/habitats.json'
    rules = json.loads(habitats.read_bytes())
    assert [r['zone'] for r in rules if r['kind']==232] == ['161']
    isolated = folder/'habitats.json'
    save(isolated, [r for r in rules if r['kind']!=232])
    return _editions(folder, {str(habitats):str(isolated)})


def _editions(folder, extra=None):
    output = {}
    for tag in ('old','new','read'):
        src, overlay = folder/(tag+'.json'), folder/(tag+'.overlay')
        save(src, edition(SOURCE.read_bytes(),tag))
        save(overlay, dict(Replace={str(SOURCE):str(src), **(extra or {})}))
        flags = ('run','-overlay',str(overlay),'./cmd/catalog')
        raw = go(*flags)
        publication = folder/(tag+'.catalog')
        publication.write_bytes(raw)
        pub = output[tag] = json.loads(raw)
        sim = json.loads(go(*flags, '--simulate'))
        assert sim['manifest']==pub['id']
        save(folder/(tag+'.simulation'),sim)
        if tag=='new':
            diff = json.loads(go(*flags, str(folder/'old.catalog')))
            assert diff['from']==output['old']['id'] and diff['to']==pub['id']
            save(folder/'diff.json',diff)
        if tag=='read':
            diff = json.loads(go(*flags,str(folder/'new.catalog')))
            assert diff['from']==output['new']['id'] and diff['to']==pub['id']
            assert diff['changed']==['companions','extension']
            assert pub['counts']==dict(output['new']['counts'],recipes=129 if extra else 121)
            companions = pub['catalog']['companions']
            assert '232' not in companions['cores'] and '232' in companions['pets']
            assert [5,113,232,0,0,200] in companions['recipes']
            save(folder/'disabled.json',diff)
    compare(output['old'],output['new'])
    return output


def guard():
    if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/client-11/lrmm-web') or ROOT != Path.cwd():
        raise SystemExit('run from client-11 worktree with assertions enabled')
    os.umask(0o077)


def verify(root, pin):
    assert digest(owned(root/'SHA256SUMS'))==pin
    subprocess.run(['shasum','-a','256','-c','SHA256SUMS'], cwd=root, check=True,
                   env=restricted_env(), stdout=subprocess.DEVNULL)


def paths(token):
    assert re.fullmatch('[a-f0-9]{6}', token)
    owned(LAB,directory=True,private=True)
    return {tag:LAB/('d'+token+suffix) for tag,suffix in
            [('plan','p'),('old','a'),('new','b'),('reject','r'),('read','c')]}


def build(candidate, token):
    guard()
    assert re.fullmatch('rc[1-9][0-9]*',candidate)
    base = owned(LAB/candidate,directory=True,private=True)
    verify(base,PINS[candidate])
    source_binary = binary_for(PINS[candidate])
    assert digest(owned(base/'lrmm'))==source_binary
    dirs = paths(token)
    assert all(not os.path.lexists(p) for p in dirs.values())
    folder = dirs['plan']
    folder.mkdir()
    pubs = catalogs(folder)
    proof = dict(candidate=candidate, source=PINS[candidate], token=token, editions={})
    manifest = (base/'SHA256SUMS').read_text()
    names = [line[66:] for line in manifest.splitlines()]
    assert names[:4]==['lrmm','control','prepare','assets.txt'] and set(names[4:])==set((base/'assets.txt').read_text().splitlines())
    assert manifest.count(source_binary+'  lrmm\n')==1
    for tag in ('old','new','reject','read'):
        dest = dirs[tag]
        version = dict(reject='old').get(tag,tag)
        dest.mkdir()
        for name in names[1:]:
            assert re.fullmatch('[a-zA-Z0-9_./-]+',name) and '..' not in name and not name.startswith('/')
            target = dest/name
            target.parent.mkdir(exist_ok=True,parents=True)
            # http.ServeContent derives Last-Modified from stat. Preserve mtime for warm revalidation.
            subprocess.run(['/bin/cp','-cp',owned(base/name),target],env=restricted_env(),check=True)
            assert int(target.stat().st_mtime)==int((base/name).stat().st_mtime)
        if tag==version:
            go('build','-trimpath','-buildvcs=false','-overlay',str(folder/(tag+'.overlay')),
               '-o',str(dest/'lrmm'),'./cmd/lrmm')
        else:
            subprocess.run(['/bin/cp','-c',dirs[version]/'lrmm',dest/'lrmm'], check=True,env=restricted_env())
        sha = digest(dest/'lrmm')
        assert sha!=source_binary
        (dest/'SHA256SUMS').write_text(manifest.replace(source_binary+'  lrmm\n',sha+'  lrmm\n'))
        pin = digest(dest/'SHA256SUMS')
        verify(dest,pin)
        proof['editions'][tag]=dict(package=pin,binary=sha,manifest=pubs[version]['id'])
    assert proof['editions']['old']==proof['editions']['reject']
    assert len({v['binary'] for v in proof['editions'].values()})==3
    verify(base,PINS[candidate])
    save(folder/'plan.json',proof)
    print(json.dumps(proof,indent=2),digest(folder/'plan.json'))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('candidate',choices=[n for n in PINS if n.startswith('rc')])
    parser.add_argument('token')
    build(**vars(parser.parse_args()))
