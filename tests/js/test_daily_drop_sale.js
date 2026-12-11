'use strict';
// Real sale UI, synthetic DOM/transport. No game connection.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.dataset={};this.style={};this.classList={toggle(){}}}replaceChildren(...x){this.children=x}append(...x){this.children.push(...x)}setAttribute(){}set innerHTML(_){throw Error('Unsafe HTML')}}
const item=id=>({slot:3,item:id,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
function setup(id=5917){
 const nodes=new Map(),calls=[];let uuid=0,refreshes=0;
 const $=id=>{if(!nodes.has(id))nodes.set(id,new Element);return nodes.get(id)};
 const w={GAME_CATALOG:{items:{5917:{name:'银铃手套'}}}};
 const live={ready:true,epoch:3,generation:1,pending:new Set,
  post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),
  refresh:()=>{refreshes++;return Promise.resolve()}};
 const context=vm.createContext({window:w,document:{getElementById:$,createElement:()=>new Element},crypto:{randomUUID:()=>`daily-${++uuid}`},Option:function(text,value){const n=new Element;n.textContent=text;n.value=value;return n}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/shop-sale-ui.js','utf8'),context);
 const prices={5904:550,5905:550,5906:550,5907:550,5908:825,5909:825,5910:825,5917:2750};
 const offer={request_id:'service',npc:3,resource:90,revision:1,mode:1,sell_type:2,sell_ratio:50,
  quotes:Object.entries(prices).map(([item,base_price])=>({item:Number(item),quantity:1,base_price,sell_ratio:50,revenue:Math.floor(base_price/2)}))};
 const state={epoch:3,world:{map:'057',entities:{'5:3':{key:'5:3',kind:5,id:3,resource:90,cell:[100,100]}},player:{entity_id:1,hp:16,max_hp:16,gold:1000},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{},inventory:{pocket:{3:item(id)},equipment:{}},drops:{},pickup_pending:{},combat:{target:null}},shop_sale_session:{pending:null,offer,uncertain:false},shop_sale_operations:[]};
 const ui=w.shopSaleUI=new w.ShopSaleUI({live,$});ui.sync(state);
 return {ui,calls,state,live,node:k=>$('shop-sale-'+k),choose(){ $('shop-sale-source').value='3';ui.choose()},get refreshes(){return refreshes}};
}
const receipt=(b,status='confirmed')=>({kind:'shop_sell_one',request_id:b.request_id,epoch:b.epoch,item_slot:3,item:5917,quantity:1,item_count_before:1,offer:{npc:3,mode:1,sell_type:2,sell_ratio:50},base_price:2750,revenue:1375,gold_before:1000,expected_gold_after:2375,npc_key:'5:3',npc_resource:90,service_request_id:b.service_request_id,service_revision:b.revision,inventory_observed:true,gold_received:status==='confirmed',status});
(async()=>{
 const x=setup();assert.equal(x.ui.flow.offer.quotes.length,8);x.choose();assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/1375 GP/);
 x.ui.cancel();assert.equal(x.calls.length,0);x.choose();const p=x.ui.confirm(),r=x.calls[0];
 assert.equal(r.body.expected_item.item,5917);assert.equal(r.body.expected_quote.base_price,2750);
 x.ui.event({type:'shop_sale_operation',epoch:3,operation:receipt(r.body)});r.resolve({});await p;
 assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.calls.length,1);assert.equal(x.ui.world.inventory.pocket[3].item,5917);
 const historical=setup();historical.state.shop_sale_operation={...receipt(r.body,'unconfirmed'),epoch:2,prior_session:true};historical.ui.sync(historical.state);assert.equal(historical.ui.previousOperation.item,5917);assert.equal(historical.ui.busy,false);
 console.log('PASS5917 eight quotes, normal submit, server receipt and historical unknown');
 for(const id of [357,5911,5912,5913,5914,5915,5916,5918]){const y=setup(id);y.choose();await y.ui.confirm();assert.equal(y.calls.length,0)}
 for(const field of ['option','option_level','duration','synergy','synergy_level','count']){const y=setup();y.ui.world.inventory.pocket[3][field]=field==='count'?2:1;y.choose();await y.ui.confirm();assert.equal(y.calls.length,0)}
 const drift=setup();drift.choose();drift.ui.flow.offer.quotes.find(q=>q.item===5917).base_price++;await drift.ui.confirm();assert.equal(drift.calls.length,0);
 console.log('PASS unknown IDs, appended attributes, count and quote drift stay blocked');
 const y=setup();y.choose();const q=y.ui.confirm(),a=y.calls[0];a.reject(Error('unknown transport'));await q;assert.equal(y.refreshes,1);await y.ui.confirm();assert.equal(y.calls.length,1);assert.equal(y.ui.busy,true);
 const z=setup();z.choose();const wait=z.ui.confirm(),b=z.calls[0];z.ui.event({type:'shop_sale_operation',epoch:3,operation:receipt(b.body,'unconfirmed')});b.resolve({});await wait;await z.ui.confirm();assert.equal(z.calls.length,1);assert.equal(z.ui.operation.status,'unconfirmed');
 console.log('PASS transport unknown and source-only unconfirmed never resend');
})().catch(e=>{console.error(e);process.exitCode=1});
