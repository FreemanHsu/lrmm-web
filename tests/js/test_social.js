'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/src/social/chat.js','utf8');
class Node {
 constructor(tag,ownerDocument){
  Object.assign(this,{tag,ownerDocument,value:'',children:[],dataset:{},hidden:false,disabled:false,
   classList:{add(){}},attrs:{},textContent:'',scrollHeight:120,scrollTop:0,clientHeight:60});
 }
 set innerHTML(_){throw Error('Only literal text allowed')}
 setAttribute(k,v){this.attrs[k]=v}
 removeAttribute(k){delete this.attrs[k]}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 focus(){this.ownerDocument.active=this}
 showModal(){this.open=true}
 close(){this.open=false}
 all(){return [this,...this.children.flatMap(n=>n.all())]}
 contains(node){return this.all().includes(node)}
 querySelectorAll(tag){return this.all().filter(n=>n.tag===tag)}
 input(value){this.value=value;this.oninput?.();this.onchange?.()}
 click(){if(!this.disabled)return this.onclick()}
}
const person={id:'7',name:'小雨',online:true};
const msg=(id,channel='nearby',extra={})=>({id,channel,text:'发言 '+id,at:100000,from:'小雨',to:'',...extra});
const view=(extra={})=>({self:'阿明',team:false,guild:false,friends:[],nearby:[],incoming:[],outgoing:[],blocked:[],
 deny_strangers:false,messages:[],more:false,...extra});
function fixture(data=view(),shared=true){
 const doc={createElement:tag=>new Node(tag,doc),getElementById:id=>root.all().find(n=>n.id===id)};
 const root=doc.createElement('div'),draft=doc.createElement('textarea');
 draft.id='chat-text';draft.disabled=true;draft.attrs.maxlength='127';
 if(shared)root.append(draft);
 const calls=[],pages=[],dialogs=[];
 const context={confirm:q=>{dialogs.push(q);return true}};
 vm.runInNewContext(source,context);
 const deferred=list=>body=>new Promise((resolve,reject)=>list.push({body,resolve,reject}));
 const ui=context.RemakeSocial(root,deferred(calls),deferred(pages));
 ui.show(data);
 const get=doc.getElementById,click=id=>get(id).click(),ids=()=>get('chat-messages').children.map(n=>n.dataset.id);
 click('social-toggle');
 return {ui,root,get,click,ids,calls,pages,dialogs,draft,context};
}

test('shared composer, Unicode length, explicit send, IME and command isolation',async()=>{
 const {draft,get,click,calls,ui}=fixture();
 assert.equal(get('chat-text'),draft);assert.equal(draft.attrs.maxlength,undefined);
 const channel=get('social-channel'),send=get('chat-send');
 for(const key of ['team','guild','announcement']){
  assert.equal(channel.children.find(n=>n.value===key).disabled,true);
  channel.input(key);draft.input('测试');await send.click();assert.equal(calls.length,0);
 }
 channel.input('private');get('chat-recipient').input(' 小雨 ');
 for(const bad of [' ','a\nb','\0','甲'.repeat(201)]){draft.input(bad);assert.equal(send.disabled,true)}
 const text='🌳'.repeat(200);draft.input(text);
 let stopped=0;
 get('chat-panel').onkeydown({key:'Enter',isComposing:true,stopPropagation(){stopped++}});
 for(const fields of [{isComposing:true},{isComposing:false,keyCode:229}]){
  get('chat-panel').onkeydown({type:'keydown',key:'Escape',...fields,stopPropagation(){stopped++}});
  assert.equal(get('chat-panel').hidden,false);
  assert.equal(draft.value,text);
 }
 assert.equal(stopped,3);assert.equal(calls.length,0);
 const send1=click('chat-send');click('chat-send');assert.equal(calls.length,1);
 assert.deepEqual({...calls[0].body},{action:'send',target:'小雨',channel:'private',text});
 ui.show(view());calls[0].reject(Error('发送过于频繁'));await send1;
 assert.equal(get('chat-status').textContent,'发送过于频繁');assert.equal(draft.value,text);
 const send2=click('chat-send');calls[1].resolve();await send2;assert.equal(draft.value,'');
 channel.input('world');draft.input('大家好');
 const send3=click('chat-send');assert.equal(calls[2].body.target,'');calls[2].resolve();await send3;
});

