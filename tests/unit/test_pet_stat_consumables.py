"""Offline synthetic T743 observations, never a real pet or item consumption."""
import _paths
import copy
import unittest

from pet_stat_consumables import (ITEMS, PetStatItemUse, pet_consumable_profile,
                                  pet_consumable_profiles, pet_stat_use_request)

TARGET = dict(slot=1, generation=7, resource=269)
PET = dict(status=0, hp=0, mp=0, max_hp=1000, max_mp=100)


def item(number=3704, count=2):
    return dict(slot=3, item=number, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


class PetStatConsumableTests(unittest.TestCase):
    def make(self, number=3704, count=2, pet=None):
        source = item(number, count)
        return PetStatItemUse('synthetic-pet-item', 3, source, target=TARGET,
                              pet=PET if pet is None else pet, barrier=20), {'3': source}

    @staticmethod
    def reduce(pocket):
        if pocket['3']['count'] == 1:
            del pocket['3']
        else:
            pocket['3'] = dict(pocket['3'], count=pocket['3']['count'] - 1)

    def source(self, use, pocket, sequence=22, slot=3, opcode=0x85):
        return use.observe_source(pocket, slot, sequence, opcode=opcode)

    def stat(self, use, pocket, sequence=21, target=None, index=10, value=100, opcode=0xBD):
        return use.observe_pet_stat(pocket, TARGET if target is None else target,
                                    index, value, sequence, opcode=opcode)

    def test_explicit_profile_family_and_copy_isolation(self):
        profiles = [p for p in pet_consumable_profiles() if p['item'] in ITEMS]
        self.assertEqual(tuple(p['item'] for p in profiles), ITEMS)
        for profile in profiles:
            self.assertEqual(profile['target'], 'own_active_pet')
            self.assertFalse(profile['evidence']['live_pet_use_verified'])
            profile['configuration']['restrict_type'] = 999
        self.assertEqual(pet_consumable_profile(3704)['configuration']['restrict_type'], 262)
        for unknown in (True, 3704.0, '3704', 77, 8115, 9392, None):
            self.assertIsNone(pet_consumable_profile(unknown))

    def test_wire_active_slots_only_strict_types(self):
        for source in (0, 18, 79):
            for slot in range(3):
                self.assertEqual(pet_stat_use_request(source, slot), bytes([0x84, source, slot]))
        for source in (True, -1, 80, 1.0, '1'):
            with self.assertRaises(ValueError):
                pet_stat_use_request(source, 1)
        for slot in (True, -1, 3, 4, 20, 1.0, '1'):
            with self.assertRaises(ValueError):
                pet_stat_use_request(18, slot)

    def test_all_ten_items_all_active_slots_both_orders_last_and_stack(self):
        for profile in (pet_consumable_profile(number) for number in ITEMS):
            for slot in range(3):
                for order in ('source', 'stat'):
                    for count in (1, 3, 999):
                        with self.subTest(item=profile['item'], slot=slot, order=order, count=count):
                            target = dict(TARGET, slot=slot)
                            record = item(profile['item'], count)
                            use = PetStatItemUse('use', 3, record, target=target, pet=PET, barrier=20)
                            pocket = {'3': record}
                            if order == 'stat':
                                self.assertIsNone(self.stat(use, pocket, target=target, index=profile['stat_index']))
                            self.reduce(pocket)
                            self.assertEqual(self.source(use, pocket, sequence=22),
                                             'confirmed' if order == 'stat' else None)
                            self.assertEqual(self.stat(use, pocket, sequence=23, target=target,
                                                       index=profile['stat_index']), 'confirmed')

    def test_hp_zero_and_full_value_are_legal_without_predicted_ack(self):
        for number in (3704, 3705):
            for hp, mp in ((0, 0), (1000, 100)):
                use, pocket = self.make(number, pet=dict(PET, hp=hp, mp=mp))
                self.assertEqual(use.public()['pet_before']['hp'], hp)
                self.reduce(pocket)
                self.source(use, pocket)
                self.assertEqual(use.public()['status'], 'pending')
                # Actual value need not equal preview; concurrent natural regen is not inferred.
                self.assertEqual(self.stat(use, pocket, sequence=23,
                                           index=10 if number == 3704 else 11, value=0), 'confirmed')
                self.assertEqual(use.public()['observed']['value'], 0)

    def test_incomplete_dead_or_invalid_pet_rejected(self):
        bad = [dict(PET, status=v) for v in (1, 2, True, None)]
        bad += [dict(PET, hp=-1), dict(PET, hp=1001), dict(PET, hp=True),
                dict(PET, max_hp=0), dict(PET, max_hp=65536), dict(PET, mp=101),
                dict(PET, max_mp=-1), {k: v for k, v in PET.items() if k != 'status'}]
        for pet in bad:
            with self.subTest(pet=pet), self.assertRaises(ValueError):
                self.make(pet=pet)

    def test_invalid_source_target_barrier_and_id_rejected(self):
        cases = [dict(item=dict(item(), count=0)), dict(item=dict(item(), duration=1)),
                 dict(item=dict(item(), option=True)), dict(item=dict(item(), item=8115)),
                 dict(item={'slot': 3, 'item': 3704, 'count': 2}),
                 dict(target=dict(TARGET, slot=3)), dict(target=dict(TARGET, generation=0)),
                 dict(target=dict(TARGET, resource=True)), dict(target={'slot': 1}),
                 dict(barrier=True), dict(barrier=-1), dict(request_id=''), dict(request_id='bad id')]
        for changes in cases:
            args = dict(request_id='use', source=3, item=item(), target=TARGET, pet=PET, barrier=20)
            args.update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                PetStatItemUse(**args)

    def test_unobserved_source_change_is_not_consumption_proof(self):
        use, pocket = self.make()
        self.assertIsNone(self.source(use, pocket, sequence=21))
        self.reduce(pocket)
        self.assertIsNone(self.stat(use, pocket, sequence=22))
        self.assertFalse(use.public()['observed']['source'])
        self.assertIsNone(self.source(use, pocket, sequence=23, slot=4))
        self.assertEqual(self.source(use, pocket, sequence=24), 'confirmed')

    def test_wrong_pet_or_stat_cannot_ack_hp_or_mp(self):
        for number, index in ((3704, 10), (3705, 11)):
            use, pocket = self.make(number)
            self.reduce(pocket)
            self.source(use, pocket)
            self.assertIsNone(self.stat(use, pocket, sequence=23, target=dict(TARGET, slot=0), index=index))
            self.assertIsNone(self.stat(use, pocket, sequence=24, index=11 if index == 10 else 10))
            self.assertFalse(use.public()['observed']['stat'])
            self.assertEqual(self.stat(use, pocket, sequence=25, index=index), 'confirmed')
        use, pocket = self.make()
        with self.assertRaises(ValueError):
            self.stat(use, pocket, target=dict(TARGET, slot=3))  # character BD03 is not a pet

    def test_same_slot_replaced_generation_or_resource_is_terminal(self):
        for changed in (dict(TARGET, generation=8), dict(TARGET, resource=278)):
            use, pocket = self.make()
            self.reduce(pocket)
            self.source(use, pocket)
            self.assertEqual(self.stat(use, pocket, sequence=23, target=changed), 'unconfirmed')
            self.assertEqual(self.stat(use, pocket, sequence=24), 'unconfirmed')

    def test_rx_floor_duplicates_and_cross_channel_order(self):
        use, pocket = self.make()
        self.reduce(pocket)
        self.assertIsNone(self.source(use, pocket, sequence=20))
        self.assertIsNone(self.stat(use, pocket, sequence=19))
        self.assertEqual(use.public()['observed'], dict(source=False, stat=False, value=None))
        self.assertIsNone(self.source(use, pocket, sequence=21))
        self.assertIsNone(self.stat(use, pocket, sequence=21))
        self.assertIsNone(self.stat(use, pocket, sequence=22, target=dict(TARGET, slot=0)))
        self.assertIsNone(self.stat(use, pocket, sequence=22))
        self.assertEqual(self.stat(use, pocket, sequence=23), 'confirmed')

    def test_recovery_snapshots_never_substitute_for_either_ack(self):
        for opcode in (0x67, 0x68, 0xBC):
            for method in ('source', 'stat'):
                use, pocket = self.make()
                self.reduce(pocket)
                self.source(use, pocket)
                call = self.source if method == 'source' else self.stat
                self.assertEqual(call(use, pocket, sequence=23, opcode=opcode), 'unconfirmed')
                self.assertEqual(self.stat(use, pocket, sequence=24), 'unconfirmed')

    def test_changed_source_identity_amount_or_type_conflicts(self):
        changes = [dict(item(), item=3705), dict(item(), count=0), dict(item(), count=3),
                   dict(item(), count=1, option=1), dict(item(), count=True), None]
        for current in changes:
            use, pocket = self.make()
            pocket['3'] = current
            self.assertEqual(self.source(use, pocket), 'conflict')
            self.assertEqual(self.stat(use, pocket, sequence=23), 'conflict')
        use, pocket = self.make()
        pocket.clear()
        self.assertEqual(self.source(use, pocket), 'conflict')

    def test_changed_source_after_consumed_conflicts_before_second_ack(self):
        use, pocket = self.make()
        self.reduce(pocket)
        self.source(use, pocket)
        pocket['3'] = item()
        self.assertEqual(self.stat(use, pocket, sequence=23), 'conflict')

    def test_terminal_results_latch_and_no_force_confirmation(self):
        for status in ('unconfirmed', 'conflict'):
            use, pocket = self.make()
            self.assertEqual(use.finish(status), status)
            self.reduce(pocket)
            self.assertEqual(self.source(use, pocket), status)
            self.assertEqual(self.stat(use, pocket, sequence=23), status)
        use, pocket = self.make()
        self.stat(use, pocket)
        self.reduce(pocket)
        self.assertEqual(self.source(use, pocket), 'confirmed')
        self.assertEqual(use.finish('unconfirmed'), 'confirmed')
        with self.assertRaises(ValueError):
            use.finish('confirmed')

    def test_input_and_output_copies_no_world_mutation(self):
        source, target, pet = item(), dict(TARGET), dict(PET)
        use = PetStatItemUse('copy', 3, source, target=target, pet=pet, barrier=20)
        source['count'], target['generation'], pet['hp'] = 50, 50, 50
        public = use.public()
        public['item']['count'] = 500
        public['target']['slot'] = 0
        self.assertEqual(use.public()['item']['count'], 2)
        self.assertEqual(use.public()['target'], TARGET)
        self.assertEqual(use.public()['pet_before'], PET)
        pocket = {'3': item()}
        before = copy.deepcopy(pocket)
        self.stat(use, pocket)
        self.assertEqual(pocket, before)

    def test_invalid_fresh_input_does_not_advance_rx(self):
        for changes in (dict(index=True), dict(value=-1), dict(value=65536),
                        dict(opcode=0x99), dict(target=dict(TARGET, generation=True))):
            use, pocket = self.make()
            with self.assertRaises(ValueError):
                self.stat(use, pocket, **changes)
            self.assertIsNone(self.stat(use, pocket))
            self.reduce(pocket)
            self.assertEqual(self.source(use, pocket), 'confirmed')


if __name__ == '__main__':
    unittest.main()
