set -eu
cd /Users/jun/Repos/lrmm-web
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
