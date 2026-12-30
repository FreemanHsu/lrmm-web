"""Offline HEAD checks. Installation-bound tools retain the client-11 pins."""
from copy import deepcopy
from hashlib import sha256
import json

from .lab import CONTENT, ROOT

CATALOG = ROOT/'server/content/v010.json'
HEAD_CONTENT = 'ddeebb3b4fdb719959468209278cff4227d11a095e444aa4c0ae5a9ce7a22854'
PHASE_19 = 'c2ffc4308d8c6bc1a328c7b558ed888266b0eb903ba778598f0c8f28d1492022'
PHASE_18 = 'e7626c9c721f11eac13c7f6776cec1f3d45f901a8c7149e81e6ff8378c466556'
PHASE_17 = '7d411868069c0a0991daeaef81d24acf0ba6e6bed81a3258e357ff1f909117cd'
PHASE_16 = '2442f5ffd93d1dd0daf2b493aded5780f19a36db5badf27272c98f6d2a8d6808'
PHASE_16_AB = '9b6b7a552fa8a33c5506d397fc8b9cdbee737dfc37ab90289b9f318e016183be'
PHASE_15 = '2ab45d5647b2383ccc7d5f13995e83347e2747b5264a3595fbca6a5fa5129563'
PHASE_14 = '81b85b12e8f5e88ae924b6ffd4d370671a4d8807a512c3f703e70a6d585238b1'
PHASE_13 = 'eaa1b2cce72d3861b8fc75e536f005237dcde08ada09bcf79ae5b7e2374b6b80'