test('history uses decimal cursors, deduplicates and renders untrusted text literally',async()=>{
 const latest=view({messages:[msg('9007199254740993','announcement'),msg('9007199254740992'),msg('9007199254740992'),
  msg('7','private',{to:'别人'}),msg('9','guild'),msg('10','team'),msg('11','unknown')],more:true});
 const {get,click,ids,pages,ui}=fixture(latest,false);
 assert.deepEqual(ids(),['9007199254740992','9007199254740993']);
 const p=click('social-older');click('social-older');
 assert.equal(pages.length,1);assert.equal(pages[0].body,'9007199254740992');
 ui.show({...latest,nearby:[person]});
 pages[0].resolve(view({messages:[msg('9007199254740992'),msg('10'),msg('2','private',{to:'阿明',text:'<script>x</script>'})]}));
 await p;
 assert.deepEqual(ids(),['2','10','9007199254740992','9007199254740993']);
 assert.equal(get('chat-messages').children[0].children[1].textContent,'<script>x</script>');
 assert.ok(get('social-older').hidden);
 click('social-close');assert.deepEqual(ids(),['9007199254740992','9007199254740993']);
});

test('superseded history, revocation and clear cannot restore restricted messages or publish a draft',async()=>{
 const data=view({messages:[msg('11','guild'),msg('12','team')],more:true,team:true,guild:true});
 const {get,click,ids,pages,ui,calls}=fixture(data);
 get('social-channel').input('guild');get('chat-text').input('秘密');
 const old=click('social-older');ui.show(view({messages:[msg('13')],more:true}));
 pages[0].resolve({...data,messages:[msg('4','guild')]});await old;
 assert.deepEqual(ids(),['13']);assert.equal(get('chat-text').value,'');assert.ok(get('chat-send').disabled);
 const old2=click('social-older');const clear=click('social-clear');assert.equal(calls[0].body.action,'clear');
 ui.show(view());calls[0].resolve();await clear;
 pages[1].resolve(view({messages:[msg('6')]}));await old2;assert.deepEqual(ids(),[]);
});

test('friend operations reflect authoritative rows, including offline private drafts and stale buttons',async()=>{
 const {ui,get,click,calls,dialogs,context}=fixture();
 click('social-friends');get('social-name').input('小雨');
 const act=async(btn,action,target='小雨')=>{
  const task=btn.click(),op=calls.at(-1);
  assert.deepEqual({...op.body},{action,target,channel:'',text:''});op.resolve();await task;
 };
 await act(get('social-request'),'request');
 const button=action=>get('social-list').querySelectorAll('button').find(b=>b.dataset.action===action);
 for(const [group,actions] of Object.entries({incoming:['accept','reject'],outgoing:['cancel'],friends:['remove','block'],blocked:['unblock'],nearby:['request']})){
  ui.show(view({[group]:[person]}));
  for(const action of actions)await act(button(action),action);
  const stale=button(actions[0]),count=calls.length;
  ui.show(view());stale.click();assert.equal(calls.length,count);
 }
 assert.equal(dialogs.length,2);
 context.confirm=()=>false;click('social-block');assert.equal(dialogs.length,2);
 await act(get('social-privacy'),'deny','');
 ui.show(view({deny_strangers:true,friends:[{...person,online:false}]}));
 await act(get('social-privacy'),'allow','');
 assert.match(get('social-list').querySelectorAll('span')[0].textContent,/离线/);
 button('private').click();assert.equal(get('social-channel').value,'private');
 assert.equal(get('chat-recipient').value,'小雨');assert.ok(get('chat-contacts').hidden);
});

