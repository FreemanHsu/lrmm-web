"""A 95 is not an owner result just because a matching cast is in flight."""
import _paths
import struct
import unittest

from area_broadcast import remote_area_observation


class AreaBroadcastTests(unittest.TestCase):
    def setUp(self):
        self.first = {'3:8191': 8, '4:8191': 9}
        entities = {key: dict(key=key, kind=int(key[0]), id=8191, entry_generation=generation)
                    for key, generation in self.first.items()}
        self.world = dict(player=dict(entity_id=1023), entities=entities)

    def packet(self, source=3, actor=8191, center=8191, target=4, rows=()):
        return (struct.pack('<BHBHBHBH', 0x95, (source << 13) | actor, target, center, 1, 13, 1, len(rows))
                + b''.join(struct.pack('<BHHB', code, identity, 0, code) for code, identity in rows))

    def observe(self, packet):
        return remote_area_observation(self.world, self.first, packet)

    def test_untrusted_framing_and_local_source_stay_with_owner(self):
        packet = self.packet()
        for body in (packet[:-1], packet + b'\0', b'\x9a' + packet[1:], self.packet(actor=1023),
                     self.packet(source=5), self.packet(target=5), self.packet(rows=[(1, 5 << 13)])):
            self.assertIsNone(self.observe(body))
        for me in (None, -1, True, 8192):
            self.world['player']['entity_id'] = me
            self.assertIsNone(self.observe(packet))

    def test_full_ids_no_hit_inference_even_with_empty_list(self):
        event = self.observe(self.packet())
        self.assertEqual(event, dict(source_kind=3, source_id=8191, target_kind=4, target_id=8191,
                                     skill=13, level=1, raw_result=1, source='3:8191', target='4:8191',
                                     source_entry_generation=8, target_entry_generation=9))
        self.assertEqual(event, self.observe(self.packet(rows=[(1, 4 << 13)])))
        self.assertEqual(self.observe(self.packet(center=65535)), {})
        self.assertEqual(self.observe(self.packet(rows=[(9, 4 << 13)])), {})
        self.assertEqual(self.observe(self.packet(rows=[(1, 3 << 13)])), {})

    def test_only_first_visible_hero_and_center_may_be_projected(self):
        for kind in (0, 1, 2, 4):
            self.assertEqual(self.observe(self.packet(source=kind, actor=1023)), {})
        for key in self.first:
            entity = self.world['entities'][key]
            for field in ('key', 'id', 'entry_generation', 'kind'):
                saved = entity.pop(field)
                self.assertEqual(self.observe(self.packet()), {})
                entity[field] = saved
            entity['entry_generation'] += 1
            self.assertEqual(self.observe(self.packet()), {})
            entity['entry_generation'] -= 1
