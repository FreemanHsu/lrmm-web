import sys, unittest, copy
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tests/unit'),str(root/'gateway')]
from test_equipment_enchant_session import EquipmentEnchantSessionTests
class ReviewRandomSession(EquipmentEnchantSessionTests):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.material['item']=311
        self.obj['expected_material']=copy.deepcopy(self.material)
        self.b.world['inventory']['pocket']['18']=copy.deepcopy(self.material)
names=[
 'test_rx_floor_rejects_all_three_evidence_sources',
 'test_refusal_without_changes_rejected_with_either_change_conflicts',
 'test_late_c4_and_85_cannot_rewrite_any_terminal_receipt',
 'test_replaced_owner_cannot_receive_old_evidence_or_unknown_c4_recovery',
 'test_full_68_cannot_supply_missing_ack_or_slots',
 'test_disconnect_history_new_entry_cannot_replay_or_backfill',
 'test_write_guard_rechecks_both_sources_death_and_all_owner_coordinates',
 'test_prewrite_packets_project_authority_without_receipts',
]
r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(ReviewRandomSession(n) for n in names))
raise SystemExit(not r.wasSuccessful())
