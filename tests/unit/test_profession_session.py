"""Offline NPC265 replay. Synthetic menus replace hashes in tests only."""
from copy import deepcopy
from hashlib import sha256
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import _paths
from dialogs import DialogSession
from gameplay import inventory_delta
from npc import npc_dialog
from pet_lifecycle import PetLifecycle
from player_growth import player_growth_notice
from profession_session import ProfessionSession, _TEXT
from quest_action_session import QuestActionSession
from quest_level_reward import NEXT
from quest_state import parse_quest_update
from skills import skill_points
from test_profession_chain import fox, sample


def reply(target, *, label=None, text=None, npc=3):
    rows = [(0, text or f'离线样本{target}')]
    if type(target) is int:
        rows.append((target, label or {52: '好的，我明白了', 72: '好吧', 150: '我不想要这个宠物蛋', 151: '谢谢。'}.get(target, '继续')))
    return struct.pack('<BHB', 0xa7, npc, len(rows)) + b''.join(
        struct.pack('<H', n) + message.encode('gb18030') + b'\0' for n, message in rows)


def log(quest, state):
    return struct.pack('<BHB', 0x42, quest, state)


def stack(slot, resource):
    return struct.pack('<BBBHHBBIBB', 0x85, slot, 1, resource, 1, 0, 0, 0, 0, 0)


def xp(n):
    return struct.pack('<BBQ', 0xb6, 3, n)


