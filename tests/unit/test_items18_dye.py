"""Offline negative controls for the S18C pixel and ledger comparisons."""
from copy import deepcopy
import unittest

from tests.e2e.items.dye import closest, masks, matches, verify_ledger


class DyeWitness(unittest.TestCase):
    def test_reject_a_wrong_tint_plain_weapon_or_changed_body(self):
        target = [0xff002211, 0xff557799, 0xff0000ff, 0]
        tint = [0xff00ffff, *target[1:]]
        unarmed = [*target[:2], 0, 0xff112233]
        choices = {(2, 7): masks(target, tint, unarmed)}
        actual = [*target[:3], 0xff121212]
        self.assertTrue(matches(closest(actual, choices)))
        for wrong in [tint, unarmed, [target[0], 0, *target[2:]]]:
            self.assertFalse(matches(closest(wrong, choices)))

    def test_one_paid_bottle_one_removal_one_receipt_and_persisted_head(self):
        uses = [dict(id='dye', kind=807, version=3, slot=1)]
        item = dict(place='bag', kind=807, slot=1, qty=1)
        row = dict(wallet='900', head=23017, cell=[94, 110], map='057', entry_layer=254,
                   gp=[dict(delta=-100, version=2, reason='buy')], operations=[[3, 'ok']], state={'bag': []},
                   items=[dict(item_id='dye', version=2, prior=None, current_state=item),
                          dict(item_id='dye', version=3, prior=item, current_state=None)])
        verify_ledger(row, uses, 1, 900)
        for change in (lambda r: r.update(head=10719), lambda r: r.update(entry_layer=253),
                       lambda r: r['items'][1].update(current_state=item),
                       lambda r: r['gp'][0].update(version=1),
                       lambda r: r['gp'][0].update(reason='other'),
                       lambda r: r['gp'].append(dict(version=3, delta=-100)),
                       lambda r: r['operations'].append([3, 'duplicate'])):
            broken = deepcopy(row)
            change(broken)
            with self.assertRaises(AssertionError):
                verify_ledger(broken, uses, 1, 900)
