"""Synthetic sale protocol/authority tests; no live sale or price evidence."""
import _paths
import copy
import struct
import unittest

from shop_sale import SaleIntent, sale_offer, sale_offer_request, sell_one_request


def row(slot=3, item=5904, **changes):
    return dict(slot=slot, item=item, count=1, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0) | changes


def inventory(count=1, item=5904):
    return {'pocket': {'3': row(count=count, item=item), '4': row(4, 8115, count=9),
                       '0': row(0, 8326, duration=10800)},
            'equipment': {'1': row(1, 5905)}}


def record_bytes(record):
    return struct.pack('<HHBBIBB', *(record[k] for k in
                       ('item', 'count', 'option', 'option_level', 'duration',
                        'synergy', 'synergy_level')))


def delta(slot, record=None, mode=None):
    if mode is None:
        mode = 0 if record is None else 1
    return bytes((0x85, slot, mode)) + (record_bytes(record) if mode == 1 else b'')


def full(inv):
    body = b'\x68'
    for name in ('pocket', 'equipment'):
        body += bytes((len(inv[name]),))
        for record in inv[name].values():
            body += bytes((record['slot'],)) + record_bytes(record)
    return body


def be(gold):
    return b'\xbe' + struct.pack('<I', gold)


def sold(inv):
    result = copy.deepcopy(inv)
    source = result['pocket']['3']
    if source['count'] == 1:
        del result['pocket']['3']
    else:
        source['count'] -= 1
    return result


def intent(**changes):
    inv = changes.get('inventory', inventory())
    return SaleIntent(**(dict(request_id='sale-1', epoch=7, item_slot=3,
                             expected_item=copy.deepcopy(inv['pocket']['3']),
                             inventory=inv, expected_gold=1000,
                             offer=dict(npc=2, mode=1, sell_type=2, sell_ratio=50),
                             base_price=550, sequence=10) | changes))


def observe(use, body, before=None, after=None, gold_before=1000, gold_after=1000,
            sequence=11, epoch=7):
    before = inventory() if before is None else before
    return use.observe(body, epoch, sequence, inventory_before=before,
                       inventory_after=before if after is None else after,
                       gold_before=gold_before, gold_after=gold_after)


def remove(use, before=None, sequence=11):
    before = inventory() if before is None else before
    after = sold(before)
    return observe(use, delta(3, after['pocket'].get('3')), before, after,
                   sequence=sequence)


class SaleCodecTests(unittest.TestCase):
    def test_exact_wire_and_all_address_edges(self):
        for npc in range(64):
            self.assertEqual(sale_offer_request(npc), bytes((0x9b, npc, 1)))
            for slot in (0, 3, 79):
                self.assertEqual(sell_one_request(npc, slot), bytes((0x9e, npc, 1, slot, 1, 0)))
        self.assertEqual(sell_one_request(3, 3).hex(), '9e0301030100')
        self.assertEqual(sale_offer(bytearray.fromhex('9c03010232')),
                         dict(npc=3, mode=1, sell_type=2, sell_ratio=50))

    def test_offer_unknown_type_is_data_not_sale_authorization(self):
        offer = sale_offer(bytes.fromhex('9c02010132'))
        self.assertEqual(offer['sell_type'], 1)
        with self.assertRaises(ValueError):
            intent(offer=offer)

    def test_strict_codec_types_lengths_modes(self):
        for value in (-1, 64, True, 1.0, '1', None):
            with self.assertRaises(ValueError):
                sale_offer_request(value)
            with self.assertRaises(ValueError):
                sell_one_request(value, 3)
        for value in (-1, 80, True, 1.0, '1', None):
            with self.assertRaises(ValueError):
                sell_one_request(2, value)
        for body in (None, [], '9c02010232', b'', bytes.fromhex('9c020102'),
                     bytes.fromhex('9c0201023200'), bytes.fromhex('9b02010232'),
                     bytes.fromhex('9c40010232'), bytes.fromhex('9c02000232')):
            with self.subTest(body=body), self.assertRaises(ValueError):
                sale_offer(body)


