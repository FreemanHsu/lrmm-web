'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/chat-ui.js','utf8');
const clone=x=>JSON.parse(JSON.stringify(x));
class Node {
 constructor(tag='DIV'){this.tagName=tag.toUpperCase();this.value='';this.children=[];this.hidden=false;this.listeners={};this.textContent=''}
 set innerHTML(_){throw Error('Unsafe HTML rendering')}
 addEventListener(type,fn){(this.listeners[type]??=[]).push(fn)}
 emit(type,e={}){for(const fn of this.listeners[type]||[])fn(e)}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
}
const chat=(messages=[],extra={})=>({epoch:3,active:true,messages,request_count:0,request_limit:256,message_limit:128,...extra});
const outgoing=(extra={})=>({id:1,epoch:3,channel:'whisper',direction:'outgoing',request_id:'request-1',recipient:'Player2',text:'hello',status:'sent_unconfirmed',...extra});
const incoming=(extra={})=>({id:2,epoch:3,channel:'whisper',direction:'incoming',sender:'Player2',text:'reply',status:'received',...extra});
function fixture(initial=chat()){
 const nodes=Object.fromEntries(['panel','recipient','text','send','clear','messages','status','policy'].map(k=>[k,new Node(k==='recipient'?'input':k==='text'?'textarea':'div')]));
 nodes.panel.hidden=true;const document={getElementById:id=>nodes[id.slice(5)],createElement:tag=>new Node(tag)};
 let sequence=0;const calls=[],context={epoch:3,generation:7,world:{},ready:true,phase:'online'};
 const window={document,crypto:{randomUUID:()=>`request-${++sequence}`}};
 const forbidden=()=>{throw Error('Only the injected transport is allowed')};
 vm.runInNewContext(source,{window,fetch:forbidden,XMLHttpRequest:forbidden,EventSource:forbidden,WebSocket:forbidden});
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
 await check('explicit send, server status and no invented delivery acknowledgement',async()=>{
  const f=fixture();f.draft();const p=f.ui.send();assert.deepEqual(f.calls[0].body,{epoch:3,request_id:'request-1',recipient:'Player2',text:'hello'});assert.equal(f.ui.busy,true);assert.equal(f.nodes.text.value,'');
  await f.ui.send();assert.equal(f.calls.length,1);f.calls[0].resolve({message:outgoing(),chat:chat([outgoing()],{request_count:1})});await p;
  assert.equal(f.ui.busy,false);assert.match(f.allText(),/未确认送达/);assert.equal(f.nodes.messages.children.length,1);assert.equal(f.nodes.send.disabled,true);
  f.draft('Player2','next');const next=f.ui.send();assert.equal(f.calls[1].body.request_id,'request-2');f.calls[1].resolve({});await next;assert.match(f.nodes.status.textContent,/未确认/);assert.equal(f.calls.length,2);
 });
 await check('ASCII boundaries, whitespace, controls, Unicode and literal commands',async()=>{
  for(const [recipient,text] of [['','x'],['a'.repeat(13),'x'],['A B','x'],['A\t','x'],['中文','x'],['A',''],['A',' '.repeat(127)],['A','a'.repeat(128)],['A','你'],['A','a\n'],['A','a\0'],['A','\x7f']]){
   const f=fixture();f.draft(recipient,text);assert.equal(f.nodes.send.disabled,true);await f.ui.send();assert.equal(f.calls.length,0);
  }
  for(const [recipient,text] of [['a','x'],['a'.repeat(12),'x'.repeat(127)],['/target','/literal command'],['A',' x ']]){
   const f=fixture();f.draft(recipient,text);assert.equal(f.nodes.send.disabled,false);const p=f.ui.send();assert.equal(f.calls[0].body.text,text);assert.equal(f.calls[0].body.recipient,recipient);f.calls[0].resolve({});await p;
  }
  assert.match(fixture().nodes.policy.textContent,/不是原版字符限制/);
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
