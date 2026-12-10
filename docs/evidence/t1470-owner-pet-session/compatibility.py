"""Six old session checks with the new layer present, no source mutation."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'var/t1470/tests/unit'),str(ROOT/'var/t1470/gateway'),str(ROOT/'var/t1470/dependency'),str(ROOT/'gateway'),str(ROOT/'tests/unit')]
import unittest
import standalone
from test_owner_pet_positive_session import PositiveBridge
standalone.StandaloneBridge=PositiveBridge
names=[
 'test_self_evasion_session.SelfEvasionSessionTests.test_three_real_observations_without_hp_and_single_cached_send',
 'test_self_effect_session.SelfEffectSessionTests.test_wrong_skill_alarm_and_wrong_effect_id_cannot_complete',
 'test_self_effect_session.SelfEffectSessionTests.test_complete66_recovery_is_history_not_missing_ack',
 'test_pet_heal_session.PetHealSessionTests.test_three_slots_full_and_injured_hp_authoritative_no_local_debit',
 'test_pet_heal_session.PetHealSessionTests.test_shared_cooldown_blocks_pet_and_original_skill_paths',
 'test_pet_heal_session.PetHealSessionTests.test_partial_reply_then_new_epoch_and_old_timer_zero_replay',
]
result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
raise SystemExit(0 if result.wasSuccessful() else 1)
