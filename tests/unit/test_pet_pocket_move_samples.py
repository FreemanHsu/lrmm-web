"""Historical received starter records: eligibility only, no fake server ACK.

The source report is pinned in the fixture. Rehydrated local generations and
epoch are test versions, not the original live entry or permanent identities.
"""
import _paths
import json
import unittest

from pet_lifecycle import PetLifecycle
from pet_pocket_move import PetPocketMove


class StarterPocketProfileTests(unittest.TestCase):
    def test_actual_starter_records_can_prepare_without_asset_mutation(self):
        source = _paths.ROOT / 'tests/fixtures/t287-pet-pocket-move/starter-records.json'
        data = json.loads(source.read_text())
        life = PetLifecycle(1)
        for slot, raw in enumerate(data['records']):
            body = bytes.fromhex(raw)
            self.assertEqual(len(body), 120)
            self.assertEqual(body[:2], bytes((1, slot)))
            life.apply(b'\x67'+body, 1, slot+1)
        before = life.snapshot()
        self.assertEqual(len(before['records']), 6)
        self.assertEqual([r['projection']['view']['resource'] for r in before['records'].values()],
                         [208, 208, 208, 341, 327, 278])
        for slot in range(6):
            view = before['records'][f'1:{slot}']['projection']['view']
            self.assertEqual((view['variant'], view['equipment_slots']), (1, 0))
            intent = PetPocketMove(f'profile{slot}', slot, 19, life)
            self.assertEqual(intent.payload, bytes((0x83, 1, slot, 19)))
        self.assertEqual(PetPocketMove('swap-profile', 0, 3, life).payload, b'\x83\x01\x00\x03')
        self.assertEqual(life.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
