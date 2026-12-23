#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python_bin="${LRMM_PYTHON:-}"
if [ -z "$python_bin" ]; then
  if [ -x .venv/bin/python ]; then python_bin=.venv/bin/python; else python_bin=python3; fi
fi
# This exact build has repeatedly crashed in V8 baseline-frame root scanning
# across unrelated VM UI suites (T609/T995/T1217/T1257/T1794). Keep every test;
# apply the existing Sparkplug workaround once, only to this test runtime.
if [ "$(node -p 'process.platform+":"+process.arch+":"+process.versions.node')" = 'darwin:arm64:24.15.0' ]; then
  node() { command node --no-sparkplug "$@"; }
fi

# Offline only. The acceptance drivers beside the unit tests operate on
# isolated installations and must never be executed by this test entry.
if [ "${1:-}" = "--client-11" ]; then
  evidence=docs/evidence/client-phase-11
  "$python_bin" -B "$evidence/review/test_review.py"
  "$python_bin" -B "$evidence/review/test_drivers.py"
  "$python_bin" -B "$evidence/impact/boundaries/test_check_scope.py"
  "$python_bin" -B "$evidence/matrix/test_matrix.py"
  "$python_bin" -B "$evidence/matrix/matrix.py" --strict
  "$python_bin" -B "$evidence/impact/test_impact.py"
  "$python_bin" -B "$evidence/impact/impact.py" --strict >/dev/null
  "$python_bin" -B server/check.py
  # Nested suites include namespace packages that discovery can skip.
  "$python_bin" -B - <<'PYTEST'
from pathlib import Path
import unittest

tests = sorted(str(p) for p in Path("server/acceptance/client11").rglob("test_*.py"))
if not tests:
    raise SystemExit("client-11 unit tests missing")
unittest.main(module=None, argv=["unittest", *tests])
PYTEST
  node --test tests/js/test_remake_*.js tests/js/test_minimap_ui.js \
    tests/js/test_map_bgm_ui.js tests/js/test_field_audio.js server/internal/admin/ui/admin_test.js \
    server/acceptance/client11/panels/observer.test.cjs \
    server/acceptance/client11/visualchecks/observer.test.cjs
  exit 0
fi

# A small, offline cross-feature run for client integration work. Keep the
# explicit allowlist: tests/browser also contains real account drivers.
if [ "${1:-}" = "--client-7-10" ]; then
  PYTHONPATH="tests/unit${PYTHONPATH:+:$PYTHONPATH}" "$python_bin" -B -m unittest \
    test_remote_presence test_phase7_combat test_social_party test_player_trade \
    test_trade_reconciliation test_multiplayer_review \
    test_phase8_pet_vitals test_pet_target_session test_pet_synthesis_journal \
    test_fare_session test_profession_session test_quest_handoff_session \
    test_guild_invitation test_guild_transfer test_guild_store_access
  "$python_bin" -B tests/browser/test_pause_trade_read_offline.py
  node --test tests/js/test_remake_connection.js tests/js/test_live_connection.js \
    tests/js/test_minimap_ui.js tests/js/test_remote_presence.js \
    tests/js/test_social_ui.js tests/js/test_social_crowd.js tests/js/test_phase7_combat.js \
    tests/js/test_phase8_pet_vitals.js tests/js/test_phase8_skills.js \
    tests/js/test_pet_target_ui.js tests/js/test_pet_synthesis_ui.js \
    tests/js/test_fare_ui.js tests/js/test_profession_ui.js tests/js/test_quest_state_ui.js
  exit 0
fi

