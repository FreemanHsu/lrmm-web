#!/bin/sh
# Offline synthetic checks; exact scripts/test.sh suffix, preserving all branches.
set -eux
cd /Users/jun/Repos/lrmm-web
node tests/js/test_pet_synthesis_ui.js
node tests/js/test_pet_revive_scroll_ui.js
node tests/js/test_starter_reward_transport.js
node tests/js/test_starter_reward_ui.js
node tests/js/test_npc_blocks.js
node tests/js/test_map_collision.js
node tests/js/test_core_ui.js
node tests/js/test_ordinary_pickup_ui.js
node tests/js/test_pet_actor_slots.js
node tests/js/test_pet_ui.js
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
node tests/js/test_combat_approach.js
node tests/js/test_daily_route.js
node tests/js/test_daily_walk.js
node tests/js/test_movement_unknown.js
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