def fingerprint(catalog):
    # Match the compact UTF-8 publication verified by release.Build.Verify.
    return sha256(json.dumps(catalog, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


ITEMS_18 = {170, 358, 359, 360, 362, 806, 807, 808, 3316, 3704, 3705,
            4366, 4367, 4368, 4370, 4374, 4375, 4376, 4379, 4381,
            5910, 5921, 8115, 8178, 8593, 8617, 8618, 8620}


QUESTS_20 = [3, 4, 5, 6, 7, 109, 132, 133, 140, 141, 142, 143, 144, 145]
ITEMS_20 = {361, 363, 364, 365, 366, 367, 875, 876, 4410, 4411,
            4419, 4420, 4421, 4422, 4423, 4435, 4436}


def strip_story(prior):
    cat = prior['catalog']
    assert cat['save_profile'] == 'story20-v1'
    cat['save_profile'] = 'town19-v1'
    story = cat.pop('story')
    assert fingerprint(story) == '1a73ad9e31710d5fdb67d9bfa8dac668cd09f13fbeb435697b0292383dac8d38'
    assert len(story['stations']) == 20
    assert [q['id'] for q in cat['quests'][-14:]] == QUESTS_20
    del cat['quests'][-14:]
    assert not {q['id'] for q in cat['quests']}.intersection(QUESTS_20)
    prior['counts']['quests'] -= 14
    for k in ITEMS_20:
        del cat['market']['items'][str(k)], cat['market']['effects'][str(k)]
    prior['counts']['items'] -= len(ITEMS_20)
    seen = {}
    for row in cat['encounters']:
        drops = row['Drops']
        if drops and drops[-1][0] in ITEMS_20:
            k, pct = drops.pop()
            key = row['Zone'], row['Kind'], k, pct
            seen[key] = seen.get(key, 0) + 1
            row['Drops'] = drops or None
        assert not any(k in ITEMS_20 for k, _ in drops or ())
    assert seen == {('002',272,363,20):45, ('052',259,365,20):40, ('050',77,367,20):80,
                    ('161',254,4410,30):25, ('050',327,4411,20):5, ('015',497,4436,20):5}


def strip_town(prior):
    cat = prior['catalog']
    assert cat['save_profile'] == 'town19-v1'
    cat['save_profile'] = 'items18-v1'
    assert len(cat.pop('town')) == 85
    assert set(cat.pop('homes')) == {'057','059','060','063','067','111'}
    scroll = cat['market']['items']['8593']
    assert scroll['description'] == '返回已设置的复活位置，在村内也可使用'
    scroll['description'] = '返回马吉利塔出生点，在村内也可使用'


def strip_items(prior):
    cat = prior['catalog']
    assert cat.pop('save_profile') == 'items18-v1'
    passages = cat.pop('passages')
    assert len(passages) == 11 and sum(len(p['choices']) for p in passages.values()) == 56
    assert cat['companions'].pop('mix_book') == {'item':3316, 'percent':130, 'attempt':1}
    market = cat['market']
    assert {k:len(v) for k,v in market.pop('regional').items()} == {
        '057':17, '059':4, '060':4, '063':4, '111':3}
    assert market.pop('expedition') == {'3316':1, '8115':10, '8593':99}
    assert market.pop('absolute_lifetime_ms') == {'8178':86400000}
    for kind in ITEMS_18:
        del market['items'][str(kind)], market['effects'][str(kind)]
    for kind in ('5910', '5921'):
        del market['enhancement']['steps'][kind]
    prior['counts']['items'] -= len(ITEMS_18)
    changed = 0
    for row in cat['encounters']:
        drops = row['Drops']
        if not drops:
            continue
        # Both blessing items have earlier independent sources on the same maps.
        extra = {('017', 93):178, ('002', 29):180}.get((row['Zone'], row['Kind']))
        cut = len(drops)
        while cut and (drops[cut-1][0] in ITEMS_18 or drops[cut-1][0] == extra):
            cut -= 1
        if cut != len(drops):
            changed += 1
            row['Drops'] = drops[:cut] or None
    assert changed == 979


def prior_edition(publication):
    """Restore reviewed 015 deltas on a copy, including for extension fixtures."""
    assert publication['id'] == fingerprint(publication['catalog'])
    prior = deepcopy(publication)
    catalog = prior['catalog']
    companions = catalog['companions']
    extension = catalog['extension']
    strip_story(prior)
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_19
        assert prior['counts']['items'] == 430 and prior['counts']['quests'] == 80
    strip_town(prior)
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_18
    strip_items(prior)
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_17
    assert companions.pop('individual_protection') is True
    assert companions.pop('timed_gear') == {'3306': 54000000}
    assert [v['quest'] for v in companions['books'][-2:]] == [-10, -11]
    del companions['books'][-2:]
    for row in ([208, 21, 269, 0, 0, 260], [257, 216, 259, 0, 0, 300]):
        assert extension['Recipes'].count(row) == companions['recipes'].count(row) == 1
        extension['Recipes'].remove(row)
        companions['recipes'].remove(row)
    assert catalog['market']['items'].pop('3306')['limit'] == 1
    assert catalog['market']['effects'].pop('3306') == [dict(str=0,dex=0,aim=0,luck=0,hp=0,mp=0),0]
    prior['counts']['items'] -= 1
    sites = [e for e in catalog['encounters'] if (e['Zone'], e['Kind']) == ('015', 231)]
    assert len(sites) == 20
    for e in sites:
        assert e['Drops'].pop() == [3306, 5]
    if publication['id'] == HEAD_CONTENT:
        assert len(companions['recipes']) == 128 and fingerprint(catalog) == PHASE_16
    assert [v['quest'] for v in companions['books'][-7:]] == list(range(-3,-10,-1))
    del companions['books'][-7:]
    assert len(companions.pop('techniques')) == 10
    assert companions.pop('mix_max_xp') == 9999
    assert companions.pop('mix_retry_percent') == 25
    assert companions.pop('inheritance') == 'training-v1'
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_16_AB
    assert companions['cores']['1'] == [160, 25]
    companions['cores']['1'] = [40, 25]
    rows = companions.pop('combat')
    assert rows.keys() == companions['pets'].keys() and rows['257'] == [8, 1700, 119]
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_15
    # Remove only the reviewed additions, even on the synthetic 232 overlays.
    for kind in (302, 312, 315):
        assert str(kind) not in companions['cores']
        del companions['pets'][str(kind)], companions['growth'][str(kind)]
        row, = [v for v in extension['Pets'] if v['ID'] == kind]
        extension['Pets'].remove(row)
    for pair in [(194,213), (208,213), (69,137), (219,113), (222,137),
                 (207,212), (105,277), (270,81)]:
        row, = [r for r in extension['Recipes'] if tuple(r[:2]) == pair]
        extension['Recipes'].remove(row)
        companions['recipes'].remove(row)
    assert [v['quest'] for v in companions['books'][-2:]] == [-1, -2]
    del companions['books'][-2:], companions['innate']
    prior['counts']['recipes'] = len(companions['recipes'])
    if publication['id'] == HEAD_CONTENT:
        assert fingerprint(catalog) == PHASE_14
    baseline = json.loads((ROOT/'tests/e2e/client/upgrade/field_prior.json').read_bytes())
    for rows, id_key, route in ((catalog['quests'], 'id', 'route'),
                                (catalog['extension']['Quests'], 'ID', 'Route')):
        for q in rows:
            key = str(q[id_key])
            if key in baseline['routes']:
                old, new = baseline['routes'][key]
                assert q[route] == new
                q[route] = old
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
