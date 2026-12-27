"""Build a pinned test-only variant of the S8-B synthetic fixture in a private folder."""
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

from .lab import ROOT, Installation, digest, restricted_env, save


SKILLS = 'high9'
SKILLS_KIND = 'skills-archer180-v1'
STORAGE = frozenset(('high7','high14','high15','high16'))
STORAGE_KIND = 'storage-39-v1'
S8B = 'de217bd8eae159532d7ebc2336b465a1a80f56e0ef6d1eb41056f50b33c727d4'
ISOLATED_S8B = 'f0d6fbae7d4092c70966bc070bfb56409809000a1b4585b03d60dbde67711a75'


def _template(raw):
    # Validate the exact input before specializing it for a candidate installation.
    original = raw
    if sha256(raw).hexdigest() == ISOLATED_S8B:
        assert raw.count(b'55447') == 4
        assert raw.count(b'maps.Cell{180, 105}') == 1
        original = raw.replace(b'55447', b'55437').replace(b'maps.Cell{180, 105}', b'maps.Cell{191, 128}')
    assert sha256(original).hexdigest() == S8B
    return raw.decode()


def render(site, performance=True, *, storage=False, skills=False):
    assert sum((performance, storage, skills)) <= 1
    source = ROOT/'server/acceptance/s8b/main.go'
    text = _template(source.read_bytes())
    # The generated overlay uses config.Local(..., "candidate"). Its socket,
    # DSN and SQL identity checks must all agree with that profile.
    text = text.replace('55447', '55437')
    start, end = text.index('// Each account'), text.index('func parse')
    if performance:
        text = text[:start] + """var plans = [2][1]sample{
        {{40,0,maps.Position{Map:"050",Layer:101,Cell:maps.Cell{215,30}},41,8390,264}},
        {{40,0,maps.Position{Map:"050",Layer:101,Cell:maps.Cell{215,30}},77,8390,264}},
    }
    """ + text[end:]
    for old, new in (
        ('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web',str(ROOT)),
        ('root + "/var/s8"', 'root + "/var/client11"'),
        ('root + "/var/s1/e2e"',json.dumps(str(site.profile))),
        ('"lrmm_s1_e2e"','"lrmm_s1_candidate"'),
        ('config.Local(root, "e2e")','config.Local('+json.dumps(str(site.root))+', "candidate")'),
        ("AND current_schema()='public'", "AND current_schema()='public' AND (SELECT system_identifier::text FROM pg_control_system())='"+site.system_id+"' AND NOT EXISTS(SELECT FROM login_leases WHERE expires_at>now())"),
        ('pair [2]sample','pair [1]sample'),
        ('S8-B and S8-C 预置高等级边界样本','11B02 预置追击角色'),
        ('S8-B and S8-C: prepared 3 isolated accounts with 2 characters each','11B02 prepared two synthetic players'),
    ):
        assert text.count(old)==1, old
        if performance or old.startswith(('/', 'root ', '"lrmm_', 'config.', 'AND ')):
            text=text.replace(old,new)
    if skills:
        anchor = '{125, 2, maps.Position{Map: "074", Layer: 101, Cell: maps.Cell{55, 228}}, 421, 6253, 6245}'
        assert text.count(anchor)==1
        text=text.replace(anchor, '{180, 2, maps.Position{Map: "094", Layer: 102, Cell: maps.Cell{59, 53}}, 1911, 6286, 6300}')
        text=text.replace('S8-B and S8-C 预置高等级边界样本','11A04 预置四职业技能边界')
    if storage:
        # Dedicated storage sample. Preserve the standard three team members,
        # 25,000 bound GP and all rates. Neither misses nor skill are seeded.
        anchor = '\tch := store.Change{Account: account, Epoch: epoch,'
        assert text.count(anchor)==1
        text=text.replace(anchor, """    for _, kind := range []int{5980,5981,5982} {
        if !economy.AddBound(&a,kind,1) {
            return store.Change{}, errors.New("invalid fixture set")
        }
    }
    for i:=0; i<78; i++ {
        kind:=[]int{2,85}[i%2]
        if !pets.Pickup(&a,kind) {
            return store.Change{}, errors.New("invalid fixture materials")
        }
        p:=&a.Pets[len(a.Pets)-1]
        p.Place,p.Slot,p.Bound,p.HP,p.MP="vault",i,true,p.MaxHP,p.MaxMP
    }
    if len(a.Pets)!=81 || len(a.Bag)!=7 || len(a.MixMiss)!=0 || a.MixSkill!=0 {
        return store.Change{}, errors.New("invalid storage fixture")
    }
"""+anchor).replace('S8-B and S8-C 预置高等级边界样本','11A3 预置仓库、套装与合成素材')
    return text


