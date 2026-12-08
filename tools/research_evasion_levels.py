#!/usr/bin/env python3
"""Recheck T701's bounded skill1 levels1–3 mapping; no network or writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from evasion_effect import require
from ina import parse_ina_bytes
from protocol import crypt, TABLE
from research_inventory import virtual_read
from skill_family_profiles import original_profile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(client_root=None):
    archive = json.loads((ROOT / 'docs/evidence/t701-evasion-level-presentation.json').read_text())
    legacy_bytes = (ROOT / archive['legacy_evidence']['path']).read_bytes()
    require(sha(legacy_bytes) == archive['legacy_evidence']['sha256'], 'T447 archive changed')
    legacy = json.loads(legacy_bytes)
    require(archive['client_sha256'] == legacy['source_sha256']['MixMaster.exe'], 'Client pin changed')
    require(archive['skillinfo']['sha256'] == legacy['source_sha256']['data/script/skillinfo.sct'], 'Skillinfo pin changed')
    scripts = archive['scripts']
    require(scripts['100']['rows'] == legacy['source_summary']['spl100'], 'Legacy script changed')
    require(scripts['100']['sha256'] == legacy['source_sha256']['data/script/spl100.sct'], 'Legacy script pin changed')
    require(archive['skillinfo']['rows'][0] == legacy['source_summary']['skill1'], 'Skill1 mapping changed')
    for level, cost in enumerate((7, 12, 18), 1):
        profile = original_profile(1, level)
        script = 99 + level
        require(archive['supported'][level-1] == dict(skill=1, level=level, script=script,
            mp_cost=cost, effect=1, resource=413, sound=88, action=3), 'Supported mapping changed')
        require((profile.mp_cost, profile.effect) == (cost, 1), 'Cost/effect differs from T692')
        require(int(archive['skillinfo']['rows'][0][2+level]) == script, 'Wrong level script')
        rows, first = scripts[str(script)]['rows'], scripts['100']['rows']
        # Header fields2–10, every six-slot effect field and the full description match.
        # Only ID, MP, SP thresholds and cooldown differ; these do not select artwork.
        require(rows[0][1:11] == first[0][1:11] and rows[1:] == first[1:], 'Presentation differs')
        require(int(rows[0][11]) == cost, 'Script MP differs')
        require([int(rows[0][i]) for i in (12, 14)] == [profile.required_sp, profile.cooldown_ms], 'Header metadata differs')
    require(len(archive['supported']) == 3, 'Unsupported extra mapping')
    require([scripts[str(n)]['rows'][12][0] for n in range(100, 107)] ==
            ['413', '413', '413', '250', '250', '240', '240'], 'Excluded resource boundary changed')
    for skill in archive['skillinfo']['rows'][1:]:
        for script in skill[3:3+int(skill[2])]:
            require(scripts[script]['rows'][1:13] != scripts['100']['rows'][1:13], 'Other skill unexpectedly identical')
    old_anchors = {a['va']: a for a in legacy['anchors']}
    for anchor in archive['anchors']:
        raw = bytes.fromhex(anchor['hex'])
        require(sha(raw) == anchor['sha256'], 'Corrupt machine-code window')
        require(anchor['hex'] == old_anchors[anchor['va']]['hex'], 'Machine-code window differs from T447')
    if client_root:
        client_root = Path(client_root)
        client = (client_root / 'MixMaster.exe').read_bytes()
        require(sha(client) == archive['client_sha256'], 'Original client differs')
        for anchor in archive['anchors']:
            raw = bytes.fromhex(anchor['hex'])
            require(virtual_read(client, int(anchor['va'], 16), len(raw)) == raw, 'Original code window differs')
        for name, expected in [('skillinfo', archive['skillinfo']),
                               *[('spl'+key, value) for key, value in scripts.items()]]:
            raw = (client_root / ('data/script/'+name+'.sct')).read_bytes()
            require(sha(raw) == expected['sha256'], 'Original script hash differs: '+name)
            rows = [r.split('\t') for r in crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()]
            if name == 'skillinfo':
                rows = [r for r in rows if r[0] in ('1', '2', '3', '7')]
            require(rows == expected['rows'], 'Original script rows differ: '+name)
        for expected in archive['excluded_evasion_ina']:
            raw = (client_root / f"data/sprite/ef{expected['resource']}.ina").read_bytes()
            require(sha(raw) == expected['ina_sha256'], 'Excluded INA hash differs')
            ina = parse_ina_bytes(raw)
            require(ina['enabled'] == expected['enabled'] and ina['strides'] == expected['strides'] and
                [dict(id=a['id'], steps=len(a['steps'])) for a in ina['actions']] == expected['actions'],
                'Excluded INA structure differs')
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path)
    args = parser.parse_args()
    verify(args.client_root)
    print(('Full-source' if args.client_root else 'Archive-only') +
          ' PASS: skill1 levels1–3 share ef413/action3/sound88; other mappings remain excluded.')
