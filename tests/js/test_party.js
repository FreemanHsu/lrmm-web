'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const fs=require('node:fs'),vm=require('node:vm');
const source=['src/ui/battle-hud','src/social/party'].map(file=>fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8')).join('\n');
class Node{
 constructor(doc,tag){
  this.ownerDocument=doc;this.tag=tag;this.textContent=this.value='';
  this.children=[];this.dataset={};this.attrs={};this.classList={toggle(){}};
  this.style={getPropertyValue:k=>this.style[k],setProperty:(k,v)=>this.style[k]=v};
 }
 set innerHTML(_){throw Error('untrusted HTML')}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(key,value){this.attrs[key]=value}
 all(){return [this,...this.children.flatMap(c=>c.all())]}
 contains(node){return this.all().includes(node)}
 querySelectorAll(tag){return this.all().filter(n=>n.tag===tag)}
 focus(){this.ownerDocument.activeElement=this}
 click(){if(!this.disabled)return this.onclick()}
}
const member=(id,extra={})=>({id,name:'成员'+id,map:'057',cell:[32,51],level:7,hp:51,max_hp:60,mp:8,max_mp:12,online:true,...extra});
const invite={id:'i1',group:'g1',from:'1',from_name:'队长',target:'2',target_name:'新手',expires:Date.now()+60000};
const idle={self:'2',id:'',version:0,leader:'',mode:'',incoming:[],outgoing:[],members:[]};
const lead={...idle,id:'g1',version:3,leader:'1',self:'1',mode:'round',members:[member('1'),member('2')]};
function fixture(initial=lead,extra={}){
 const document={createElement:tag=>new Node(document,tag)},node=document.createElement('div');
 const calls=[],context={document,confirm:()=>true};
 vm.runInNewContext(source,context);
 const ui=context.RemakeParty(node,body=>new Promise((resolve,reject)=>calls.push({body:{...body},resolve,reject})));
 const show=(party,data={})=>ui.show(party?{party,maps:[{map:'057',label:'起点'}],...data}:null);
 const get=id=>node.all().find(n=>n.id===id);
 const actions=action=>node.all().filter(n=>n.dataset.action===action);
 const act=(action,target)=>actions(action).find(n=>n.dataset.target===target);
 const text=()=>node.all().map(n=>n.textContent).join(' ');
 show(initial,extra);get('party-toggle').click();
 return {node,context,calls,get,show,actions,act,text};
}
test('create and invite decisions use only current invitation key, never replay, expire safely',async()=>{
 const f=fixture({...idle,incoming:[invite]});
 assert.match(f.text(),/队长 邀请你组队/);
 for(const action of ['accept','reject','create']){
  const btn=f.act(action),p=btn.click();btn.click();
  assert.equal(f.calls.length,1);
  const op=f.calls.pop();
  assert.deepEqual(op.body,{action,target:'',key:action==='create'?'':'i1',mode:'',party_version:0});
  op.resolve();await p;
 }
 const stale=f.act('accept');
 f.show({...idle,incoming:[{...invite,id:'i2',expires:Date.now()-1}]});
 stale.click();f.act('accept').click();
 assert.equal(f.calls.length,0);assert.ok(f.act('accept').disabled);
});
test('invitations deduplicate friends, pending and nearby, support exact name, and enforce six seats',async()=>{
 const data={friends:[member('3'),member('4',{online:false}),member('5')],nearby:[member('2'),member('3')]};
 const f=fixture({...lead,outgoing:[{...invite,target:'5'}]},data);
 assert.deepEqual(f.actions('invite').map(n=>n.dataset.target),[undefined,'3']);
 const cancel=f.act('cancel').click();assert.equal(f.calls[0].body.key,'i1');assert.equal(f.calls[0].body.party_version,0);
 f.calls[0].resolve();await cancel;
 const send=f.act('invite','3').click();
 assert.deepEqual(f.calls[1].body,{action:'invite',target:'3',key:'g1',mode:'',party_version:3});
 f.calls[1].resolve();await send;
 const name=f.get('party-name');name.value=' 山川 ';name.oninput();
 const q=f.get('party-invite').click();assert.equal(f.calls[2].body.target_name,'山川');
 f.calls[2].reject(Error('仅可邀请同图玩家或好友'));await q;
 assert.match(f.text(),/仅可邀请/);assert.equal(name.value,' 山川 ');
 f.show({...lead,version:4,members:['1','2','3','4','5','6'].map(id=>member(id))},data);
 assert.equal(f.actions('invite').length,0);assert.match(f.text(),/已满/);
});
test('shared HUD shows authorized coordinates and current vitals, clears both on disconnect or logout',()=>{
 const f=fixture();
 assert.match(f.text(),/起点 057 \(32, 51\)/);assert.match(f.text(),/HP 51 \/ 60/);assert.match(f.text(),/MP 8 \/ 12/);
 const original=f.act('remove','2');
 f.show({...lead,members:[member('1'),member('2',{hp:4,map:'089',cell:[17,66]})]});
 assert.equal(original,f.act('remove','2'));assert.match(f.text(),/HP 4 \/ 60/);assert.match(f.text(),/089 \(17, 66\)/);
 f.show({...lead,version:4,members:[member('1'),member('2',{online:false,until:Date.now()+120000,map:'089',cell:[17,66]})]});
 assert.doesNotMatch(f.text(),/089|17, 66/);assert.match(f.text(),/席位保留/);
 assert.equal(f.act('transfer','2'),undefined);assert.ok(f.act('remove','2'));
 f.show(null);assert.equal(f.node.hidden,true);assert.doesNotMatch(f.text(),/队长|成员|057/);
});
test('leader controls require current roster, mode and confirmation, stale commands cannot change the new UI',async()=>{
 const f=fixture();
 assert.ok(f.actions('mode').find(n=>n.dataset.mode==='round').disabled);
 const p=f.actions('mode').find(n=>n.dataset.mode==='random').click();
 assert.deepEqual(f.calls[0].body,{action:'mode',key:'g1',party_version:3,target:'',mode:'random'});
 f.calls[0].resolve();await p;
 f.context.confirm=()=>false;f.act('remove','2').click();assert.equal(f.calls.length,1);
 f.context.confirm=()=>true;
 const old=f.act('remove','2'),q=f.act('transfer','2').click();
 assert.equal(f.calls[1].body.target,'2');
 f.show({...lead,version:4,leader:'2',mode:'random'});
 f.calls[1].resolve();await q;old.click();
 f.show(lead);assert.equal(f.calls.length,2);
 for(const kind of ['mode','transfer','remove','invite'])assert.equal(f.actions(kind).length,0);
 const leave=f.act('leave').click();assert.equal(f.calls[2].body.party_version,4);
 f.show(null);f.show(idle);f.calls[2].reject(Error('旧会话'));await leave;
 assert.equal(f.get('party-status').textContent,'');assert.ok(f.get('party-panel').hidden);
});
test('invalid projection and role changes fail closed',()=>{
 const f=fixture();
 f.show({...lead,self:'99'});assert.ok(f.node.hidden);assert.doesNotMatch(f.text(),/成员/);
 f.show({...idle,members:[member('3')]});assert.ok(f.node.hidden);
 f.show({...idle,incoming:[{...invite,from_name:'<script>文字</script>'}]});
 assert.match(f.text(),/<script>文字<\/script>/);
 f.show({...idle,self:'3'});assert.doesNotMatch(f.text(),/文字/);
});
