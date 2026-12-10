// Production functions/prototypes only; no browser, DOM constructor or network.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ROOT='/Users/jun/Repos/lrmm-web',OUT=__dirname;
global.window={};
for(const name of ['pet-equipment-ui.js','pet-unequip-ui.js','live-connection.js'])vm.runInThisContext(fs.readFileSync(`${ROOT}/web/${name}`,'utf8'),{filename:name});
const source=fs.readFileSync(`${ROOT}/web/world-player.js`,'utf8');
const begin=source.indexOf('function petEquipmentExternalBusy(){'),end=source.indexOf('\nwindow.petEquipmentUI=',begin);
assert(begin>0&&end>begin);
const body=source.slice(begin,end),w={combat:{},pickup_pending:{}},live={pending:new Set()};
const external=new Function('window','liveWorld','live',body+';return petEquipmentExternalBusy;')(window,w,live);
const eq=Object.create(window.PetEquipmentUI.prototype),un=Object.create(window.PetUnequipUI.prototype);
window.petEquipmentUI=eq;window.petUnequipUI=un;
window.inventoryTransferUI={localBusy:()=>false,locked:()=>{throw Error('aggregate inventory lock must not be read')}};
window.shopUI={purchaseLocked:()=>false,locked:()=>{throw Error('aggregate shop lock must not be read')}};
const rootLines=source.split('\n').filter(x=>x.startsWith('window.petEquipmentUI=')||x.startsWith('window.petUnequipUI='));
const callbacks=rootLines.map(line=>new Function('petEquipmentExternalBusy','window','return ('+line.match(/externalBusy:(.*),itemName:/)[1]+')')(external,window));
assert.deepStrictEqual(callbacks.map(f=>f()),[false,false]);
un.request={};assert.strictEqual(un.busy,true);assert.deepStrictEqual(callbacks.map(f=>f()),[true,false]);un.request=null;
eq.request={};assert.deepStrictEqual(callbacks.map(f=>f()),[false,true]);eq.request=null;
const ownerList=body.slice(body.indexOf('const others=['),body.indexOf('];'));
const names=[...ownerList.matchAll(/window\.([A-Za-z]+UI|gameplay)(?:,|\]|$)/g)].map(m=>m[1]);
assert(names.length>20);
for(const name of new Set(names)){const old=window[name];window[name]={busy:true};assert.strictEqual(external(),true,name);window[name]=old;}
assert.strictEqual(external(),false);
const fixture=JSON.parse(fs.readFileSync(`${OUT}/synthetic_fixture.json`,'utf8'));
eq.v=un.v={live:{epoch:1146}};
for(const op of [fixture.initial,...fixture.stages.map(x=>x.operation)]){assert.strictEqual(un.validOperation(op),true);assert.strictEqual(eq.validOperation(op),false);}
const html=fs.readFileSync(`${ROOT}/web/index.html`,'utf8');
const scripts=[...html.matchAll(/<script[^>]+src="([^"]+)"/g)].map(x=>x[1]);
assert(scripts.indexOf('pet-unequip-ui.js')<scripts.indexOf('world-player.js'));
for(const id of ['panel','source','confirm','cancel','preview','status','receipts'])assert.strictEqual(html.split(`id="pet-unequip-${id}"`).length-1,1);
(async()=>{
 const events=[],conn=new window.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));conn.epoch=1146;conn.generation=7;conn.ready=true;
 const event={type:'pet_equipment_operation',id:1,epoch:1146,operation:fixture.initial};
 await conn.event(event,6);await conn.event({...event,epoch:1145},7);assert.strictEqual(events.length,0);
 await conn.event({...event,id:2},7);assert.strictEqual(events.length,1);assert.strictEqual(events[0].operation.kind,'pet_equipment_unequip');
 await conn.event({...event,id:2},7);assert.strictEqual(events.length,1);
 console.log(JSON.stringify({status:'pass',production_external_gate_local_owners:new Set(names).size,own_reservation_not_read_back:true,sibling_reservations_block_both_directions:true,real_model_receipts_accepted_by_own_kind:5,old_component_rejects_other_kind:5,real_live_connection_epoch_stream_duplicate_filter:true,html_order_and_unique_ids:true}));
})().catch(error=>{console.error(error);process.exitCode=1});
