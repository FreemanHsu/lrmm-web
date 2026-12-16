'use strict';
const assert=require('node:assert/strict');
module.exports=function(test,setup,state){
test('full owner id is local to the preview, target remains ten-bit',async()=>{
 for(const id of [0,1023,1024,8191]){
  const s=state();s.world.player.entity_id=id;
  const x=setup(s);assert.equal(x.ui.select(),true,'owner '+id);
  s.world.player.entity_id=id^1024;
  await x.ui.confirm();assert.equal(x.calls.length,0);
  x.ui.sync(s);assert.equal(x.ui.select(),true);
  const done=x.ui.confirm(),r=x.calls[0];
  assert.equal(r.body.target.key,'4:17');assert.equal('entity_id' in r.body,false);
  r.resolve({});await done;
 }
 for(const id of [-1,8192,true,'1024',1.5]){
  const s=state();s.world.player.entity_id=id;
  const x=setup(s);assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);
 }
 const s=state();s.world.player.entity_id=8191;
 const x=setup(s),m=s.world.entities['4:17'];
 Object.assign(m,{key:'4:1024',id:1024});s.world.entities[m.key]=m;
 assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);
});
};
