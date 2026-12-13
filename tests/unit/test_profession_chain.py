"""Offline plans and synthetic observations. No live menus or requests."""
import csv
from copy import deepcopy
import unittest

import _paths
from pet_view import PetView
from profession_chain import SOURCE_SHA256, compare_action, plan
from quest_action_profile import profile
from quest_level_reward import NEXT


def item(slot, resource, count=1):
    return dict(slot=slot, item=resource, count=count, duration=0, option=0,
                option_level=0, synergy=0, synergy_level=0)


def hero(level, extra=0):
    return dict(name='简', level=level, experience=str(NEXT[level - 1] + extra),
                next_experience=str(NEXT[level]))


def sample(phase):
    """Five independently specified endpoints, including the terminal log."""
    log = {'1': 2}
    pocket = {'4': item(4, 357, 3)}
    if phase >= 1:
        log['120'] = 1 if phase == 1 else 2
    if phase >= 2:
        pocket['1'] = item(1, 4427)
    if phase >= 3:
        log['121'] = 1 if phase == 3 else 2
        pocket['7'] = item(7, 4432, 10)
    value = dict(role_type=1, hero=hero(30 if phase >= 2 else 10), gold=50,
                 inventory=dict(pocket=pocket, equipment={}), quests=log)
    if phase >= 3:
        value['roster'] = dict(revision=1, slots={'1:0': [1, 0, 'a' * 64]})
    if phase == 4:
        del pocket['1'], pocket['7']
        pocket['6'] = item(6, 4428)
        value['hero'] = hero(30, 20000)
        value['roster']['revision'] = 2
        origin = PetView.from_packet(fox()).public()['origin']
        value['roster']['slots']['1:1'] = [2, 0, origin['raw_hash']]
    return value


def fox(resource=537, slot=1):
    raw = bytearray(120)
    raw[:2] = bytes((1, slot))
    raw[2:4] = resource.to_bytes(2, 'little')
    raw[4:8] = b'fox\0'
    raw[35:37] = (30).to_bytes(2, 'little')
    return b'\x67' + raw


def observations(phase):
    before, after = sample(phase), sample(phase + 1)
    evidence = {'resource': 265, 'choice': (52, 1, 72, 151)[phase]}
    if phase == 1:
        after['hero'] = hero(10, 600)
    if phase == 2:
        after['inventory'] = deepcopy(before['inventory'])
        del after['roster']
    if phase == 3:
        evidence['reward_packet'] = fox()
    return before, after, evidence


