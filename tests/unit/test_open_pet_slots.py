"""T275 synthetic offline count boundaries; no captured or live evidence."""
import _paths
import copy
import struct
import unittest

from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from pet_summon import PetSummon
from pet_view import PetView
import test_pet_lifecycle as vectors
import test_pet_summon_session as session_fixture


def source(count, storage=1, slot=0, variant=0):
    body = bytearray(vectors.packet(storage, slot, count))
    body[31] = variant
    # Nonzero tails make invented zero padding visible, including count=0.
    for offset, value in zip((105, 111, 117), (101, 202, 303)):
        struct.pack_into('<I', body, offset, value)
    return bytes(body)


class OpenPetSlotsTests(unittest.TestCase):
    def test_codec_exact_lengths_and_actual_tuples(self):
        for opcode in (0x8e, 0x8f):
            for length in range(1, 36):
                body = bytes((opcode, 0, 0))[:length] + bytes(max(0, length - 3))
                legal = (3, 7, 11, 15) if opcode == 0x8f else (15,)
                with self.subTest(opcode=opcode, length=length):
                    if length in legal:
                        event = parse_pet_control(body)
                        self.assertEqual(event['equipment_durations'], (0,) * ((length - 3) // 4))
                    else:
                        with self.assertRaises(ValueError):
                            parse_pet_control(body)
        for count in range(4):
            values = (0x12345678, 0xffffffff, 0)[:count]
            frame = vectors.conversion(0x8f, active=2, pocket=19, durations=values)
            event = parse_pet_control(bytearray(frame))
            self.assertEqual(event['equipment_durations'], values)
            self.assertEqual((event['pocket_slot'], event['active_slot']), (19, 2))
            for active, pocket in ((3, 0), (0, 20)):
                with self.assertRaises(ValueError):
                    parse_pet_control(vectors.conversion(0x8f, active, pocket, values))

    def test_view_updates_only_prefix_and_inherits_latest_tail_not_origin_tail(self):
        for count in range(4):
            with self.subTest(count=count):
                original = PetView(source(count))
                before = original.public()
                values = (0, 7, 0xffffffff)[:count]
                active = original.converted(0, 2, values)
                actual = active.public()
                self.assertEqual(actual['view']['equipment_durations'], list(values) + [101, 202, 303][count:])
                self.assertEqual(actual['view']['equipment_items'], before['view']['equipment_items'])
                self.assertEqual(actual['view']['equipment_slots'], count)
                self.assertEqual(actual['origin'], before['origin'])
                self.assertFalse(actual['stats_current'])
                self.assertEqual(original.public(), before)
                recalled = active.converted(1, 19, (404, 505, 606))
                again = recalled.converted(0, 0, values).public()
                self.assertEqual(again['view']['equipment_durations'], list(values) + [404, 505, 606][count:])
                self.assertEqual(again['origin'], before['origin'])
                self.assertFalse(again['stats_current'])

    def test_count_tuple_mismatch_is_atomic_for_all_source_counts_and_directions(self):
        for count in range(4):
            life = PetLifecycle(7)
            life.apply(source(count), 7, 1)
            for received in range(5):
                if received == count:
                    continue
                before = life.snapshot()
                with self.subTest(count=count, received=received), self.assertRaises(ValueError):
                    life.apply(vectors.conversion(0x8f, durations=(9,) * received), 7, 2)
                self.assertEqual(life.snapshot(), before)
            life.apply(vectors.conversion(0x8f, durations=(9,) * count), 7, 2)
            life.apply(b'\x53\x00', 7, 3)
            for received in (0, 1, 2, 4):
                before = life.snapshot()
                with self.assertRaises(ValueError):
                    life.apply(vectors.conversion(0x8e, durations=(8,) * received), 7, 4)
                self.assertEqual(life.snapshot(), before)
            life.apply(vectors.conversion(0x8e, durations=(8, 7, 6)), 7, 4)
            recalled = life.snapshot()['records']['1:0']['projection']
            self.assertEqual(recalled['view']['equipment_durations'], [8, 7, 6])
            self.assertEqual(recalled['view']['equipment_slots'], count)

    def test_generation_change_prevents_short_conversion_attribution(self):
        for count in range(4):
            life = PetLifecycle(7)
            life.apply(source(count), 7, 1)
            intent = PetSummon('old-generation', 0, 0, life)
            life.apply(source(count), 7, 2)  # Byte-identical 67 is a new generation.
            before = copy.copy(life)
            frame = vectors.conversion(0x8f, durations=(9,) * count)
            life.apply(frame, 7, 3)
            self.assertEqual(intent.observe(frame, before, life, 7, 3), 'conflict')

    def test_death_recall_full_record_revive_cycle_all_counts(self):
        for count in range(4):
            life = PetLifecycle(7)
            life.apply(source(count, 0, 2), 7, 1)
            origin = life.snapshot()['records']['0:2']['projection']['origin']
            life.observe_state(2, 1, 7, 2)
            life.apply(b'\x53\x02', 7, 3)
            life.apply(vectors.conversion(0x8e, 2, 19, (4, 5, 6)), 7, 4)
            recalled = life.snapshot()['records']['1:19']
            self.assertEqual(recalled['projection']['origin'], origin)
            full = source(count, 1, 19, variant=1)
            life.apply(full, 7, 5)
            refreshed = life.snapshot()['records']['1:19']
            self.assertNotEqual(refreshed['generation'], recalled['generation'])
            self.assertNotEqual(refreshed['projection']['origin'], origin)
            life.apply(b'\xa4\x13', 7, 6)
            revived = life.snapshot()['records']['1:19']
            self.assertEqual(revived['generation'], refreshed['generation'])
            self.assertEqual(revived['projection']['view']['equipment_slots'], count)
            self.assertEqual(revived['projection']['origin'], refreshed['projection']['origin'])
            intent = PetSummon('revived', 19, 2, life)
            before = copy.copy(life)
            frame = vectors.conversion(0x8f, 2, 19, (9,) * count)
            life.apply(frame, 7, 7)
            self.assertIsNone(intent.observe(frame, before, life, 7, 7))
            before = copy.copy(life)
            life.apply(vectors.stats(2), 7, 8)
            self.assertEqual(intent.observe(vectors.stats(2), before, life, 7, 8), 'confirmed')


class OpenPetSlotsSessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_api_revive_short_8f_and_bc_each_count(self):
        for count in range(4):
            with self.subTest(count=count):
                h = session_fixture.PetSummonSessionTests()
                await h.asyncSetUp()
                try:
                    await h.b.on_packet(source(count, 1, 19, variant=1), 101)
                    h.obj['expected_source'] = copy.deepcopy(h.b.world['pets']['1:19'])
                    with self.assertRaises(ValueError):
                        await h.summon()
                    await h.b.on_packet(b'\xa4\x13', 102)
                    with self.assertRaises(ValueError):  # Complete stale expected row still fails.
                        await h.summon()
                    h.obj['expected_source'] = copy.deepcopy(h.b.world['pets']['1:19'])
                    origin = h.obj['expected_source']['origin']
                    self.assertEqual(h.obj['expected_source']['equipment_slots'], count)
                    self.assertEqual((await h.summon())['status'], 'pending')
                    self.assertEqual(len(h.frames), 1)
                    await h.b.on_packet(vectors.conversion(0x8f, 2, 19, (9,) * count), 103)
                    self.assertEqual(h.status(), 'pending')
                    row = h.b.world['pets']['0:2']
                    self.assertEqual(row['origin'], origin)
                    self.assertEqual(row['equipment_durations'], [9] * count + [101, 202, 303][count:])
                    self.assertFalse(row['stats_current'])
                    await h.b.on_packet(vectors.stats(2), 104)
                    self.assertEqual(h.status(), 'confirmed')
                    self.assertTrue(h.b.world['pets']['0:2']['stats_current'])
                    self.assertEqual((await h.summon())['status'], 'confirmed')
                    self.assertEqual(len(h.frames), 1)
                finally:
                    await h.asyncTearDown()

    async def test_api_count_types_unknown_counts_and_expected_mismatch_never_write(self):
        h = session_fixture.PetSummonSessionTests()
        await h.asyncSetUp()
        try:
            for count in (4, 255):
                await h.b.on_packet(source(count, 1, 19), 101)
                h.obj['expected_source'] = copy.deepcopy(h.b.world['pets']['1:19'])
                with self.assertRaises(ValueError):
                    await h.summon()
            await h.b.on_packet(source(0, 1, 19), 102)
            expected = copy.deepcopy(h.b.world['pets']['1:19'])
            for count in (True, False, 0.0, '0', None, -1, 4, 1):
                h.obj['expected_source'] = {**expected, 'equipment_slots': count}
                with self.subTest(count=count), self.assertRaises(ValueError):
                    await h.summon()
            self.assertEqual(h.frames, [])
        finally:
            await h.asyncTearDown()
