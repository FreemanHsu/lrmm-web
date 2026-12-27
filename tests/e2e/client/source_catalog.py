"""Offline HEAD checks. Installation-bound tools retain the client-11 pins."""
from copy import deepcopy
from hashlib import sha256
import json

from .lab import CONTENT, ROOT

CATALOG = ROOT/'server/content/v010.json'
HEAD_CONTENT = '81b85b12e8f5e88ae924b6ffd4d370671a4d8807a512c3f703e70a6d585238b1'
PHASE_13 = 'eaa1b2cce72d3861b8fc75e536f005237dcde08ada09bcf79ae5b7e2374b6b80'


def fingerprint(catalog):
    # Match the compact UTF-8 publication verified by release.Build.Verify.
    return sha256(json.dumps(catalog, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def prior_edition(publication):
    """Restore reviewed 015 deltas on a copy, including for extension fixtures."""
    assert publication['id'] == fingerprint(publication['catalog'])
    prior = deepcopy(publication)
    catalog = prior['catalog']
    baseline = json.loads((ROOT/'tests/e2e/client/upgrade/field_prior.json').read_bytes())
    for rows, id_key, route in ((catalog['quests'], 'id', 'route'),
                                (catalog['extension']['Quests'], 'ID', 'Route')):
        for q in rows:
            key = str(q[id_key])
            if key in baseline['routes']:
                old, new = baseline['routes'][key]
                assert q[route] == new
                q[route] = old
    companions = catalog['companions']
    for key in ('pets', 'growth', 'cores'):
        for added in baseline['added']:
            del companions[key][added]
    # The offline "old" overlay has no 232 anywhere, including the new 161 field.
    removed = '232' not in companions['pets']
    catalog['encounters'] = [row for row in baseline['encounters'] if not removed or row['Kind'] != 232]
    del catalog['pace']['habitats']
    prior['counts'].update(encounters=len(catalog['encounters']), pets=len(companions['pets']),
                           monsters=len({row['Kind'] for row in catalog['encounters']}))
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_13
    counters = catalog['market']['npcs']
    assert counters['57'] == ['普通道具商人', '057', [100, 104]]
    assert counters['84'] == ['仓库管理员', '057', [73, 84]]
    counters['57'] = ['补给商人', '057', [89, 110]]
    counters['84'] = ['仓库管理员', '057', [93, 110]]
    for number, name, position, old in (
            (1, '德比', [163, 89], [89, 108]),
            (138, '贝乐', [70, 151], [93, 108]),
            (139, '贝乐', [70, 151], [93, 108])):
        q, = (row for row in catalog['quests'] if row['id'] == number)
        assert (q['npc'], q['map'], q['cell']) == (name, '057', position)
        q['cell'] = old
    prior['id'] = fingerprint(catalog)
    return prior


def source_catalog():
    current = json.loads(CATALOG.read_bytes())
    assert current['id'] == HEAD_CONTENT and HEAD_CONTENT != CONTENT
    assert prior_edition(current)['id'] == CONTENT
    return current