# Preserve original source lookups on clones of the cleaned Git history.
"$python_bin" tools/restore_history_aliases.py --install
"$python_bin" -m unittest discover -s tests/unit -v
node --test tests/js/test_battle_feedback.js
node --test tests/js/test_field_audio.js
node tests/js/test_live_connection.js
node --test tests/js/test_remake_connection.js
node tests/js/test_hard_reload_resume.js
node tests/js/test_move_ui_notification.js
node tests/js/test_character_selection_ui.js
node tests/js/test_character_creation_ui.js
node tests/js/test_character_selection_transport.js
node tests/js/test_character_selection_review.js
node tests/js/test_avatar.js
node tests/js/test_map_object_renderer.js
node tests/js/test_visible_ground.js
node tests/js/test_inventory_ui.js
node tests/js/test_stat_item_ui.js
node tests/js/test_delayed_consumable_ui.js
node tests/js/test_pet_stat_item_ui.js
node tests/js/test_delayed_pet_stat_ui.js
node tests/js/test_dye_item_ui.js
node tests/js/test_equipment_enchant_ui.js
node tests/js/test_synergy_upgrade_ui.js
node tests/js/test_inventory_transfer_ui.js
node tests/js/test_inventory_drag_ui.js
node tests/js/test_equipment_ui.js
node tests/js/test_live_event_paint_batch.js
node tests/js/test_pet_equipment_ui.js
node tests/js/test_pet_unequip_ui.js
node tests/js/test_skill_allocation_ui.js
node tests/js/test_skill_allocation_transport.js
node tests/js/test_skill_learning_ui.js
node tests/js/test_skill_learning_transport.js
node tests/js/test_self_evasion_ui.js
node tests/js/test_owner_speed_ui.js
node tests/js/test_owner_haste_ui.js
node tests/js/test_self_effect_selection.js
node tests/js/test_pet_heal_ui.js
node --test tests/js/test_owner_pet_positive_ui.js
node tests/js/test_fireball_ui.js
node tests/js/test_owner_snatcher_ui.js
node tests/js/test_owner_cleanse_ui.js
node tests/js/test_monster_stun_ui.js
node tests/js/test_target_skill_family_ui.js
node tests/js/test_owner_weaken_ui.js
node tests/js/test_owner_bind_ui.js
node tests/js/test_monster_stun_integration.js
node tests/js/test_owner_motion_ui.js
node --test tests/js/test_owner_motion_envelope.js
node tests/js/test_self_evasion_presentation.js
node tests/js/test_counter_presentation.js
node tests/js/test_skill_effect_transport.js
node tests/js/test_growth_ui.js
node tests/js/test_growth_transport.js
node tests/js/test_player_growth_ui.js
node tests/js/test_growth_hud.js
node tests/js/test_gold_ui.js
node tests/js/test_quest_state_ui.js
node tests/js/test_quest_guild_hunt.js
node tests/js/test_quest_guild_late.js
node tests/js/test_quest_action_ui.js
node tests/js/test_quest_action_transport.js
node tests/js/test_quest_handoff_ui.js
node tests/js/test_npc300_guidance_ui.js
node tests/js/test_skill_ui.js
node tests/js/test_quickbar_ui.js
node tests/js/test_quickbar_integration.js
node tests/js/test_quickbar_member_item.js
node tests/js/test_quickbar_combat_item.js
node tests/js/test_quickbar_item_dispatch.js
node tests/js/test_play_shell.js
node tests/js/test_minimap_ui.js
node --test tests/js/test_world_map_ui.js
node --test tests/js/test_map_bgm_ui.js
node tests/js/test_chat_ui.js
node tests/js/test_social_ui.js
node tests/js/test_social_crowd.js
node tests/js/test_remote_presence.js
node tests/js/test_selfheal_ui.js
node tests/js/test_selfheal_presentation.js
node tests/js/test_pet_heal_presentation.js
node tests/js/test_fireball_presentation.js
node tests/js/test_monster_stun_presentation.js
node --test tests/js/test_owner_weaken_presentation.js
node --test tests/js/test_owner_bind_presentation.js
node --test tests/js/test_owner_snatcher_presentation.js
OWNER_SPEED_ASSETS=web/owner-speed/owner-speed-assets.js node --test tests/js/test_owner_speed_presentation.js
OWNER_HASTE_ASSETS=web/owner-haste/owner-haste-assets.js node --test tests/js/test_owner_haste_presentation.js
node --test tests/js/test_owner_shield_presentation.js
node tests/js/test_pet_heal_sprite.js
node tests/js/test_npc_ui.js
node tests/js/test_fare_ui.js
node tests/js/test_profession_ui.js
node tests/js/test_storage_ui.js
node tests/js/test_storage_gold_ui.js
node tests/js/test_storage_pet_ui.js
node tests/js/test_shop_ui.js
node tests/js/test_shop_list.js
node tests/js/test_shop_sale_ui.js
node tests/js/test_pet_revive_ui.js
node tests/js/test_pet_revive_payment_ui.js
node tests/js/test_pet_revive_all_ui.js
node tests/js/test_pet_synthesis_ui.js
node tests/js/test_pet_revive_scroll_ui.js
node tests/js/test_starter_reward_transport.js
node tests/js/test_starter_reward_ui.js
node tests/js/test_npc_blocks.js
node tests/js/test_map_collision.js
node tests/js/test_core_ui.js
node tests/js/test_ordinary_pickup_ui.js
node tests/js/test_phase7_combat.js
node tests/js/test_phase8_pet_vitals.js
node tests/js/test_phase8_skills.js
node tests/js/test_pet_actor_slots.js
node tests/js/test_pet_ui.js
node tests/js/test_pet_care.js
node tests/js/test_equipment_flow.js
node tests/js/test_pet_ui_review.js
node tests/js/test_pet_recall_ui.js
node tests/js/test_pet_recall_review.js
node tests/js/test_pet_terminal_feedback.js
node tests/js/test_pet_pocket_move_ui.js
node tests/js/test_pet_pocket_drag.js
node tests/js/test_pet_summon_drag.js
node tests/js/test_pet_pocket_move_review.js
node tests/js/test_entity_resource_namespace.js
node tests/js/test_npc_marked_renderer.js
node tests/js/test_attack_members_ui.js
node tests/js/test_daily_combat_safety.js
node --test tests/js/combat_party_regression.mjs
node tests/js/test_combat_approach.js
node tests/js/test_daily_route.js
node tests/js/test_daily_practice_route.js
node tests/js/test_daily_walk.js
node tests/js/test_daily_gate_wait.js
node tests/js/test_daily_collision_replan.js
node tests/js/test_movement_unknown.js
node tests/js/test_ground_reentry.js
node tests/js/test_daily_drop_sale.js
node tests/js/test_pet_growth_ui.js
node tests/js/test_owner_pet_presentation.js
node tests/js/test_owner_move_transport.js
node tests/js/test_member_selection_ui.js
node tests/js/test_member_marquee.js
node tests/js/test_member_groups.js
node tests/js/test_subset_move_plan.js
node tests/js/test_subset_move_transport.js
node tests/js/test_subset_move_progress.js
node tests/js/test_selected_member_movement.js
node tests/js/test_member_selection_attack.js
node tests/js/test_party_navigation.js
node tests/js/test_owner_pet_review_regressions.js
if [ -f web/core-icons/core-icons.json ]; then
 LRMM_CORE_ICON_ASSETS=web/core-icons node tests/js/test_core_icons.js
