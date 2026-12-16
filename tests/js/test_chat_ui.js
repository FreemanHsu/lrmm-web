'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/chat-ui.js','utf8');
const contactsSource=fs.readFileSync(__dirname+'/../../web/social-contacts.js','utf8');
const clone=x=>JSON.parse(JSON.stringify(x));
class Node {
 constructor(tag='DIV'){this.tagName=tag.toUpperCase();this.value='';this.children=[];this.hidden=false;this.listeners={};this.textContent='';this.dataset={}}
 set innerHTML(_){throw Error('Unsafe HTML rendering')}
 addEventListener(type,fn){(this.listeners[type]??=[]).push(fn)}
 emit(type,e={}){for(const fn of this.listeners[type]||[])fn(e)}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 hasAttribute(name){return name==='data-front'&&!this.hidden}
 focus(){this.focused=true}
}
const chat=(messages=[],extra={})=>({epoch:3,active:true,messages,request_count:0,request_limit:256,message_limit:128,...extra});
const outgoing=(extra={})=>({id:1,epoch:3,channel:'whisper',direction:'outgoing',request_id:'request-1',recipient:'Player2',text:'hello',status:'sent_unconfirmed',...extra});
const incoming=(extra={})=>({id:2,epoch:3,channel:'whisper',direction:'incoming',sender:'Player2',text:'reply',status:'received',...extra});
function fixture(initial=chat()){
 const nodes=Object.fromEntries(['panel','recipient','text','send','clear','messages','status','policy'].map(k=>[k,new Node(k==='recipient'?'input':k==='text'?'textarea':'div')]));
 nodes.draft=new Node('input');nodes.length=new Node('small');nodes.contacts=new Node('section');
 nodes.emote=new Node('select');nodes['emote-label']=new Node('label');
 nodes.gallery=new Node('details');nodes.icons=new Node('div');
 nodes.channel=new Node('select');nodes.channel.options=['whisper','local','party'].map(value=>({value}));
 nodes.panel.hidden=true;
 const document={getElementById:id=>id==='field-draft'?nodes.draft:nodes[id.slice(5)],createElement:tag=>new Node(tag),
  querySelector:selector=>{assert.equal(selector,'[data-panel-target="chat-panel"]');return {click(){nodes.panel.hidden=!nodes.panel.hidden}}}};
 let sequence=0;const calls=[],context={epoch:3,generation:7,world:{},ready:true,phase:'online'};
 const window={document,crypto:{randomUUID:()=>`request-${++sequence}`}};
 const forbidden=()=>{throw Error('Only the injected transport is allowed')};
 vm.runInNewContext(contactsSource+'\n'+source,{window,fetch:forbidden,XMLHttpRequest:forbidden,EventSource:forbidden,WebSocket:forbidden});
 const ui=new window.ChatUI({document,getContext:()=>context,onSend:body=>new Promise((resolve,reject)=>calls.push({body:clone(body),resolve,reject}))});
 const snapshot=c=>({...context,chat:c});ui.sync(snapshot(initial),context.generation);
 const draft=(recipient='Player2',text='hello')=>{nodes.recipient.value=recipient;nodes.text.value=text;nodes.text.emit('input')};
 const event=c=>ui.event({type:'chat_state',epoch:context.epoch,chat:c});
 const allText=()=>nodes.messages.children.map(n=>n.children.map(p=>p.textContent).join('\n')).join('\n');
 return {ui,nodes,calls,context,window,draft,event,snapshot,allText};
}
let passed=0;
async function check(name,fn){await fn();passed++;console.log('ok - '+name)}
(async()=>{
 await check('movement blocks before clearing a whisper, even between frames',async()=>{
  const f=fixture();let reason='';
  f.ui.movementReason=()=>reason;
  f.draft('East','请稍等');
  reason='移动待核对';
  await f.ui.send();
  assert(f.nodes.length.textContent.includes(reason));
  assert(!f.nodes.status.textContent.includes(reason));
  assert.equal(f.nodes.text.value,'请稍等');assert.equal(f.nodes.recipient.value,'East');
  assert(f.nodes.send.disabled);assert(!f.ui.busy);assert.equal(f.calls.length,0);
  reason='';f.ui.syncMovement();assert(!f.nodes.send.disabled);
  reason='短暂移动';f.nodes.text.emit('input');assert(f.nodes.send.disabled);
  reason='';f.ui.syncMovement();assert(!f.nodes.send.disabled);
  assert.equal(f.calls.length,0);
  const sent=f.ui.send();assert.equal(f.calls[0].body.request_id,'request-1');
  reason='移动中';f.ui.syncMovement();
  f.calls[0].reject(Error('lost'));await sent;
  reason='';f.ui.syncMovement();
  assert.match(f.nodes.status.textContent,/结果不明/);assert.equal(f.calls.length,1);
 });
 await check('explicit send, server status and no invented delivery acknowledgement',async()=>{
  const f=fixture();f.draft();const p=f.ui.send();assert.deepEqual(f.calls[0].body,{epoch:3,request_id:'request-1',recipient:'Player2',text:'hello'});assert.equal(f.ui.busy,true);assert.equal(f.nodes.text.value,'');
  await f.ui.send();assert.equal(f.calls.length,1);f.calls[0].resolve({message:outgoing(),chat:chat([outgoing()],{request_count:1})});await p;
  assert.equal(f.ui.busy,false);assert.match(f.allText(),/未确认送达/);assert.equal(f.nodes.messages.children.length,1);assert.equal(f.nodes.send.disabled,true);
  f.draft('Player2','next');const next=f.ui.send();assert.equal(f.calls[1].body.request_id,'request-2');f.calls[1].resolve({});await next;assert.match(f.nodes.status.textContent,/未确认/);assert.equal(f.calls.length,2);
 });
 await check('ASCII recipients, mixed Chinese byte boundaries, controls and literal commands',async()=>{
  for(const [recipient,text] of [['','x'],['a'.repeat(13),'x'],['A B','x'],['A\t','x'],['中文','x'],['A',''],['A',' '.repeat(127)],['A','a'.repeat(128)],['A','你'.repeat(64)],['A','a\n'],['A','a\0'],['A','\x7f'],['A','　 '],['A','🙂'],['A','\ud800'],['A','你\ufffd'],['A','龦'],['A','中\u200b文']]){
   const f=fixture();f.draft(recipient,text);assert.equal(f.nodes.send.disabled,true);await f.ui.send();assert.equal(f.calls.length,0);
  }
  for(const [recipient,text] of [['a','x'],['a'.repeat(12),'x'.repeat(127)],['/target','/literal command'],['A',' x '],['A','你'.repeat(63)+'a'],['A',' /世界 你好，朋友！　'],['A','【测试】１２３ＡＢＣ～']]){
   const f=fixture();f.draft(recipient,text);assert.equal(f.nodes.send.disabled,false);const p=f.ui.send();assert.equal(f.calls[0].body.text,text);assert.equal(f.calls[0].body.recipient,recipient);f.calls[0].resolve({});await p;
  }
  const f=fixture();f.draft('A','a'.repeat(125)+'你');assert.match(f.nodes.length.textContent,/127 \/ 127/);
  f.draft('A','a'.repeat(126)+'你');assert.match(f.nodes.length.textContent,/128 \/ 127.*缩短/);
  assert.equal(f.nodes.text.value,'a'.repeat(126)+'你');assert.equal(f.nodes.send.disabled,true);
  f.draft('A','明🙂');assert.match(f.nodes.length.textContent,/不支持/);
  assert.match(f.nodes.policy.textContent,/汉字/);
 });
 await check('IME candidate selection blocks every click until committed and sends once',async()=>{
  for(const id of ['recipient','text','draft']){
   const f=fixture(),node=f.nodes[id];f.draft('B','你好');f.nodes.draft.value='你好';
   node.emit('compositionstart');assert.equal(f.nodes.send.disabled,true);
   assert.equal(f.ui.draftTo('Other'),false);
   let stopped=0,prevented=0;
   for(const flags of [{isComposing:true},{keyCode:229},{}]){
    node.emit('keydown',{key:'Enter',...flags,stopPropagation(){stopped++},preventDefault(){prevented++}});
   }
   assert.equal(stopped,3);assert.equal(prevented,0);
   f.nodes.send.emit('click');await f.ui.send();assert.equal(f.calls.length,0);
   node.emit('compositionend');assert.equal(f.calls.length,0);assert.equal(f.nodes.send.disabled,false);
   f.nodes.text.emit('keydown',{key:'Enter',stopPropagation(){},preventDefault(){prevented++}});
   assert.equal(prevented,1);assert.equal(f.calls.length,0);
   const p=f.ui.send();f.nodes.send.emit('click');await f.ui.send();
   assert.equal(f.calls.length,1);assert.equal(f.calls[0].body.text,'你好');assert.equal(f.nodes.draft.value,'');
   f.calls[0].resolve({});await p;
  }
 });
 await check('holding Send never transfers consent to a different draft, recipient or entry',async()=>{
  for(const press of ['pointerdown','keydown'])for(const change of ['recipient','text','compose','entry','clear']){
   const f=fixture(),{send,text,recipient,channel}=f.nodes;
   f.draft('East','集合');
   send.emit(press,{key:' '});
   if(change==='recipient'){recipient.value='West';recipient.emit('input')}
   if(change==='text')f.draft('East','回城');
   if(change==='compose'){
    text.emit('compositionstart');assert.equal(channel.disabled,true);
    f.event(chat([incoming()]));text.emit('compositionend');assert.equal(channel.disabled,false);
   }
   if(change==='entry'){
    f.ui.sync({...f.snapshot(chat([],{entry_generation:8})),entry_generation:8},7);
    f.draft('East','集合');
   }
   if(change==='clear'){f.ui.clearDraft();f.draft('East','集合')}
   const before=text.value;
   send.emit('click');assert.equal(f.calls.length,0,press+change);assert.equal(text.value,before);
   send.emit(press,{key:' '});f.event(chat([incoming()],change==='entry'?{entry_generation:8}:{}));
   send.emit('click');assert.equal(f.calls.length,1);assert.equal(f.calls[0].body.text,before);
   f.calls[0].resolve({});
  }
 });
 await check('player menu pre-fills a draft only and never retargets private text',async()=>{
  const f=fixture();f.draft('','邀请你同行');
  assert.equal(f.ui.draftTo('Player2'),true);assert.equal(f.nodes.panel.hidden,false);
  assert.equal(f.nodes.recipient.value,'Player2');assert.equal(f.nodes.text.focused,true);
  assert.equal(f.ui.draftTo('Player2'),true);assert.equal(f.nodes.panel.hidden,false);
  assert.equal(f.ui.draftTo('Other'),false);assert.match(f.nodes.status.textContent,/已有/);
  assert.equal(f.nodes.recipient.value,'Player2');assert.equal(f.nodes.text.value,'邀请你同行');
  for(const invalid of ['a b','B'.repeat(13),undefined,'中文'])assert.equal(f.ui.draftTo(invalid),false);
  f.ui.clearDraft();assert.equal(f.ui.draftTo('Other'),true);assert.equal(f.nodes.recipient.value,'Other');
  f.context.generation++;assert.equal(f.ui.draftTo('New'),false);assert.equal(f.calls.length,0);
 });
 await check('gateway entry guard is echoed, stale events and HTTP cannot replace this inbox',async()=>{
  const f=fixture();
  const sync=entry_generation=>f.ui.sync({...f.snapshot(chat([],{entry_generation})),entry_generation},7);
  sync(10);f.draft('B','上一封');const p=f.ui.send();assert.equal(f.calls[0].body.entry_generation,10);
  f.draft('B','之前的草稿');f.nodes.draft.value='之前的草稿';f.nodes.draft.emit('compositionstart');
  sync(11);assert.equal(f.nodes.text.value,'');assert.equal(f.nodes.draft.value,'');
  f.nodes.draft.emit('compositionend');f.draft('C','现在的草稿');assert.equal(f.nodes.send.disabled,false);
  f.event(chat([incoming({text:'当前私聊'})],{entry_generation:11}));
  const old=chat([incoming({text:'过期私聊'})],{entry_generation:10});
  f.event(old);f.event(chat([incoming()]));f.calls[0].resolve({chat:old});await p;
  assert.match(f.allText(),/当前私聊/);assert.doesNotMatch(f.allText(),/过期私聊/);
  assert.equal(f.nodes.text.value,'现在的草稿');
  f.event(chat([],{entry_generation:11,active:false}));
  assert.equal(f.nodes.text.value,'');assert.equal(f.allText(),'');assert.equal(f.ui.draftTo('Player2'),false);
 });
 await check('production connection preserves entry and Chinese text in exactly one offline POST',async()=>{
  const f=fixture(),posts=[];
  const fetch=async(path,options)=>{
   const body=JSON.parse(options.body);
   posts.push({path,method:options.method,body});
   return {ok:true,json:async()=>({chat:chat([outgoing({text:body.text})],{entry_generation:19,request_count:1})})};
  };
  vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),{window:f.window,fetch});
  const live=new f.window.LiveConnection(()=>{},()=>{},()=>{},e=>f.ui.event(e));
  live.epoch=3;live.entryGeneration=19;live.ready=true;live.mode='standalone';
  f.ui.onSend=body=>live.post('/api/chat/whisper',body);
  f.ui.sync({...f.snapshot(chat([],{entry_generation:19})),entry_generation:19},7);
  f.draft('Player2','你好！');
  await Promise.all([f.ui.send(),f.ui.send()]);
  assert.deepEqual(posts,[{path:'/api/chat/whisper',method:'POST',body:{epoch:3,entry_generation:19,request_id:'request-1',recipient:'Player2',text:'你好！'}}]);
  assert.match(f.allText(),/未确认送达/);
  await live.event({type:'chat_state',epoch:3,id:1,chat:chat([incoming({text:'回复内容'})],{entry_generation:19})});
  assert.match(f.allText(),/回复内容/);
  assert.equal(posts.length,1);
 });
 await check('only exact local emotes render as emotes, always as a draft before sending',async()=>{
  const f=fixture(),posts=[],{emote,text,draft,send}=f.nodes,label=f.nodes['emote-label'];
  const pick=code=>{emote.value=code;emote.emit('change')};
  const state=(local,messages=[])=>chat(messages,{entry_generation:8,channels:{local,party_revision:3}});
  f.ui.onChannel=async body=>{posts.push(clone(body));return {}};
  f.ui.sync({...f.snapshot(state(false)),entry_generation:8},7);
  assert.ok(emote.disabled&&label.hidden);pick('@a');assert.equal(text.value,'');
  f.event(state(true));assert.ok(label.hidden);f.ui.chooseChannel('local');
  assert.equal(label.hidden,false);assert.equal(emote.disabled,false);
  const {gallery,icons,length}=f.nodes;
  assert.equal(icons.children.length,15);assert(!gallery.hidden);
  for(const [i,icon] of icons.children.entries()){
   const code='@'+String.fromCharCode(97+i);
   assert.equal(icon.textContent,code);assert.equal(icon.dataset.chatIcon,String(i));
   gallery.open=true;icon.emit('click');
   assert.equal(text.value,code);assert.equal(draft.value,code);
   assert.equal(length.dataset.chatIcon,String(i));assert(!gallery.open);
   assert(icons.children.every(button=>button.disabled));
   icons.children[(i+1)%15].emit('click');assert.equal(text.value,code);
   f.ui.clearDraft();assert.equal(length.dataset.chatIcon,undefined);
  }
  assert.deepEqual(emote.children.map(n=>n.value),['',...Array.from('abcdefghijklmno',c=>'@'+c)]);
  for(const field of [text,draft]){
   field.emit('compositionstart');assert.ok(emote.disabled);pick('@a');assert.equal(text.value,'');
   icons.children[2].emit('click');assert.equal(text.value,'');
   field.emit('compositionend');
  }
  f.draft('','现有草稿');pick('@b');assert.equal(text.value,'现有草稿');f.ui.clearDraft();
  for(const code of ['@p','@go','@stop','@A',' @a','@a ','@a@b']){
   pick(code);assert.equal(text.value,'');f.draft('',code);assert.ok(send.disabled);f.ui.clearDraft();
  }
  pick('@o');assert.equal(text.value,'@o');assert.equal(draft.value,'@o');
  assert.equal(emote.value,'');assert.match(f.nodes.length.textContent,/表情 15/);
  assert.equal(send.disabled,false);assert.equal(posts.length,0);
  await Promise.all([f.ui.send(),f.ui.send()]);
  assert.deepEqual(posts,[{epoch:3,entry_generation:8,channel:'local',request_id:'request-1',text:'@o'}]);
  const rows=['@a','@o','@p',' @a','@A','字@a','@a','@a'].map((value,i)=>
   incoming({id:i+1,channel:i===6?'whisper':i===7?'party':'local',text:value}));
  f.event(state(true,rows));
  assert.deepEqual(f.nodes.messages.children.map(n=>n.children[1].dataset.chatIcon),
   ['0','14',undefined,undefined,undefined,undefined,undefined,undefined]);
  assert.deepEqual(f.nodes.messages.children.map(n=>n.children[1].textContent),
   ['表情 1（@a）','表情 15（@o）','@p',' @a','@A','字@a','@a','@a']);
  pick('@a');f.event(state(false));assert.ok(label.hidden&&emote.disabled);
  assert(gallery.hidden&&!gallery.open);icons.children[3].emit('click');assert.equal(length.dataset.chatIcon,undefined);
  assert.equal(text.value,'');assert.equal(draft.value,'');assert.equal(posts.length,1);
 });
 await check('channels require explicit scope, never redirect a draft or expose party secrets',async()=>{
  const f=fixture(),posts=[],channel=f.nodes.channel;
  const choose=value=>{channel.value=value;channel.emit('change')};
  const chatState=revision=>chat([],{entry_generation:8,channels:{local:true,party_revision:revision}});
  assert.ok(channel.options[1].disabled&&channel.options[2].disabled);
  f.ui.onChannel=async body=>{posts.push(clone(body));return {}};
  f.ui.sync({...f.snapshot(chatState(3)),entry_generation:8},7);
  assert.ok(!channel.options[1].disabled&&!channel.options[2].disabled);
  f.draft('B','秘密');choose('local');assert.equal(channel.value,'whisper');
  f.ui.clearDraft();choose('local');assert.equal(f.nodes.recipient.disabled,true);
  f.draft('','/secret');await f.ui.send();assert.equal(posts.length,0);
  f.draft('','大家好');assert.equal(f.ui.draftTo('B'),false);
  await f.ui.send();assert.deepEqual(posts,[{epoch:3,entry_generation:8,channel:'local',request_id:'request-1',text:'大家好'}]);
  choose('party');f.draft('','出发');f.event(chatState(4));assert.equal(f.nodes.text.value,'');
  assert.equal(channel.value,'whisper');assert.match(f.nodes.status.textContent,/队伍名单/);
  choose('party');f.draft('','集合');await f.ui.send();
  assert.deepEqual(posts[1],{epoch:3,entry_generation:8,channel:'party',party_revision:4,request_id:'request-2',text:'集合'});
  const data=chatState(null);data.messages=[incoming({channel:'local',id:1}),incoming({channel:'party',id:2})];f.event(data);
  assert.match(f.allText(),/普通消息/);assert.match(f.allText(),/队伍消息/);
  assert.equal(channel.options[2].disabled,true);assert.equal(f.calls.length,0);
 });
 await check('friend operation pins the visible instance and ignores late HTTP and stale choices',async()=>{
  const f=fixture(),posts=[],contacts=f.ui.contacts;
  const peer={key:'3:7',kind:3,name:'Peer',entry_generation:5};
  f.context.world.entities={'3:7':peer};
  const state=(revision,extra={})=>chat([],{entry_generation:4,contacts:{known:true,revision,
    friends:[],peers:[{key:'3:7',generation:5,name:'Peer'}],invitations:[],blocked:[],pending:[],notice:'',...extra}});
  contacts.onContact=body=>new Promise(resolve=>posts.push({body:clone(body),resolve}));
  f.ui.sync({...f.snapshot(state(1)),entry_generation:4},7);
  assert.equal(contacts.canInvite({...peer}),false);assert.ok(contacts.canInvite(peer));
  const p=contacts.invite(peer);contacts.invite(peer);assert.equal(posts.length,1);
  assert.deepEqual(posts[0].body,{action:'invite',name:'Peer',epoch:3,entry_generation:4,request_id:'request-1',revision:1,key:'3:7',generation:5});
  f.event(state(2,{pending:['Peer']}));posts[0].resolve({chat:state(1)});await p;
  assert.equal(contacts.canInvite(peer),false);
  const buttons=()=>f.nodes.contacts.children.flatMap(n=>n.children);
  f.event(state(3,{invitations:['Peer']}));const stale=buttons().find(n=>n.textContent==='同意');
  f.event(state(4,{friends:[{name:'Peer'}]}));stale.emit('click');assert.equal(posts.length,1);
  buttons().find(n=>n.textContent==='私聊').emit('click');assert.equal(f.nodes.recipient.value,'Peer');
  assert.equal(f.calls.length,0);
  const block=contacts.block(peer);assert.equal(posts[1].body.action,'block');
  f.ui.clear();posts[1].resolve({chat:state(5,{blocked:['Peer']})});await block;
  assert.equal(f.nodes.contacts.children.length,0);assert.equal(contacts.canInvite(peer),false);
 });
 await check('an unrelated incoming whisper cannot hide a newer friend receipt or reopen the old prompt',async()=>{
  const f=fixture(),posts=[],contacts=f.ui.contacts;
  const state=(revision,extra={},messages=[])=>chat(messages,{entry_generation:4,contacts:{known:true,revision,
    friends:[],peers:[],invitations:['Peer'],blocked:[],pending:[],notice:'',...extra}});
  contacts.onContact=body=>new Promise(resolve=>posts.push({body:clone(body),resolve}));
  f.ui.sync({...f.snapshot(state(1)),entry_generation:4},7);
  const p=contacts.act('accept','Peer',contacts.current());
  f.event(state(1,{},[incoming()]));
  posts[0].resolve({chat:state(3,{invitations:[],pending:['Peer']})});await p;
  assert.equal(contacts.current().revision,3);
  assert.equal(contacts.current().invitations.length,0);
  assert.match(f.allText(),/reply/);
  f.event(state(2,{},[incoming({text:'newer message'})]));
  assert.match(f.allText(),/newer message/);
  assert.deepEqual(clone(contacts.current().pending),['Peer']);
  f.event(chat([],{entry_generation:4,contacts:null}));
  assert.equal(contacts.current(),null);
  assert.equal(f.nodes.contacts.children.length,0);
 });
 await check('missing, stale or wrong-entry contact responses cannot repeat an invitation after a chat event',async()=>{
  for(const mode of ['missing','stale','wrong','revoked']){
   const f=fixture(),posts=[],contacts=f.ui.contacts;
   const peer={key:'3:7',kind:3,name:'Peer',entry_generation:5};
   f.context.world.entities={'3:7':peer};
   const state=revision=>chat([],{entry_generation:4,contacts:{known:true,revision,
     friends:[],peers:[{key:'3:7',generation:5,name:'Peer'}],invitations:[],blocked:[],pending:[],notice:''}});
   contacts.onContact=body=>new Promise(resolve=>posts.push({body:clone(body),resolve}));
   f.ui.sync({...f.snapshot(state(1)),entry_generation:4},7);
   const p=contacts.invite(peer);
   f.event({...state(1),messages:[incoming()],...(mode==='revoked'?{contacts:null}:{})});
   const result=mode==='missing'?{}:{chat:{...state(mode==='stale'?1:3),entry_generation:mode==='wrong'?5:4}};
   posts[0].resolve(result);await p;
   assert.equal(contacts.canInvite(peer),false,mode);
   if(mode==='revoked')assert.equal(contacts.current(),null);
   else{
    assert.match(contacts.note,/未确认/);
    f.event(state(1));assert.equal(contacts.canInvite(peer),false);
    f.event(state(4));assert.equal(contacts.canInvite(peer),false);
    const pending=state(5);pending.contacts.pending=['Peer'];f.event(pending);
    assert.equal(contacts.canInvite(peer),false);
    f.event(state(6));assert.equal(contacts.canInvite(peer),true);
   }
   assert.equal(posts.length,1);
  }
 });
 await check('lost friend answer survives unrelated revisions before and after the missing receipt',async()=>{
  const f=fixture(),contacts=f.ui.contacts,posts=[];
  const state=revision=>chat([],{entry_generation:4,contacts:{known:true,revision,
   friends:[],peers:[],invitations:['Peer'],blocked:[],pending:[],notice:''}});
  const other=revision=>{
   const next=state(revision);next.contacts.friends=[{name:'Spare',status:revision}];return next;
  };
  contacts.onContact=async body=>{posts.push(clone(body));f.event(other(2));throw Error('lost')};
  f.ui.sync({...f.snapshot(state(1)),entry_generation:4},7);
  await contacts.act('accept','Peer',contacts.current());
  f.event({...state(1),messages:[incoming()]});
  const buttons=()=>f.nodes.contacts.children.flatMap(n=>n.children);
  assert.equal(buttons().length,4);
  for(const b of buttons().slice(0,2)){assert.equal(b.disabled,true);b.emit('click')}
  assert.equal(posts.length,1);
  f.event(other(3));
  for(const b of buttons().slice(0,2)){assert.equal(b.disabled,true);b.emit('click')}
  const next=other(4);next.contacts.invitations=['Spare2'];f.event(next);
  assert.ok(buttons().every(b=>!b.disabled));
  assert.equal(posts.length,1);
 });
 await check('HTTP rejection and transport uncertainty never retry or restore sent draft',async()=>{
  for(const rejected of [true,false]){
   const f=fixture();f.draft();const p=f.ui.send();f.calls[0].reject(Object.assign(Error('private raw error'),{serverRejected:rejected}));await p;
   assert.match(f.nodes.status.textContent,rejected?/网关拒绝/:/结果不明/);assert.doesNotMatch(f.nodes.status.textContent,/private/);assert.equal(f.ui.busy,false);assert.equal(f.nodes.text.value,'');await f.ui.send();assert.equal(f.calls.length,1);
  }
 });
 await check('HTTP success alone and received messages never confirm outgoing delivery',async()=>{
  const f=fixture();f.draft();const p=f.ui.send();f.calls[0].resolve({ok:true,message:{...outgoing(),status:'delivered'}});await p;assert.equal(f.nodes.messages.children.length,0);assert.match(f.nodes.status.textContent,/未确认/);
  f.event(chat([outgoing(),incoming()],{request_count:1}));assert.match(f.allText(),/未确认送达/);assert.match(f.allText(),/收到私聊/);assert.equal(f.ui.chat.messages[0].status,'sent_unconfirmed');
 });
 await check('target rejection stays independent of multiple messages to the same name',async()=>{
  const f=fixture(chat([outgoing(),outgoing({id:2,request_id:'request-2'}),{id:3,epoch:3,channel:'whisper',direction:'notice',recipient:'Player2',status:'rejected',request_id:null}],{request_count:2}));
  assert.match(f.nodes.messages.children[2].children[0].textContent,/Player2.*目前不在线/);
  assert.equal(f.nodes.messages.children.length,3);assert.match(f.allText(),/未关联具体消息/);assert.equal(f.ui.chat.messages[0].status,'sent_unconfirmed');assert.equal(f.ui.chat.messages[1].status,'sent_unconfirmed');
 });
 await check('SSE wins over a late HTTP snapshot and a late HTTP error',async()=>{
  for(const fail of [false,true]){
   const f=fixture();f.draft();const p=f.ui.send();const latest=chat([outgoing({status:'unconfirmed'}),incoming()],{request_count:1});f.event(latest);assert.equal(f.ui.busy,false);
   if(fail)f.calls[0].reject(Object.assign(Error('late'),{serverRejected:true}));else f.calls[0].resolve({chat:chat([outgoing()],{request_count:1})});await p;
   assert.deepEqual(clone(f.ui.chat),latest);assert.match(f.allText(),/发送结果不明/);assert.match(f.allText(),/收到私聊/);
  }
 });
 await check('a fresh explicit send survives an older HTTP completion after SSE released busy',async()=>{
  const f=fixture();f.draft();const p=f.ui.send();f.event(chat([outgoing()],{request_count:1}));f.draft('Player2','second');const q=f.ui.send();assert.equal(f.ui.busy,true);
  f.calls[0].resolve({chat:chat([outgoing({status:'sending'})],{request_count:1})});await p;assert.equal(f.ui.busy,true);assert.equal(f.ui.chat.messages[0].status,'sent_unconfirmed');
  f.calls[1].reject(Error('unknown'));await q;assert.equal(f.ui.busy,false);assert.equal(f.calls.length,2);
 });
 await check('full snapshots replace, do not append, and display is bounded to 128',async()=>{
  const rows=Array.from({length:140},(_,i)=>incoming({id:i+1,text:String(i+1)}));const f=fixture(chat(rows));assert.equal(f.nodes.messages.children.length,128);assert.equal(f.ui.chat.messages[0].id,13);
  f.event(chat(rows));f.event(chat(rows));assert.equal(f.nodes.messages.children.length,128);
  f.event(chat([incoming({id:141})]));assert.equal(f.nodes.messages.children.length,1);f.ui.sync(f.snapshot(chat()),7);assert.equal(f.nodes.messages.children.length,0);
 });
 await check('same-context refresh releases flight on HTTP completion without overwriting snapshot',async()=>{
  const f=fixture();f.draft();const p=f.ui.send();f.ui.sync(f.snapshot(chat([outgoing({status:'sending'})],{request_count:1})),7);
  assert.equal(f.ui.busy,true);f.calls[0].resolve({chat:chat([outgoing()],{request_count:1})});await p;assert.equal(f.ui.busy,false);assert.equal(f.ui.chat.messages[0].status,'sending');
 });
 await check('epoch, generation and world replacement discard old drafts, flight and HTTP',async()=>{
  for(const change of [c=>c.epoch++,c=>c.generation++,c=>c.world={}]){
   const f=fixture();f.draft();const p=f.ui.send();f.draft('Draft','unsent');change(f.context);f.ui.sync(f.snapshot(chat([],{epoch:f.context.epoch})),f.context.generation);
   assert.equal(f.nodes.recipient.value,'');assert.equal(f.nodes.text.value,'');assert.equal(f.ui.busy,false);f.calls[0].resolve({chat:chat([outgoing()])});await p;assert.equal(f.nodes.messages.children.length,0);
  }
 });
 await check('offline clears everything and ready alone cannot revive an old session',async()=>{
  const f=fixture(chat([incoming()]));f.draft();const p=f.ui.send();f.draft('Draft','unsent');f.context.ready=false;f.context.phase='offline';f.context.generation++;f.ui.event({type:'phase',epoch:3,phase:'offline'});
  assert.equal(f.nodes.messages.children.length,0);assert.equal(f.nodes.text.value,'');assert.equal(f.nodes.recipient.value,'');assert.equal(f.ui.busy,false);
  f.context.ready=true;f.context.phase='online';f.ui.event({type:'ready'});assert.equal(f.nodes.send.disabled,true);f.calls[0].reject(Error('late'));await p;assert.equal(f.nodes.messages.children.length,0);assert.equal(f.calls.length,1);
 });
 await check('hydration waits for live ready and stale events cannot erase fresh state',async()=>{
  const f=fixture();f.context.ready=false;f.ui.sync({...f.snapshot(chat([incoming()])),ready:true},7);assert.equal(f.nodes.messages.children.length,0);
  f.context.ready=true;f.ui.event({type:'ready'});assert.equal(f.nodes.messages.children.length,1);f.draft();
  f.ui.event({type:'phase',epoch:2,phase:'offline'});f.ui.event({type:'chat_state',epoch:3,generation:6,chat:chat()});assert.equal(f.nodes.messages.children.length,1);assert.equal(f.nodes.text.value,'hello');
 });
 await check('limit blocks new requests but still accepts received messages; invalid state fails closed',async()=>{
  const f=fixture(chat([],{request_count:256}));f.draft();await f.ui.send();assert.equal(f.calls.length,0);assert.match(f.nodes.status.textContent,/256/);f.event(chat([incoming()],{request_count:256}));assert.equal(f.nodes.messages.children.length,1);
  for(const invalid of [chat([],{active:false}),chat([],{epoch:2}),chat([],{request_count:257}),chat([],{request_limit:255}),chat([incoming(),incoming()]),chat([outgoing({status:'delivered'})])]){
   const g=fixture(invalid);g.draft();await g.ui.send();assert.equal(g.calls.length,0);assert.equal(g.nodes.send.disabled,true);
  }
 });
 await check('clear draft and panel hide are local, IME and Enter do not send or reach global keys',async()=>{
  const f=fixture(chat([incoming()]));f.nodes.panel.hidden=false;f.draft();f.nodes.panel.hidden=true;assert.equal(f.nodes.text.value,'hello');assert.equal(f.nodes.messages.children.length,1);
  for(const node of [f.nodes.recipient,f.nodes.text])for(const type of ['keydown','keyup','keypress'])for(const isComposing of [false,true]){
   let stopped=0;node.emit(type,{key:'Enter',isComposing,stopPropagation(){stopped++}});assert.equal(stopped,1);
  }
  f.nodes.clear.emit('click');assert.equal(f.calls.length,0);assert.equal(f.nodes.text.value,'');assert.equal(f.nodes.recipient.value,'');assert.equal(f.nodes.messages.children.length,1);
 });
 await check('all remote content is literal text and unsupported UUID fails closed',async()=>{
  const f=fixture(chat([incoming({sender:'<script>',text:'<img src=x onerror=alert(1)>\n& @'})]));assert.match(f.allText(),/<script>/);assert.match(f.allText(),/<img/);assert.equal(f.nodes.messages.children[0].children[1].children.length,0);
  delete f.window.crypto;f.draft();await f.ui.send();assert.equal(f.calls.length,0);assert.match(f.nodes.status.textContent,/未发送/);
 });
 console.log(`Chat UI: ${passed} offline DOM groups passed; no network or live server actions.`);
})().catch(error=>{console.error(error);process.exitCode=1});
