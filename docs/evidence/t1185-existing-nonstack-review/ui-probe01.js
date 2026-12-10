// Reuse the existing fake-DOM fixture only; no browser, fetch, or test suite execution.
const fs=require('node:fs'),path=require('node:path');
const root='/Users/jun/Repos/lrmm-web',out=__dirname;
const fixtureSource=fs.readFileSync(root+'/tests/js/test_shop_ui.js','utf8').split('(async()=>{')[0];
const probe=String.raw`
(async()=>{
 const historical=JSON.parse(fs.readFileSync('${ROOT}/var/t1176-prepared02/report.json','utf8')).steps.find(x=>x.step==='root_failed_current').state;
 const result=JSON.parse(fs.readFileSync('${OUT}/result.json','utf8'));
 const f=fixture(),w=world(),d={...catalog('repeat201',[{slot:7,kind:2,resource:201,base_price:2500}]),resource:33,tax_ratio:100};
 w.entities={'5:7':npc(33)};w.inventory=JSON.parse(JSON.stringify(historical.world.inventory));w.player.gold=historical.world.player.gold;
 const original=JSON.stringify(w.inventory);const p=result.profile;
 f.win.GAME_CATALOG.items[201]={name:'狩猎拳套'};
 f.ui.sync({world:w,shop_session:{...empty(),catalog:d},shop_capabilities:{33:{open:true,map:'057',name:'武器装备商人',purchase_profiles:{201:{profile_id:p.profile_id,item:p.item,max_count:p.max_count,generation:p.generation}}}}});f.select();
 const choose=()=>f.node('items').children[0].children.find(n=>n.tag==='button').onclick();
 choose();assert.ok(f.ui.choice);assert.equal(f.node('buy-quantity').disabled,true);f.node('buy-cancel').onclick();assert.equal(f.calls.length,0);
 choose();const sent=f.node('buy-confirm').onclick();assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/shop/buy');assert.equal(f.calls[0].body.expected.resource,201);assert.equal(f.calls[0].body.expected.quantity,1);assert.equal(JSON.stringify(w.inventory),original);
 f.calls[0].resolve({status:'pending'});await sent;
 const op={...result.synthetic_real_session[0].receipt,epoch:f.live.epoch,request_id:f.calls[0].body.request_id,npc_key:'5:7',catalog_slot:7,catalog_revision:d.revision};
 f.ui.event({type:'shop_operation',operation:op});assert.equal(f.ui.purchase.status,'confirmed');assert.equal(f.ui.purchaseLocked(),false);assert.equal(w.inventory.pocket['19'].option,2);assert.equal(JSON.stringify(w.inventory),original);
 const answer={status:'passed',scope:'realShopUI existing fakeDOM; historical full bag + syntheticcatalog/modelreceipt, no browser/realPOST',checks:['enhanced201 does not block normal choice','quantity1 fixed','cancelzeroPOST','one generic buyPOST','no optimistic inventory mutation','actualmodel terminal accepted','old201unchanged'],body:f.calls[0].body};
 fs.writeFileSync('${OUT}/ui-result.json',JSON.stringify(answer,null,2)+'\n');console.log(JSON.stringify(answer,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
`.replaceAll('${ROOT}',root).replaceAll('${OUT}',out);
new Function('require','__dirname',fixtureSource+probe)(require,root+'/tests/js');