class ProfessionPlan(unittest.TestCase):
    def test_indexed_script_sites(self):
        # Verify the checked-in research index only, without opening script paths.
        def rows(table):
            path = _paths.ROOT / 'research' / 's0' / 'd' / (table + '.tsv')
            with path.open(encoding='utf-8') as stream:
                return list(csv.reader(stream, delimiter='\t'))

        self.assertEqual([r[3] for r in rows('scripts') if r[0] == 'D009'], [SOURCE_SHA256])
        fn, = [r for r in rows('functions') if r[0] == 'D009.0.1']
        self.assertEqual(fn[2], '265')
        self.assertTrue({'3=1', '472=52', '495=72', '653=151'} <= set(fn[8].split(',')))
        self.assertTrue({'7==1/1', '71<10/0', '120<30/0', '132<1/0',
                         '151<10/0', '668<1/0'} <= set(fn[9].split(',')))
        calls = {pc: (r[1], r[2]) for r in rows('calls') if r[0] == fn[0]
                 for pc in r[3].split(',')}
        for pc, name, args in (
                (7, 'GetHeroType', ''), (477, 'StartQuest', ',120'),
                (482, 'AddSwitchCount', ',303,1'), (93, 'AddItemCount', ',4427,1'),
                (98, 'AddSwitchCount', ',304,1'), (102, 'AddHeroExp', ',600'),
                (106, 'EndQuest', ',120'), (500, 'StartQuest', ',121'),
                (505, 'AddSwitchCount', ',305,1'), (658, 'GetOccupiedHenchPocket', ',1'),
                (668, 'GetRemainPocket', ''), (680, 'AddItemCount', ',4427,-1'),
                (685, 'AddItemCount', ',4432,-10'), (690, 'AddSwitchCount', ',306,1'),
                (695, 'AddItemCount', ',4428,1'), (699, 'AddHeroExp', ',20000'),
                (704, 'AddHench', ',537,1'), (708, 'EndQuest', ',121')):
            self.assertEqual(calls[str(pc)], (name, '%cnum' + args))

    def test_four_candidates_and_no_live_admission(self):
        with self.assertRaises(ValueError):
            profile(265, {})
        for phase, expected in enumerate(((120, 'accept', 52, 303, 0, None),
                                          (120, 'submit', 1, 304, 600, 4427),
                                          (121, 'accept', 72, 305, 0, None),
                                          (121, 'submit', 151, 306, 20000, 4428))):
            before, after, args = observations(phase)
            saved = deepcopy((before, after))
            candidate = plan(before)
            self.assertTrue(candidate['ready'])
            self.assertFalse(candidate['write_enabled'])
            self.assertEqual(tuple(candidate[key] for key in ('quest', 'action', 'choice_candidate',
                                   'switch_increment', 'experience', 'reward_item')), expected)
            self.assertEqual(candidate['consumes'], {4427: 1, 4432: 10} if phase == 3 else {})
            self.assertEqual(candidate['reward_pet'], 537 if phase == 3 else None)
            observed = compare_action(before, after, **args)
            self.assertTrue(observed['candidate_match'], observed)
            self.assertFalse(observed['write_enabled'])
            self.assertEqual((before, after), saved)

    def test_role_and_minimum_level(self):
        for phase in range(4):
            for role in (0, 2, 3):
                self.assertFalse(plan(dict(sample(phase), role_type=role))['ready'])
            for role in (True, 1.0, '1', -1, 4):
                with self.assertRaises(ValueError):
                    plan(dict(sample(phase), role_type=role))
        for phase, level in enumerate((1, 10, 30, 30)):
            self.assertTrue(plan(dict(sample(phase), hero=hero(level)))['ready'])
            if level > 1:
                self.assertFalse(plan(dict(sample(phase), hero=hero(level - 1)))['ready'])

    def test_invalid_stale_completed_or_later_log(self):
        for log in ({'121': 1}, {'120': 1, '121': 1}, {'120': 2, '121': 2},
                    {'120': True}, {'120': 0}, {'120': 3}, {'0120': 1}, {120: 1},
                    {'120': 2, '121': 1, '122': 1}, {'125': 2}):
            with self.assertRaises(ValueError):
                plan(dict(sample(0), quests=log))

    def test_shape_and_experience_bounds(self):
        for fields in (dict(gold=False), dict(inventory={}), dict(hero={}), dict(choice=52),
                       dict(hero=dict(hero(10), experience='4402')), dict(hero=hero(0)),
                       dict(hero=dict(hero(10), next_experience='05000'))):
            with self.assertRaises(ValueError):
                plan(dict(sample(1), **fields))
        before = sample(1)
        before['inventory']['pocket']['4']['slot'] = 5
        with self.assertRaises(ValueError):
            plan(before)

    def test_ring_and_horn_ambiguity(self):
        for phase in range(4):
            value = sample(phase)
            value['inventory']['pocket']['5'] = item(5, 4427)
            self.assertFalse(plan(value)['ready'])
        for replacement in (None, item(1, 4428), item(1, 4427, 2), dict(item(1, 4427), option=1)):
            value = sample(3)
            pocket = value['inventory']['pocket']
            del pocket['1']
            if replacement:
                pocket['1'] = replacement
            self.assertFalse(plan(value)['ready'])
        for count, extra, duration in ((9, 0, 0), (2, 8, 0), (10, 1, 0), (10, 0, 1)):
            value = sample(3)
            pocket = value['inventory']['pocket']
            pocket['7'].update(count=count, duration=duration)
            if extra:
                pocket['3'] = item(3, 4432, extra)
            result = plan(value)
            self.assertEqual(result['horn_count'], count + extra)
            self.assertFalse(result['ready'])

    def test_capacity_before_debit(self):
        for phase in (1, 3):
            value = sample(phase)
            pocket = value['inventory']['pocket']
            for i in range(80):
                pocket.setdefault(str(i), item(i, 357))
            self.assertFalse(plan(value)['ready'])
            del pocket['79']
            self.assertTrue(plan(value)['ready'])
        before, after, args = observations(3)
        del before['roster']
        self.assertFalse(plan(before)['ready'])
        with self.assertRaises(ValueError):
            compare_action(before, after, **args)
        before['roster'] = dict(revision=20, slots={f'1:{n}': [n+1, 0, 'a'*64] for n in range(20)})
        self.assertFalse(plan(before)['ready'])
        del before['roster']['slots']['1:19']
        self.assertTrue(plan(before)['ready'])

    def test_threshold_crossing_requires_growth(self):
        before, after, args = observations(1)
        before['hero']['experience'] = '3802'
        self.assertFalse(plan(before)['ready'])
        before['growth'] = dict(base_experience='3028', free_points=9, skill_points=3)
        self.assertEqual(plan(before)['target_level'], 11)
        after.update(hero=hero(11), growth=dict(base_experience='4402', free_points=14, skill_points=4))
        self.assertTrue(compare_action(before, after, **args)['candidate_match'])
        after['growth']['skill_points'] = 3
        self.assertFalse(compare_action(before, after, **args)['checks']['growth'])

    def test_action_and_postimage_must_agree(self):
        for phase in range(4):
            before, after, args = observations(phase)
            for change in (dict(resource=29), dict(choice=True), dict(choice=150)):
                observed = compare_action(before, after, **dict(args, **change))
                self.assertFalse(observed['checks']['action'])
                self.assertFalse(observed['candidate_match'])
            self.assertFalse(compare_action(before, before, **args)['candidate_match'])
        for field, mutate in (
                ('role', lambda a: a.update(role_type=2)),
                ('role', lambda a: a['hero'].update(name='其他')),
                ('gold', lambda a: a.update(gold=49)),
                ('quests', lambda a: a['quests'].update({'121': 1})),
                ('growth', lambda a: a.update(hero=hero(30, 19999))),
                ('inventory', lambda a: a['inventory']['pocket']['6'].update(item=4427)),
                ('inventory', lambda a: a['inventory']['pocket'].update({'7': item(7, 4432)})),
                ('inventory', lambda a: a['inventory']['pocket']['4'].update(count=2)),
                ('pets', lambda a: a['roster']['slots']['1:1'].__setitem__(2, 'b'*64)),
                ('pets', lambda a: a['roster']['slots'].pop('1:0'))):
            before, after, args = observations(3)
            mutate(after)
            result = compare_action(before, after, **args)
            self.assertFalse(result['checks'][field])
            self.assertFalse(result['candidate_match'])

    def test_missing_swapped_and_malformed_reward(self):
        before, after, args = observations(3)
        for packet in (None, fox(536), fox(slot=0)):
            result = compare_action(before, after, **dict(args, reward_packet=packet))
            self.assertFalse(result['checks']['pets'])
        with self.assertRaises(ValueError):
            compare_action(before, after, **dict(args, reward_packet=fox()[:-1]))


if __name__ == '__main__':
    unittest.main()
