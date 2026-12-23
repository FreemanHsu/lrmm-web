'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/src/social/guild.js','utf8');
class Node{
 constructor(ownerDocument,tag){
  Object.assign(this,{ownerDocument,tag,children:[],dataset:{},attrs:{},value:'',textContent:''});
 }
 set innerHTML(_){throw Error('unsafe HTML')}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this.attrs[k]=v}
 all(){return [this,...this.children.flatMap(n=>n.all())]}
 querySelectorAll(tag){return this.all().filter(n=>n.tag===tag)}
 contains(n){return this.all().includes(n)}
 focus(){this.ownerDocument.activeElement=this}
 click(){if(!this.disabled)return this.onclick()}
 input(value){this.value=value;this.oninput()}
 check(value){this.checked=value;this.onchange()}
}
const card=id=>({id,name:'公会'+id,intro:'一起冒险',count:5});
const person=id=>({id,name:'玩家'+id});
function lobby(self='1'){
 return {self,current:'',guild:null,directory:['a','b','c'].map(card),applications:[card('b')],invitations:[card('c')]};
}
function member(self='1',extra={}){
 const members=['leader','deputy','member','deputy'].map((role,i)=>({...person(String(i+1)),role,online:i!==2}));
 return {self,current:'a',guild:{...card('a'),version:3,notice:'周末集合',members,applicants:[person('5')],invited:[person('6')],...extra}};
}
function fixture(initial=lobby()){
 const doc={createElement:tag=>new Node(doc,tag)},node=doc.createElement('div');
 const calls=[],dialogs=[],context={confirm:q=>{dialogs.push(q);return true}};
 vm.runInNewContext(source,context);
 const ui=context.RemakeGuild(node,body=>new Promise((resolve,reject)=>calls.push({body:{...body},resolve,reject})));
 const show=(v,extra={})=>ui.show(v&&{guild_view:v,world:{player:{id:v.self}},nearby:[person('7'),person('1')],friends:[person('7'),person('6')],...extra});
 const get=k=>node.all().find(n=>n.id==='guild-'+k);
 const click=k=>get(k).click();
 const buttons=action=>node.querySelectorAll('button').filter(b=>b.dataset.action===action);
 const cmd=(action,target)=>buttons(action).find(b=>b.dataset.target===target);
 const text=()=>node.all().map(n=>n.textContent).join(' ');
 const check=async(action,fields={},guild=true)=>{
  const before=calls.length;
  const task=cmd(action,fields.target).click();assert.equal(calls.length,before+1);
  const op=calls.at(-1);
  assert.deepEqual(op.body,{action,...(guild?{key:'a',guild_version:3}:{}),...fields});op.resolve();await task;
 };
 show(initial);click('toggle');
 return {node,calls,dialogs,context,show,get,click,buttons,cmd,text,check};
}
test('directory actions bind only public guild IDs, create validates code points and does not retry',async()=>{
 const f=fixture();
 assert.equal(f.buttons('apply').length,1);
 for(const [action,key] of [['accept','c'],['decline','c'],['withdraw','b'],['apply','a']])await f.check(action,{key},false);
 for(const value of ['','大','山'.repeat(13),'大\t山']){f.get('title').input(value);assert.ok(f.get('create').disabled)}
 f.get('title').input(' 星海 ');f.get('intro').input('星'.repeat(121));assert.ok(f.get('create').disabled);
 const text='🌟'.repeat(120);f.get('intro').input(text);
 const p=f.click('create');f.click('create');assert.equal(f.calls.length,5);
 assert.deepEqual(f.calls.at(-1).body,{action:'create',title:'星海',text});
 f.calls.at(-1).reject(Error('公会名称已存在'));await p;assert.match(f.text(),/名称已存在/);
 assert.equal(f.get('intro').value,text);
 f.show(member());assert.equal(f.get('create'),undefined);assert.match(f.text(),/周末集合/);
});
test('leader can update content, resolve requests, invite by exact name, and change ranks',async()=>{
 const f=fixture(member());
 const ids=f.node.all().map(n=>n.id).filter(Boolean);
 assert.equal(ids.length,new Set(ids).size);
 assert.equal(f.get('body').dataset.version,'3');
 assert.equal(f.get('leave'),undefined);assert.ok(f.get('notice').value);
 assert.ok(f.get('invite').disabled);f.get('name').input(' 小明 ');await f.check('invite',{target_name:'小明'});
 assert.equal(f.get('name').value,'');assert.equal(f.buttons('invite').length,2);
 for(const [action,target] of [['invite','7'],['revoke','6'],['approve','5'],['reject','5'],['promote','3'],['demote','2'],['transfer','2'],['kick','3']]){
  await f.check(action,{target});
 }
 for(const action of ['intro','notice']){
  assert.ok(f.cmd(action).disabled);f.get(action).input('改'.repeat(121));assert.ok(f.cmd(action).disabled);
  f.get(action).input('新的内容');await f.check(action,{text:'新的内容'});
 }
 assert.equal(f.dialogs.length,2);
});
test('deputies have limited permissions, ordinary members cannot see private applications',async()=>{
 const f=fixture(member('2'));
 for(const action of ['promote','demote','transfer','disband','intro'])assert.equal(f.buttons(action).length,0);
 for(const target of ['1','2','4'])assert.equal(f.cmd('kick',target),undefined);
 await f.check('kick',{target:'3'});await f.check('approve',{target:'5'});
 f.get('notice').input('最新公告');await f.check('notice',{text:'最新公告'});
 const ordinary=fixture(member('3'));
 assert.doesNotMatch(ordinary.text(),/玩家5|玩家6|玩家7/);
 assert.deepEqual(ordinary.node.querySelectorAll('button').map(n=>n.dataset.action).filter(Boolean),['leave']);
 ordinary.context.confirm=()=>false;ordinary.click('leave');assert.equal(ordinary.calls.length,0);
 ordinary.context.confirm=()=>true;await ordinary.check('leave');
});
test('disband requires live second confirmation and cannot survive stale menus or leadership transfer',async()=>{
 const f=fixture(member());
 f.click('disband-confirm');assert.equal(f.calls.length,0);
 f.click('disband');assert.equal(f.get('review').hidden,false);f.click('disband-cancel');
 f.click('disband-confirm');assert.equal(f.calls.length,0);
 f.click('disband');f.click('close');f.click('toggle');assert.ok(f.get('review').hidden);
 f.click('disband');const previous=f.get('disband-confirm');
 f.show(member('1',{version:4}));previous.click();assert.equal(f.calls.length,0);assert.ok(f.get('review').hidden);
 f.show(member('1',{version:3}));f.click('disband');const task=f.click('disband-confirm');
 assert.deepEqual(f.calls[0].body,{action:'disband',key:'a',guild_version:4});
 f.calls[0].resolve();await task;
 const old=f.cmd('kick','3'),next=member('1',{version:5});
 next.guild.members[0].role='member';next.guild.members[1].role='leader';
 f.show(next);old.click();assert.equal(f.calls.length,1);assert.equal(f.get('disband'),undefined);
});
test('late reads and writes, identity switches, and malformed member lists cannot expose private data',async()=>{
 const f=fixture(member());
 const task=f.cmd('approve','5').click();
 f.show(lobby());f.show(member());assert.equal(f.get('notice'),undefined);
 f.calls[0].reject(Error('过期回复'));await task;assert.doesNotMatch(f.text(),/周末集合|过期回复/);
 f.show(member('1',{version:6,notice:'<img onerror=alert(1)>'}));assert.match(f.text(),/<img onerror/);
 f.get('name').input('旧草稿');f.show(member('2'));assert.equal(f.get('name').value,'');assert.ok(f.get('panel').hidden);
 f.show(member('2'),{world:{player:{id:'9'}}});assert.ok(f.node.hidden);
 f.show(member('99'));assert.ok(f.node.hidden);
 const bad=member();bad.guild.members[1].role='leader';f.show(bad);assert.ok(f.node.hidden);
 f.show(null);assert.equal(f.get('body').dataset.version,undefined);assert.doesNotMatch(f.text(),/玩家|集合/);
});