test('different character, logout and destroy discard outstanding reads, writes and drafts',async()=>{
 const data=view({more:true,messages:[msg('5')],incoming:[person]});
 const {ui,root,get,click,calls,pages,ids}=fixture(data);
 const pending=click('social-older');ui.show(view({self:'木子'}));
 pages[0].resolve(view({messages:[msg('4')]}));await pending;assert.deepEqual(ids(),[]);
 click('social-toggle');get('chat-text').input('旧消息');const post=click('chat-send');
 ui.show(null);assert.ok(root.hidden);assert.equal(get('chat-text').value,'');
 ui.show(data);click('social-toggle');get('chat-text').input('新草稿');
 calls[0].reject(Error('过时错误'));await post;
 assert.equal(get('chat-status').textContent,'');assert.equal(get('chat-text').value,'新草稿');
 const post2=click('chat-send');ui.destroy();calls[1].resolve();await post2;ui.show(data);
 assert.equal(root.children.length,0);
});

test('guild readmission between polls cancels earlier history and drafts',async()=>{
 const initial=view({guild:true,guild_scope:'first',messages:[msg('8','guild')],more:true});
 const {ui,get,click,pages,ids}=fixture(initial);
 get('social-channel').input('guild');get('chat-text').input('上一次入会的草稿');
 const read=click('social-older');
 ui.show(view({guild:true,guild_scope:'second',messages:[msg('9','guild')]}));
 pages[0].resolve({...initial,messages:[msg('7','guild')]});await read;
 assert.equal(get('chat-text').value,'');assert.deepEqual(ids(),['9']);
});

test('legacy slash drafts name their actual audience and require an explicit channel decision',async()=>{
 const {ui,get,click,draft,calls}=fixture();
 const raw='  /w 小雨 原样发送';
 draft.input(raw);
 click('chat-send');
 const dialog=get('chat-review');
 assert.ok(dialog.open);assert.match(get('chat-audience').textContent,/附近/);
 assert.equal(calls.length,0);
 click('chat-cancel');
 assert.equal(draft.value,raw);assert.ok(!dialog.open);
 click('chat-send');click('chat-select-private');
 assert.equal(calls.length,0);
 assert.equal(get('social-channel').value,'private');assert.equal(get('chat-recipient').value,'');
 assert.equal(draft.value,raw);assert.ok(get('chat-send').disabled);
 get('chat-recipient').input('云朵');
 const privateSend=click('chat-send');
 assert.deepEqual({...calls[0].body},{action:'send',channel:'private',target:'云朵',text:raw});
 calls[0].resolve();await privateSend;
 get('social-channel').input('world');draft.input('/help');
 click('chat-send');assert.match(get('chat-audience').textContent,/世界/);
 const send=click('chat-confirm');click('chat-confirm');
 assert.equal(calls.length,2);
 assert.deepEqual({...calls[1].body},{action:'send',channel:'world',target:'',text:'/help'});
 calls[1].resolve();await send;
 ui.destroy();
});
test('stale confirmation cannot publish a changed draft, team scope or old character',()=>{
 const {ui,get,click,draft,calls}=fixture(view({team:true,team_scope:'old'}));
 get('social-channel').input('team');draft.input('/help');click('chat-send');
 ui.show(view({team:true,team_scope:'new'}));
 assert.equal(draft.value,'');assert.ok(!get('chat-review').open);click('chat-confirm');
 draft.input('/w 云朵');click('chat-send');draft.input('/w 大雨');click('chat-confirm');
 click('chat-send');ui.show(view({self:'新角色'}));click('chat-confirm');
 assert.equal(draft.value,'');assert.ok(!get('chat-review').open);
 assert.equal(calls.length,0);
});