def high_accounts(site, group, *, storage=False, skills=False):
    assert skills==(group==SKILLS)
    assert storage==(group in STORAGE)
    assert re.fullmatch(r'high[1-9][0-9]*',group)
    data = site.players(group)
    assert data['system_id'] == site.system_id and data['package'] == site.proof['package']
    assert data.get('special')==(STORAGE_KIND if storage else SKILLS_KIND if skills else None)
    rows = data['accounts']
    assert len(rows)==len({row['account'] for row in rows})==3
    assert all(row['account'].startswith('high_') and row['password'] and
               len(row['ids'])==2 and all(re.fullmatch('[1-9][0-9]*',i) for i in row['ids']) for row in rows)
    assert len({i for row in rows for i in row['ids']})==6
    return rows


def create(name,group='perf'):
    assert re.fullmatch(r'perf|high[1-9][0-9]*',group)
    perf = group=='perf'
    site = Installation(name)
    assert name == 'base' or (name == 'base2' and perf) or name.startswith('rc')
    assert site.baseline['active']==0
    dest = site.credentials(group)
    assert not os.path.lexists(dest)
    (ROOT/'var/client11').mkdir(mode=0o700,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='fixture-', dir=ROOT/'var/client11'))
    source = folder/'main.go'
    storage=group in STORAGE
    skills=group==SKILLS
    if skills:
        assert re.fullmatch(r'rc[1-9][0-9]*high', name)
    source.write_text(render(site,perf,storage=storage,skills=skills))
    overlay = folder/'overlay.json'
    path = ROOT/'server/acceptance/client11/perfsetup/main.go'
    assert not path.exists()
    save(overlay, dict(Replace={str(path):str(source)}))
    env = dict(restricted_env(), GOPATH=str(ROOT/'var/s1/go'), GOCACHE=str(ROOT/'var/s1/buildcache'),
               GOENV='off', GOPROXY='off', GOWORK='off', GOTOOLCHAIN='local')
    binary = folder/'seed'
    subprocess.run(['/opt/homebrew/bin/go','build','-overlay',overlay,'-mod=readonly','-o',binary,
                    './acceptance/client11/perfsetup'],cwd=ROOT/'server',env=env,check=True)
    site.check()
    subprocess.run([binary,'-out',folder/'accounts.json'],check=True,env=restricted_env())
    data = json.loads((folder/'accounts.json').read_bytes())
    after = site.check()
    assert after['active']==0
    assert after['characters']-site.baseline['characters']==(2 if perf else 6)
    assert after['accounts']-site.baseline['accounts']==(2 if perf else 3)
    if perf:
        assert all(len(row['ids'])==1 for row in data)
        save(dest, {k:[r['account'],r['password']] for k,r in zip('AB',data,strict=True)})
    else:
        record=dict(system_id=site.system_id, package=site.proof['package'],accounts=data)
        if storage:
            record['special']=STORAGE_KIND
        if skills:
            record['special']=SKILLS_KIND
        save(dest,record)
        high_accounts(site,group,storage=storage,skills=skills)
    save(folder/'provenance.json',dict(site.proof, source=digest(source), tool=digest(binary)))
    print(folder)


if __name__ == '__main__':
    create(*sys.argv[1:])