class SaleIntentTests(unittest.TestCase):
    def test_clear_then_gold_for_audited_nonstacking_items(self):
        for item in range(5904, 5911):
            price = 550 if item < 5908 else 825
            revenue = price * 50 // 100
            for count in (1,):
                inv = inventory(count, item)
                use = intent(inventory=inv, base_price=price)
                self.assertEqual(use.payload, bytes.fromhex('9e0201030100'))
                self.assertIsNone(remove(use, inv))
                self.assertTrue(use.public()['inventory_observed'])
                post = sold(inv)
                self.assertEqual(observe(use, be(1000 + revenue), post,
                                         gold_after=1000 + revenue, sequence=12), 'confirmed')
                self.assertEqual(use.public()['revenue'], revenue)
                self.assertEqual(use.public()['status'], 'confirmed')

    def test_offer_ratio_floor_and_server_gold_cap(self):
        for item, price in ((5904, 550), (5908, 825)):
            for ratio in (1, 50, 100, 255):
                revenue = price * ratio // 100
                use = intent(inventory=inventory(item=item), base_price=price,
                             expected_gold=4200000000 - revenue,
                             offer=dict(npc=63, mode=1, sell_type=2, sell_ratio=ratio))
                self.assertEqual(use.public()['expected_gold_after'], 4200000000)
                with self.assertRaises(ValueError):
                    intent(inventory=inventory(item=item), base_price=price,
                           expected_gold=4200000001 - revenue,
                           offer=dict(npc=63, mode=1, sell_type=2, sell_ratio=ratio))
        for gold in (4200000000, 4294967295, 4294967296, -1, True, 1.0):
            with self.assertRaises(ValueError):
                intent(expected_gold=gold)

    def test_supported_source_and_trusted_price_gate(self):
        for item in (806, 8115, 8593, 8326, 5903, 5911):
            with self.assertRaises(ValueError):
                intent(inventory=inventory(item=item))
        for count in (0, 2, 999, 1000, 65535):
            with self.assertRaises(ValueError):
                intent(inventory=inventory(count))
        for field in ('option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            inv = inventory()
            inv['pocket']['3'][field] = 1
            with self.assertRaises(ValueError):
                intent(inventory=inv)
        for price in (0, 549, 551, 825, 4294967295, True, 550.0, '550'):
            with self.assertRaises(ValueError):
                intent(base_price=price)
        for expected in (None, {}, row(count=2), row(count=True), row(extra=1)):
            with self.assertRaises(ValueError):
                intent(expected_item=expected)

    def test_offer_exact_fields_and_request_context_types(self):
        good = dict(npc=2, mode=1, sell_type=2, sell_ratio=50)
        invalid = [None, {}, good | {'extra': 1}]
        for field in good:
            invalid.extend(good | {field: value} for value in (None, True, 1.0, '1', -1, 256))
        invalid += [good | {'npc': 64}, good | {'mode': 0},
                    good | {'sell_type': 1}, good | {'sell_ratio': 0}]
        for offer in invalid:
            with self.subTest(offer=offer), self.assertRaises(ValueError):
                intent(offer=offer)
        for field in ('epoch', 'sequence'):
            for value in (-1, True, 1.0, '1', None, 2 ** 53):
                with self.assertRaises(ValueError):
                    intent(**{field: value})
        for request_id in ('', 'x' * 81, 'has space', '汉', True, None):
            with self.assertRaises(ValueError):
                intent(request_id=request_id)

    def test_partial_same_value_and_timeout_never_confirm(self):
        for path in ('nothing', 'same_gold', 'inventory', 'inventory_same_gold'):
            use = intent()
            post = inventory()
            if path.startswith('inventory'):
                self.assertIsNone(remove(use))
                post = sold(post)
            if path.endswith('gold'):
                self.assertIsNone(observe(use, be(1000), post, sequence=12))
            self.assertEqual(use.public()['status'], 'pending')
            self.assertEqual(use.finish_unconfirmed(), 'unconfirmed')
            self.assertEqual(observe(use, be(1275), post, gold_after=1275, sequence=13), 'unconfirmed')

    def test_positive_gold_before_source_is_conflict(self):
        use = intent()
        self.assertEqual(observe(use, be(1275), gold_after=1275), 'conflict')
        self.assertEqual(remove(use, sequence=12), 'conflict')
        self.assertFalse(use.public()['inventory_observed'])

    def test_same_gold_then_source_then_credit_is_valid(self):
        use = intent()
        self.assertIsNone(observe(use, be(1000)))
        self.assertIsNone(remove(use, sequence=12))
        self.assertEqual(observe(use, be(1275), sold(inventory()), gold_after=1275,
                                 sequence=13), 'confirmed')

    def test_wrong_delta_quantity_metadata_or_mode_conflicts(self):
        for initial, changed in ((inventory(), row(count=0)),
                                 (inventory(), row(count=2)), (inventory(), row(item=5905)),
                                 (inventory(), row(option=1))):
            after = copy.deepcopy(initial)
            if changed is None:
                del after['pocket']['3']
            else:
                after['pocket']['3'] = changed
            self.assertEqual(observe(intent(inventory=initial), delta(3, changed), initial, after), 'conflict')
        self.assertEqual(observe(intent(), delta(3, mode=2), inventory(), sold(inventory())), 'conflict')

    def test_source_noop_or_duplicate_is_never_second_receipt(self):
        use = intent()
        self.assertIsNone(observe(use, delta(3, row())))
        self.assertFalse(use.public()['inventory_observed'])
        self.assertIsNone(remove(use, sequence=12))
        post = sold(inventory())
        self.assertIsNone(observe(use, delta(3), post, sequence=13))
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(observe(use, be(1275), post, gold_after=1275, sequence=14), 'confirmed')

    def test_duplicate_or_old_sequences_cannot_supply_evidence(self):
        use = intent()
        self.assertIsNone(remove(use))
        for seq in (0, 10, 11):
            self.assertIsNone(observe(use, be(1275), sold(inventory()),
                                      gold_after=1275, sequence=seq))
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(observe(use, be(1275), sold(inventory()), gold_after=1275,
                                 sequence=12), 'confirmed')

    def test_old_epoch_or_sequence_ignores_even_malformed_input(self):
        use = intent()
        initial = use.public()
        for epoch, seq in ((6, 11), (8, 11), (7, 10), (7, 0)):
            self.assertIsNone(use.observe(None, epoch, seq, inventory_before=None,
                                         inventory_after=None, gold_before=None, gold_after=None))
        self.assertEqual(use.public(), initial)

    def test_other_pocket_mutation_before_or_between_receipts_conflicts(self):
        for partial in (False, True):
            use = intent()
            before = inventory()
            if partial:
                remove(use)
                before = sold(before)
            after = copy.deepcopy(before)
            after['pocket']['4']['count'] -= 1
            self.assertEqual(observe(use, delta(4, after['pocket']['4']), before, after,
                                     sequence=12), 'conflict')

    def test_equipment_change_conflicts(self):
        before, after = inventory(), inventory()
        del after['equipment']['1']
        # 8B actor:u16 appearance:u16 slot:u8 reason:u8; own actor checked by caller.
        from equipment import equipment_event
        body = bytes.fromhex('8b030000000100')
        self.assertEqual(equipment_event(body)['slot'], 1)
        self.assertEqual(observe(intent(), body, before, after), 'conflict')

    def test_gold_debit_wrong_credit_or_overflow_conflicts(self):
        for partial in (False, True):
            for value in (0, 999, 1001, 1274, 1276, 4294967295):
                use = intent()
                before = inventory()
                if partial:
                    remove(use)
                    before = sold(before)
                self.assertEqual(observe(use, be(value), before, gold_after=value, sequence=12), 'conflict')

    def test_missing_continuity_is_conflict_even_with_matching_final_receipts(self):
        use = intent()
        before = inventory()
        before['pocket']['4']['count'] -= 1
        after = sold(before)
        self.assertEqual(observe(use, delta(3), before, after), 'conflict')
        use = intent()
        remove(use)
        self.assertEqual(observe(use, be(1275), sold(inventory()), gold_before=999,
                                 gold_after=1275, sequence=12), 'conflict')

    def test_snapshot_never_receipt_before_or_after_partial(self):
        for partial in (False, True):
            for final_state in (inventory(), sold(inventory()), {'pocket': {}, 'equipment': {}}):
                use = intent()
                before = inventory()
                if partial:
                    remove(use)
                    before = sold(before)
                self.assertEqual(observe(use, full(final_state), before, final_state,
                                         sequence=12), 'unconfirmed')
                self.assertEqual(observe(use, be(1275), final_state, gold_after=1275,
                                         sequence=13), 'unconfirmed')

    def test_malformed_packet_or_forged_transition_is_atomic(self):
        invalid = [(b'', inventory(), 1000), (b'\x85\x03', inventory(), 1000),
                   (b'\x85\x03\x00\x00', inventory(), 1000),
                   (b'\xbe\x00', inventory(), 1000), (be(1275), inventory(), 1000),
                   (delta(4, row(4, 8115, count=9)), sold(inventory()), 1000),
                   (b'\xf3', inventory(), 1275)]
        use = intent()
        initial = copy.deepcopy(use.__dict__)
        for body, after, gold in invalid:
            with self.subTest(body=body), self.assertRaises(ValueError):
                observe(use, body, after=after, gold_after=gold)
            self.assertEqual(use.__dict__, initial)
        remove(use)
        initial = copy.deepcopy(use.__dict__)
        with self.assertRaises(ValueError):
            observe(use, be(1275) + b'\x00', sold(inventory()), gold_after=1275, sequence=12)
        self.assertEqual(use.__dict__, initial)
        self.assertEqual(observe(use, be(1275), sold(inventory()), gold_after=1275,
                                 sequence=12), 'confirmed')

    def test_invalid_inventory_shape_and_numeric_types_are_atomic(self):
        invalid = [None, {}, {'pocket': {}, 'equipment': {}, 'extra': 1}]
        for container, slot in (('pocket', '3'), ('equipment', '1')):
            for field, value in (('count', True), ('slot', 80), ('item', -1),
                                 ('duration', 4294967296), ('count', 1.0)):
                inv = inventory()
                inv[container][slot][field] = value
                invalid.append(inv)
            inv = inventory()
            inv[container]['03'] = inv[container].pop(slot)
            invalid.append(inv)
        use = intent()
        initial = copy.deepcopy(use.__dict__)
        for inv in invalid:
            with self.assertRaises(ValueError):
                use.observe(b'\xf3', 7, 11, inventory_before=inventory(),
                            inventory_after=inv, gold_before=1000, gold_after=1000)
            self.assertEqual(use.__dict__, initial)
        for field in ('epoch', 'sequence', 'gold_before', 'gold_after'):
            for value in (True, -1, 1.0, None):
                with self.assertRaises(ValueError):
                    observe(use, b'\xf3', **{field: value})
                self.assertEqual(use.__dict__, initial)

    def test_immutable_inputs_outputs_and_every_terminal_latches(self):
        inv = inventory()
        offer = dict(npc=2, mode=1, sell_type=2, sell_ratio=50)
        use = intent(inventory=inv, offer=offer)
        inv['pocket']['3']['count'] = 5
        offer['sell_ratio'] = 100
        public = use.public()
        public['offer']['sell_ratio'] = 255
        self.assertEqual(use.public()['offer']['sell_ratio'], 50)
        self.assertIsNone(remove(use))
        observe(use, be(1275), sold(inventory()), gold_after=1275, sequence=12)
        for state in ('confirmed', 'unconfirmed', 'conflict'):
            terminal = use if state == 'confirmed' else intent()
            if state != 'confirmed':
                terminal.finish(state)
            saved = copy.deepcopy(terminal.__dict__)
            self.assertEqual(terminal.observe(None, None, None, inventory_before=None,
                                              inventory_after=None, gold_before=None,
                                              gold_after=None), state)
            self.assertEqual(terminal.finish('confirmed'), state)
            self.assertEqual(terminal.__dict__, saved)
        for state in ('confirmed', 'rejected', 'pending', None, True, []):
            with self.assertRaises(ValueError):
                intent().finish(state)


if __name__ == '__main__':
    unittest.main()