class Host:
    _quest_action_owned = QuestActionSession._quest_action_owned
    _quest_action_current = QuestActionSession._quest_action_current
    _quest_action_snapshot = QuestActionSession._quest_action_snapshot
    _bound_quest_identity = QuestActionSession._bound_quest_identity

    def __init__(self, phase, epoch=5):
        value = sample(phase)
        self.epoch, self.entry_generation, self.skill_rx_seq = epoch, 1, 10
        self.dialog_session = DialogSession()
        self.client = SimpleNamespace(zone=object(), character=dict(name='简', type=1))
        self.owner_pet_context = object()
        self.pets = PetLifecycle(self.epoch)
        self.quest_action_pending = None
        self._quest_action_uncertain = self.busy = self.motion_attack_tainted = False
        self.motion_proof = True
        self.width = self.height = 256
        self.flags = bytes(256 * 256)
        self.latest = {0: dict(position_valid=True, cell=[87, 131], target=[87, 131])}
        player = dict(value['hero'], hp=100, type=1, gold=value['gold'], free_points=9,
                      base_experience=str(NEXT[value['hero']['level'] - 1]))
        self.world = dict(map='057', quests_snapshot_complete=True, inventory=value['inventory'],
                          quests=value['quests'], player=player, skills=[], skill_points=3,
                          entities={'5:3': dict(kind=5, id=3, resource=265, cell=[88, 131])},
                          pet_roster_revision=0, synthesis_techniques_complete=True,
                          synthesis_techniques=[0] * 10, skill_effects={})
        self._quest_action_context = (self.epoch, self.client, self.world, self.client.zone,
                                      self.entry_generation, self.dialog_session)

    def _learning_character(self):
        return 2, self.world['player']['name'], self.world['player']['type']

    def _quest_current(self):
        return True

    def _owner_pet_current(self):
        return True

    def _skill_allocation_ready(self):
        return self.pets.snapshot()

    def check_shop_idle(self):
        if self.busy:
            raise ValueError('busy')

    def _quest_action_other_idle(self, operation):
        if self.dialog_session.pending is not None and operation is None:
            raise ValueError('unowned reservation')

    def apply(self, body):
        self.skill_rx_seq += 1
        world = self.world
        if body[0] == 0xa7:
            self.dialog_session.receive(npc_dialog(body), world['entities']['5:3']['resource'])
        if body[0] == 0x42:
            row = parse_quest_update(body)
            world['quests'][str(row['quest'])] = row['state']
        if body[0] == 0x85:
            slot, row = inventory_delta(body)
            pocket = world['inventory']['pocket']
            if row is None:
                pocket.pop(str(slot))
            else:
                pocket[str(slot)] = row
        if body[0] in (0xb8, 0xb6):
            world['player'].update(player_growth_notice(body))
        if body[0] == 0x46:
            world['skill_points'] = skill_points(body)
        if body[0] in (0x67,0x91):
            self.pets.apply(body, self.epoch, self.skill_rx_seq)
            world['pet_roster_revision'] = self.pets.snapshot()['revision']


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.texts = {key: sha256(f'离线样本{key}'.encode()).hexdigest()[:16] for key in _TEXT}
        self.session = ProfessionSession()

    def stage(self, host, choice, request_id=None):
        candidate = self.session.preview(host, '5:3')
        self.assertEqual(candidate['choice'], choice)
        self.assertFalse(candidate['write_enabled'])
        request_id = request_id or f'choice-{choice}'
        data = self.session.reserve(host, request_id, candidate['revision'])
        self.assertIsNone(host.dialog_session.pending)
        actual, first = host.dialog_session.request(request_id, 3, 265, choice, candidate['menu_revision'])
        self.assertTrue(first)
        self.assertEqual(actual, data)
        self.assertTrue(self.session.preflight(host, request_id))
        return request_id

    def feed(self, host, request_id, body):
        host.apply(body)
        return self.session.observe(host, request_id, body)

    def start(self, host, path):
        for index, choice in enumerate(path):
            rid = self.stage(host, choice)
            self.session.begin_replay(host, rid)
            self.assertFalse(self.session.preflight(host, rid))
            if index + 1 < len(path):
                with patch.dict(_TEXT, self.texts):
                    self.assertEqual(self.feed(host, rid, reply(path[index + 1])), 'menu_observed')
        return rid

    def test_no_write_even_when_preflight_matches(self):
        host = Host(1)
        rid = self.stage(host, 1)
        self.assertFalse(self.session.write_guard(host, rid))
        self.assertFalse(self.session.write_guard(host, 'other'))
        self.assertEqual(self.session.invalidate(), 'not_sent')
        self.assertFalse(self.session.preflight(host, rid))

    def test_silent_accepts_only_log(self):
        for phase, quest, path in ((0, 120, [1, 2, 12, 22, 32, 42, 52]), (2, 121, [1, 62, 72])):
            self.session = ProfessionSession()
            host = Host(phase)
            rid = self.start(host, path)
            self.assertIsNone(self.session.observe(host, rid, log(quest, 1)))  # stale floor
            self.assertEqual(self.feed(host, rid, log(quest, 1)), 'effects_observed')
            self.assertIsNone(self.feed(host, rid, log(quest, 1)))
            # Adapter never releases the shared channel itself.
            self.assertEqual(host.dialog_session.pending['request_id'], rid)
            with self.assertRaises(ValueError):
                self.session.preview(Host(phase), '5:3')

    def test_open_is_the_120_delivery(self):
        host = Host(1)
        rid = self.start(host, [1])
        for packet in (stack(5, 4427), xp(3628), log(120, 2)):
            self.assertIsNone(self.feed(host, rid, packet))
        with patch.dict(_TEXT, self.texts):
            self.assertEqual(self.feed(host, rid, reply('end120')), 'effects_observed')

    def test_growth_order_and_level_crossing(self):
        host = Host(1)
        host.world['player']['experience'] = '3802'
        rid = self.start(host, [1])
        level = struct.pack('<BBHHQQ14H', 0xb8, 3, 11, 14, 4402, 6550, *([1] * 14))
        for packet in (stack(1, 4427), level, struct.pack('<BH', 0x46, 4), xp(4402), log(120, 2)):
            self.assertIsNone(self.feed(host, rid, packet))
        with patch.dict(_TEXT, self.texts):
            self.assertEqual(self.feed(host, rid, reply('end120')), 'effects_observed')

    def test_second_delivery_full_evidence(self):
        host = Host(3)
        rid = self.start(host, [1, 150, 151])
        for packet in (b'\x85\x01\x00', b'\x85\x07\x00', stack(6, 4428),
                       xp(NEXT[29]+20000), fox(), log(121, 2)):
            self.assertIsNone(self.feed(host, rid, packet))
        with patch.dict(_TEXT, self.texts):
            self.assertEqual(self.feed(host, rid, reply('end121')), 'effects_observed')

    def test_changed_identity_position_assets_or_context(self):
        for change in (lambda h: h.world['player'].update(type=0),
                       lambda h: h.world['player'].update(hp=0),
                       lambda h: h.world['player'].update(status=True),
                       lambda h: h.client.character.update(name='其他'),
                       lambda h: setattr(h, 'entry_generation', 2),
                       lambda h: setattr(h, 'owner_pet_context', object()),
                       lambda h: setattr(h, 'busy', True),
                       lambda h: setattr(h, 'skill_rx_seq', 9),
                       lambda h: setattr(h, 'motion_attack_tainted', True),
                       lambda h: h.latest[0].update(target=[86, 131]),
                       lambda h: h.latest[0].update(position_requires_resync=True),
                       lambda h: h.latest[0].update(cell=[1, 1], target=[1, 1]),
                       lambda h: h.world.update(quests_snapshot_complete=False),
                       lambda h: h.world['entities'].update({'5:3': deepcopy(h.world['entities']['5:3'])}),
                       lambda h: h.world['entities']['5:3'].update(cell=[89, 131]),
                       lambda h: h.world['inventory']['pocket']['4'].update(count=2),
                       lambda h: h.world['synthesis_techniques'].__setitem__(2, 4),
                       lambda h: h.dialog_session.pending.update(choice=True),
                       lambda h: h.dialog_session.close()):
            self.session = ProfessionSession()
            host = Host(1)
            rid = self.stage(host, 1)
            change(host)
            self.assertFalse(self.session.preflight(host, rid))
            self.assertFalse(self.session.preflight(host, rid))

    def test_blockers_before_any_dialog(self):
        for change in (lambda h: h.world['player'].update(type=3),
                       lambda h: h.world['quests'].update({'120': 2}),
                       lambda h: h.world['entities']['5:3'].update(resource=29),
                       lambda h: h.world.update(map='017'),
                       lambda h: h.world.update(pet_roster_revision=1)):
            host = Host(0)
            change(host)
            with self.assertRaises(ValueError):
                self.session.preview(host, '5:3')

    def test_changed_preview_and_duplicate_request(self):
        host = Host(1)
        rev = self.session.preview(host, '5:3')['revision']
        host.world['player']['gold'] += 1
        with self.assertRaises(ValueError):
            self.session.reserve(host, 'x', rev)
        self.stage(host, 1, 'once')
        self.session.invalidate()
        other = Host(1)
        fresh = self.session.preview(other, '5:3')
        with self.assertRaises(ValueError):
            self.session.reserve(other, 'once', fresh['revision'])

    def test_wrong_hash_label_path_and_stale_menu(self):
        for body in (reply(2, text='不符'), reply(12), reply(2, npc=4)):
            self.session = ProfessionSession()
            host = Host(0)
            rid = self.start(host, [1])
            with patch.dict(_TEXT, self.texts):
                self.assertEqual(self.feed(host, rid, body), 'unconfirmed')
        self.session = ProfessionSession()
        host = Host(2)
        rid = self.start(host, [1, 62])
        with patch.dict(_TEXT, self.texts):
            self.assertEqual(self.feed(host, rid, reply(72, label='别的选项')), 'unconfirmed')
        self.session = ProfessionSession()
        host = Host(3)
        rid = self.start(host, [1])
        with patch.dict(_TEXT, self.texts):
            self.assertEqual(self.feed(host, rid, reply(150)), 'menu_observed')
        host.dialog_session.dialog['options'][0]['id'] = 151
        with self.assertRaises(ValueError):
            self.session.preview(host, '5:3')

    def test_delivery_intro_requires_the_exact_150_label(self):
        host = Host(3)
        rid = self.start(host, [1])
        with patch.dict(_TEXT, self.texts):
            self.assertEqual(self.feed(host, rid, reply(150, label='拒绝奖励')), 'unconfirmed')
        with self.assertRaises(ValueError):
            self.session.preview(host, '5:3')

    def test_prior_menu_and_entity_must_survive_reservation(self):
        for change in ('menu', 'request', 'entity'):
            self.session = ProfessionSession()
            host = Host(3)
            rid = self.start(host, [1])
            with patch.dict(_TEXT, self.texts):
                self.assertEqual(self.feed(host, rid, reply(150)), 'menu_observed')
            menu = host.dialog_session.dialog
            pending = self.stage(host, 150)
            if change == 'menu':
                menu['options'][0]['id'] = 151
            elif change == 'request':
                host.dialog_session.requests[rid]['status'] = 'closed'
            else:
                del host.world['entities']['5:3']
            self.assertFalse(self.session.preflight(host, pending))
            self.assertFalse(self.session.preflight(host, pending))

    def test_default_hashes_reject_synthetic_menus(self):
        host = Host(0)
        rid = self.start(host, [1])
        self.assertEqual(self.feed(host, rid, reply(2)), 'unconfirmed')

    def test_no_missing_replay_or_wrong_action(self):
        host = Host(2)
        rid = self.start(host, [1, 62, 72])
        self.assertEqual(self.feed(host, rid, reply(1)), 'unconfirmed')
        with self.assertRaises(ValueError):
            self.session.preview(Host(2), '5:3')
        self.session = ProfessionSession()
        host = Host(0)
        rid = self.start(host, [1])
        self.assertEqual(self.feed(host, rid, log(120, 2)), 'unconfirmed')

    def test_interruption_and_partial_receipts(self):
        host = Host(1)
        rid = self.start(host, [1])
        self.assertIsNone(self.feed(host, rid, stack(6, 4427)))
        self.assertEqual(self.session.invalidate(), 'unconfirmed')
        self.assertIsNone(self.feed(host, rid, log(120, 2)))
        with self.assertRaises(ValueError):
            self.session.preview(Host(1), '5:3')
        self.session = ProfessionSession()
        host = Host(3)
        rid = self.start(host, [1, 150, 151])
        self.assertEqual(self.feed(host, rid, fox(536)), 'unconfirmed')


if __name__ == '__main__':
    unittest.main()
