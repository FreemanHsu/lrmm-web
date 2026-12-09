from pathlib import Path
import difflib
root=Path('/Users/jun/.codex/worktrees/t1096/lrmm-web');out=Path('/private/tmp/t1099-shortcut-review');c=out/'candidate'
files=['web/pet-stat-item-ui.js','tests/js/test_quickbar_item_dispatch.js']
s=(root/files[0]).read_text();needle='||!equal(this.preview.expected_pet,token.expected_pet,PET))'
assert s.count(needle)==1;s=s.replace(needle,'||!equal(this.preview.expected_pet,token.expected_pet,PET)||this.delayRemaining(token.profile)!==0)')
(c/'web').mkdir(parents=True,exist_ok=True);(c/files[0]).write_text(s)
s=(root/files[1]).read_text();needle=" console.log('Quickbar dispatch:"
addition=""" // Exercise the production delayed senders after the final external callback.
 for(const changed of [231,null]){
  const x=owner();let remaining=0;
  x.u.world.inventory.pocket[0].item=4376;x.u.inventorySelection.expected.item=4376;
  Object.assign(x.u.world.consumable_capabilities.profiles[0],{item:4376,profile_id:'ordinary-character-stat-delayed-v1',amount:20,client_delay_ms:231});
  x.u.consumableDelayRemaining=()=>remaining;
  await assert.rejects(x.u.useStat(()=>{remaining=changed;return true}));assert.equal(x.posts.length,0);
 }
 for(const changed of [231,null,'missing','throws',0]){
  const state=pet.state();state.world.inventory.pocket={0:pet.item(4376,0)};
  state.world.pet_consumable_capabilities.profiles=[{profile_id:'ordinary-own-active-pet-stat-delayed-v1',item:4376,name:'MP药',target:'own_active_pet',quantity:1,stat_index:11,stat:'mp',maximum_stat:'max_mp',amount:20,client_delay_ms:231}];
  let remaining=0;
  const x=pet.setup(state,{runtime:{setTimeout:()=>1,clearTimeout(){}},view:{consumableDelayRemaining:()=>remaining}});
  x.select();const done=x.ui.confirm(()=>{
   if(changed==='missing')delete x.view.consumableDelayRemaining;
   else if(changed==='throws')x.view.consumableDelayRemaining=()=>{throw Error('unknown shared delay')};
   else remaining=changed;
   return true;
  });
  if(changed===0){assert.equal(x.calls.length,1);x.calls[0].resolve({status:'pending'});assert.equal(await done,true)}
  else{
   assert.equal(await done,false);assert.equal(x.calls.length,0);assert.equal(x.ui.flight,null);assert.equal(x.ui.operation,null);
   // Becoming available only repaints; a new explicit confirmation is required.
   x.view.consumableDelayRemaining=()=>0;x.ui.paint();await Promise.resolve();assert.equal(x.calls.length,0);
   const next=x.ui.confirm(()=>true);assert.equal(x.calls.length,1);x.calls[0].resolve({status:'pending'});await next;
  }
 }
 console.log('Delayed final callback: 2 owner and 5 pet cases passed with production classes; no expiry dispatch');
"""
assert s.count(needle)==1;s=s.replace(needle,addition+needle)
(c/'tests/js').mkdir(parents=True,exist_ok=True);(c/files[1]).write_text(s)
patch=''.join(''.join(difflib.unified_diff((root/p).read_text().splitlines(True),(c/p).read_text().splitlines(True),fromfile='a/'+p,tofile='b/'+p)) for p in files)
(out/'t1099-pet-final-delay-guard.patch').write_text(patch)
