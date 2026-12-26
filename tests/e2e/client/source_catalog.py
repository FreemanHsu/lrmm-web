"""Offline HEAD checks. Installation-bound tools retain the client-11 pins."""
from copy import deepcopy
from hashlib import sha256
import json

from .lab import CONTENT, ROOT

CATALOG = ROOT/'server/content/v010.json'
HEAD_CONTENT = 'eaa1b2cce72d3861b8fc75e536f005237dcde08ada09bcf79ae5b7e2374b6b80'


def fingerprint(catalog):
    # Match the compact UTF-8 publication verified by release.Build.Verify.
    return sha256(json.dumps(catalog, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def prior_edition(publication):
    """Undo only the reviewed 057 moves on a copy, including for extension fixtures."""
    assert publication['id'] == fingerprint(publication['catalog'])
    prior = deepcopy(publication)
    catalog = prior['catalog']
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
