"""T785 synthetic observations only; no live consumption or save claims."""
import _paths
import copy
import unittest

from dye_item import DyeItemUse, character_color, dye_use_request

COLORS = {806: 8569, 807: 23017, 808: 22176}


def item(number=806, slot=17):
    return dict(slot=slot, item=number, count=1, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


class DyeCodecTests(unittest.TestCase):
    def test_fixed_wire_all_slots(self):
        for slot in range(80):
            self.assertEqual(dye_use_request(slot), bytes((0x84, slot, 3)))
        for slot in (-1, 80, True, False, 17.0, '17', None):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                dye_use_request(slot)

    def test_fc_known_colors_and_u16_boundaries(self):
        for color in (0, 65535, *COLORS.values()):
            raw = bytes((0xFC, 0)) + color.to_bytes(2, 'little')
            for body in (raw, bytearray(raw)):
                before = copy.deepcopy(body)
                result = character_color(body)
                self.assertEqual(result, dict(channel=0, color=color))
                result['color'] = -1
                self.assertEqual(character_color(body)['color'], color)
                self.assertEqual(body, before)

    def test_fc_strict_type_opcode_channel_and_length(self):
        raw = bytes.fromhex('fc007921')
        cases = [None, 'fc007921', list(raw), memoryview(raw), b'',
                 b'\x85\x00\x79\x21', raw + b'\0']
        cases += [raw[:size] for size in range(4)]
        cases += [bytes((0xFC, channel, 0, 0)) for channel in range(1, 256)]
        for body in cases:
            with self.subTest(body=body), self.assertRaises(ValueError):
                character_color(body)


class DyeItemTests(unittest.TestCase):
    def make(self, number=806, before=65535, slot=17):
        record = item(number, slot)
        use = DyeItemUse('synthetic-dye', slot, record, color_before=before)
        return use, {str(slot): record}

    def test_exact_public_shape_and_original_profiles(self):
        for number, color in COLORS.items():
            use, pocket = self.make(number)
            self.assertEqual(use.public(), dict(
                kind='use_dye', request_id='synthetic-dye', source_slot=17,
                item=pocket['17'], profile_id=f'ordinary-dye-{number}-v1',
                status='pending', state_before={'color': 65535},
                expected_after={'color': color}, observed={'source': False, 'color': None}))
            self.assertEqual((use.request_id, use.source), ('synthetic-dye', 17))

    def test_all_profiles_orders_and_same_color_still_need_consumption(self):
        for number, color in COLORS.items():
            for before in (0, 65535, color):
                for first in ('color', 'source'):
                    with self.subTest(number=number, before=before, first=first):
                        use, pocket = self.make(number, before)
                        if first == 'color':
                            self.assertIsNone(use.observe_color(pocket, 0, color))
                            self.assertEqual(use.public()['status'], 'pending')
                        del pocket['17']
                        self.assertEqual(use.observe(pocket, 17),
                                         'confirmed' if first == 'color' else None)
                        self.assertEqual(use.observe_color(pocket, 0, color), 'confirmed')
                        self.assertEqual(use.public()['observed'], dict(source=True, color=color))

    def test_invalid_constructor_records(self):
        base = item()
        cases = [None, {}, dict(base, extra=0), dict(base, item=809),
                 dict(base, slot=16)]
        cases += [dict(base, count=v) for v in (0, 2, 999, True, 1.0, '1')]
        cases += [dict(base, **{key: 1}) for key in
                  ('duration', 'option', 'option_level', 'synergy', 'synergy_level')]
        cases += [{k: v for k, v in base.items() if k != key} for key in base]
        cases += [dict(base, **{key: float(value)}) for key, value in base.items()]
        for record in cases:
            with self.subTest(record=record), self.assertRaises(ValueError):
                DyeItemUse('use', 17, record, color_before=0)

    def test_invalid_constructor_id_slot_color(self):
        for request_id in (None, 1, True, '', 'a b', '中文', 'a' * 81):
            with self.assertRaises(ValueError):
                DyeItemUse(request_id, 17, item(), color_before=0)
        for slot in (-1, 80, True, 17.0, '17'):
            with self.assertRaises(ValueError):
                DyeItemUse('use', slot, item(), color_before=0)
        for color in (-1, 65536, True, False, 0.0, '0', None):
            with self.assertRaises(ValueError):
                DyeItemUse('use', 17, item(), color_before=color)

    def test_constructor_and_public_copies_do_not_alias(self):
        use, pocket = self.make()
        original = use.public()
        pocket['17']['count'] = 2
        public = use.public()
        public['item']['item'] = 807
        public['state_before']['color'] = 0
        public['expected_after']['color'] = 0
        public['observed']['source'] = True
        public['status'] = 'confirmed'
        self.assertEqual(use.public(), original)
        with self.assertRaises(AttributeError):
            use.source = 18
        with self.assertRaises(AttributeError):
            use.request_id = 'changed'

    def test_unchanged_85_then_unobserved_removal_does_not_count(self):
        use, pocket = self.make()
        self.assertIsNone(use.observe(pocket, 17))
        del pocket['17']
        self.assertIsNone(use.observe_color(pocket, 0, 8569))
        for slot in (None, 0, 16, 18, 79):
            self.assertIsNone(use.observe(pocket, slot))
        self.assertFalse(use.public()['observed']['source'])
        self.assertEqual(use.observe(pocket, 17), 'confirmed')

    def test_no_observed_color_from_constructor_same_value(self):
        use, pocket = self.make(before=8569)
        del pocket['17']
        self.assertIsNone(use.observe(pocket, 17))
        self.assertIsNone(use.public()['observed']['color'])
        self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_source_replacement_and_invalid_records_conflict(self):
        base = item()
        changes = [None, {}, dict(base, item=807), dict(base, count=0),
                   dict(base, count=2), dict(base, count=True), dict(base, count=1.0),
                   dict(base, slot=18), dict(base, extra=0)]
        changes += [dict(base, **{key: 1}) for key in
                    ('duration', 'option', 'option_level', 'synergy', 'synergy_level')]
        for record in changes:
            for observer in ('source', 'color', 'other'):
                use, pocket = self.make()
                pocket['17'] = record
                before = copy.deepcopy(pocket)
                with self.subTest(record=record, observer=observer):
                    result = (use.observe_color(pocket, 0, 8569) if observer == 'color'
                              else use.observe(pocket, 17 if observer == 'source' else 18))
                    self.assertEqual(result, 'conflict')
                    self.assertFalse(use.public()['observed']['source'])
                    self.assertEqual(pocket, before)

    def test_consumed_source_reappearance_cannot_confirm(self):
        for observer in ('source', 'color', 'other'):
            use, pocket = self.make()
            pocket.clear()
            self.assertIsNone(use.observe(pocket, 17))
            pocket['17'] = item()
            result = (use.observe_color(pocket, 0, 8569) if observer == 'color'
                      else use.observe(pocket, 17 if observer == 'source' else 18))
            self.assertEqual(result, 'conflict')
            self.assertTrue(use.public()['observed']['source'])

    def test_conflicting_color_is_preserved_with_or_without_source_proof(self):
        for number, expected in COLORS.items():
            for color in (0, 65535, (expected + 1) % 65536):
                for consumed in (False, True):
                    use, pocket = self.make(number)
                    if consumed:
                        pocket.clear()
                        use.observe(pocket, 17)
                    self.assertEqual(use.observe_color(pocket, 0, color), 'conflict')
                    self.assertEqual(use.public()['observed'], dict(source=consumed, color=color))
                    self.assertEqual(use.observe_color({}, 0, expected), 'conflict')
                    self.assertEqual(use.public()['observed']['color'], color)

    def test_duplicate_partial_events_are_idempotent_and_read_only(self):
        for first in ('source', 'color'):
            use, pocket = self.make()
            if first == 'source':
                pocket.clear()
            before = copy.deepcopy(pocket)
            for _ in range(3):
                result = (use.observe(pocket, 17) if first == 'source'
                          else use.observe_color(pocket, 0, 8569))
                self.assertIsNone(result)
                self.assertEqual(pocket, before)
            if first == 'source':
                self.assertEqual(use.observe_color(pocket, 0, 8569), 'confirmed')
            else:
                pocket.clear()
                self.assertEqual(use.observe(pocket, 17), 'confirmed')

    def test_full68_never_provides_either_old_ack(self):
        for partial in ('none', 'source', 'color'):
            use, pocket = self.make()
            if partial == 'source':
                pocket.clear()
                use.observe(pocket, 17)
            elif partial == 'color':
                use.observe_color(pocket, 0, 8569)
            observed = use.public()['observed']
            self.assertEqual(use.observe({}, full=True), 'unconfirmed')
            self.assertEqual(use.public()['observed'], observed)
            self.assertEqual(use.observe({}, 17), 'unconfirmed')
            self.assertEqual(use.observe_color({}, 0, 8569), 'unconfirmed')

    def test_all_terminal_states_are_immutable_even_after_bad_late_inputs(self):
        for terminal in ('confirmed', 'conflict', 'unconfirmed'):
            use, pocket = self.make()
            if terminal == 'confirmed':
                pocket.clear()
                use.observe(pocket, 17)
                use.observe_color(pocket, 0, 8569)
            else:
                use.finish(terminal)
            before = use.public()
            for _ in range(2):
                self.assertEqual(use.observe(None, slot=True, full=1), terminal)
                self.assertEqual(use.observe_color(None, -1, None), terminal)
                self.assertEqual(use.observe({}, full=True), terminal)
                self.assertEqual(use.finish('conflict'), terminal)
                self.assertEqual(use.finish('unconfirmed'), terminal)
            self.assertEqual(use.public(), before)

    def test_invalid_pending_inputs_fail_atomically(self):
        bad_pockets = [None, [], {17: item()}, {'017': item()}, {'80': item()}]
        calls = [lambda u, p=p: u.observe(p, 17) for p in bad_pockets]
        calls += [lambda u, p=p: u.observe_color(p, 0, 8569) for p in bad_pockets]
        calls += [lambda u, s=s: u.observe({}, s) for s in (-1, 80, True, 17.0, '17')]
        calls += [lambda u, f=f: u.observe({}, 17, f) for f in (None, 1, 'true')]
        calls += [lambda u, c=c: u.observe_color({}, c, 8569)
                  for c in (-1, 1, 255, True, 0.0, '0', None)]
        calls += [lambda u, c=c: u.observe_color({}, 0, c)
                  for c in (-1, 65536, True, False, 8569.0, '8569', None)]
        for call in calls:
            use, pocket = self.make()
            use.observe_color(pocket, 0, 8569)
            before = use.public()
            with self.assertRaises(ValueError):
                call(use)
            self.assertEqual(use.public(), before)

    def test_finish_only_allows_unresolved_outcomes_and_preserves_partial(self):
        use, pocket = self.make()
        use.observe_color(pocket, 0, 8569)
        before = use.public()
        for status in ('pending', 'confirmed', 'rejected', None, True, 1, []):
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public(), before)
        self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
        self.assertEqual(use.public()['observed'], before['observed'])


if __name__ == '__main__':
    unittest.main()