else
 echo 'Generated core icons unavailable: skipped source-pixel renderer checks; build core icons to run them.'
fi
node tests/js/test_effects.js
node tests/js/test_catchup.js
if [ -f web/world.json ]; then
 for test_file in tests/js/test_navigation.js tests/js/test_native_behavior.js tests/js/test_multimap.js tests/js/test_runtime_calibration.js; do node "$test_file"; done
else
 echo 'Generated assets unavailable: skipped map/trajectory checks; import or build assets to run them.'
fi

node tests/js/hero-revival-ui.test.js

node tests/js/low-fireball-presentation.test.js

node tests/js/test_area_stun_ui.js

node tests/js/test_area_art.js
node tests/js/area-stun-presentation.test.js
node tests/js/area-heal-presentation.test.js
node tests/js/area-damage-presentation.test.js

node tests/js/test_area_heal_ui.js
node tests/js/test_forest_attached_effect.js

node tests/js/test_area_damage_ui.js
node tests/js/test_return_scroll_ui.js
node tests/js/test_pet_target_ui.js
node tests/js/test_pet_positive_ui.js
node tests/js/test_pet_positive_self_ui.js
node tests/js/test_pet_positive_other_ui.js
node tests/js/test_pet_target_quickbar.js
node tests/js/test_pet_positive_quickbar.js
node tests/js/test_pet_target_drag.js
node tests/js/test_pet_debuff_ui.js
node tests/js/test_pet_target_presentation.js
node tests/js/test_pet_family_presentation.js
node tests/js/test_pet_positive_presentation.js

if [ -f web/pet543/pet543-assets.js ]; then
  node tests/js/test_pet543_renderer.js web/pet543/pet543-assets.js
else
  node tests/js/test_pet543_renderer.js
  echo "SKIP pet543 original pixel comparisons: generated cache unavailable"
fi
