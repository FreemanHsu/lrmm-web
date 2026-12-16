"""An observing client must not infer skill damage or a second self-cast."""
import _paths
import copy
import unittest
from gameplay import remote_skill_observation


class ObservedSkills(unittest.TestCase):
    def setUp(self):
        self.first = {'3:12': 7, '1:12': 8, '4:56': 9}
        self.world = dict(player=dict(entity_id=17), entities={
            key: dict(kind=int(key[0]), entry_generation=g, owner_entry_generation=7)
            for key, g in self.first.items()})
        self.skill = dict(source_kind=3, source_id=12, target_kind=4, target_id=56,
                          raw_result=1, skill=8, level=2)

    def test_no_local_effect_or_echo(self):
        before = copy.deepcopy(self.world)
        observed = remote_skill_observation(self.world, self.first, self.skill)
        self.assertEqual(observed, dict(source='3:12', target='4:56',
                         source_entry_generation=7, target_entry_generation=9))
        self.assertEqual(self.world, before)
        self.world['player']['entity_id'] = 12
        self.assertFalse(remote_skill_observation(self.world, self.first, self.skill))

    def test_bind_pet_to_first_owner_and_never_follow_a_replacement(self):
        for skill in (dict(self.skill, source_kind=1), dict(self.skill, target_kind=1, target_id=12)):
            self.assertTrue(remote_skill_observation(self.world, self.first, skill))
            for key in ('3:12', '1:12'):
                world = copy.deepcopy(self.world)
                world['entities'][key]['entry_generation'] += 1
                self.assertFalse(remote_skill_observation(world, self.first, skill))
                del world['entities'][key]
                self.assertFalse(remote_skill_observation(world, self.first, skill))
            self.assertFalse(remote_skill_observation(self.world, {}, skill))
        self.world['entities']['1:12']['owner_entry_generation'] = 6
        self.assertFalse(remote_skill_observation(self.world, self.first, skill))

    def test_invisible_or_reused_monster_never_receives_the_broadcast(self):
        self.world['entities']['4:56']['entry_generation'] += 1
        for world in (None, {}, self.world):
            self.assertFalse(remote_skill_observation(world, self.first, self.skill))

    def test_two_visible_pets_must_share_the_original_owner(self):
        self.first['0:12'] = 11
        self.world['entities']['0:12'] = dict(kind=0, entry_generation=11, owner_entry_generation=7)
        skill = dict(self.skill, source_kind=1, target_kind=0, target_id=12, skill=18, level=3)
        observe = remote_skill_observation
        self.assertEqual(observe(self.world, self.first, skill),
                         dict(source='1:12', target='0:12',
                              source_entry_generation=8, target_entry_generation=11))
        for key in ('0:12', '1:12', '3:12'):
            world = copy.deepcopy(self.world)
            world['entities'][key]['entry_generation'] += 1
            self.assertFalse(observe(world, self.first, skill))
        for key in ('0:12', '1:12'):
            world = copy.deepcopy(self.world)
            world['entities'][key]['owner_entry_generation'] += 1
            self.assertFalse(observe(world, self.first, skill))
        self.assertFalse(observe(self.world, self.first, dict(skill, target_id=17)))
