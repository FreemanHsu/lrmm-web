'use strict';
// Pure-memory production sender probe; no HTTP or browser.
const {setup,state,item}=require('../../tests/js/test_pet_stat_item_ui');
const s=state();s.world.inventory.pocket={0:item(4376,0)};s.world.pet_consumable_capabilities.profiles=[{profile_id:'ordinary-own-active-pet-stat-delayed-v1',item:4376,name:'药品',target:'own_active_pet',quantity:1,stat_index:11,stat:'mp',maximum_stat:'max_mp',amount:20,client_delay_ms:231}];let remaining=0;
const x=setup(s,{view:{consumableDelayRemaining:()=>remaining}});x.select();x.ui.confirm(()=>{remaining=231;return true});
console.log(JSON.stringify({callback_set_remaining:remaining,posts:x.calls.length,path:x.calls[0]?.path,expected_posts:0}));
if(x.calls.length!==0)process.exitCode=1;
