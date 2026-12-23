'use strict';
// Only use via feedback.main after the installation and account checks.
const {spawn}=require('node:child_process');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');
const {setTimeout:wait}=require('node:timers/promises');
const {origin,profile,login,cid}=JSON.parse(readFileSync(0,'utf8'));
assert.equal(origin,'http://[::1]:18974');
assert.ok(profile.split('/').at(-1).startsWith('c11-chrome-'));
const browser=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
 '--user-data-dir='+profile,'--remote-debugging-pipe','--no-first-run','--no-default-browser-check',
 '--disable-background-networking','--disable-sync','--disable-component-update','--no-proxy-server',
 '--enable-features=ThrottleMainFrameTo60Hz','--window-size=1366,768','about:blank'
],{stdio:['ignore','ignore','ignore','pipe','pipe']});
const pending=new Map();
let tones=0, attacks=0, automatic=0, hidden=false, hidden_tones=0, muted_events=[], last=0;
let id=0, buffer='',stage='start', logins=0, moves=0,closed=false;
const exit=new Promise(resolve=>browser.once('exit',resolve));
function send(method,params={},sessionId){
 return new Promise((resolve,reject)=>{
  const n=++id;
  const timer=setTimeout(()=>{pending.delete(n);reject(Error('timeout'))},12000);
  pending.set(n,r=>{clearTimeout(timer);if(r.error)reject(Error(method));else resolve(r.result)});
  browser.stdio[3].write(JSON.stringify({id:n,method,params,sessionId})+'\0');
 });
}
browser.stdio[4].setEncoding('utf8').on('data',part=>{
 buffer+=part;
 for(let i;(i=buffer.indexOf('\0'))>=0;){
  const msg=JSON.parse(buffer.slice(0,i));buffer=buffer.slice(i+1);
  if(msg.id){pending.get(msg.id)?.(msg);pending.delete(msg.id)}
  if(msg.method==='Network.requestWillBeSent'&&msg.params.request.url===origin+'/api/game'){
   const body=JSON.parse(msg.params.request.postData);
   if(body.mode==='auto')automatic++;
   if(body.action==='attack')attacks++;
  }
  if(msg.method==='WebAudio.audioNodeCreated'&&/oscillator/i.test(msg.params.node.nodeType)){tones++;if(hidden)hidden_tones++;}
  if(msg.method==='Network.eventSourceMessageReceived'){
   const s=JSON.parse(msg.params.data).state;
   if(s.ready&&s.world.player.id===cid){
    if(hidden)for(const r of s.receipts){
     if(r.kind==='game'&&r.character_id===cid&&r.version>last&&r.request_id.startsWith('tick-')&&/ -[1-9]\d*(?: |$)/.test(r.result))
      muted_events.push({version:r.version,result:r.result});
    }
    last=s.world.game.version;
   }
  }
  if(msg.method==='Network.responseReceived'){
   const {url,status}=msg.params.response;
   if(status!==200)continue;
   if(url===origin+'/api/login')logins++;
   if(url===origin+'/api/move')moves++;
   if(url===origin+'/api/logout')closed=true;
  }
 }
});
async function until(read){
 const deadline=Date.now()+14000;
 while(Date.now()<deadline){const result=await read();if(result)return result;await wait(80)}
 throw Error('condition');
}
async function run(){
 const version=(await send('Browser.getVersion')).product;
 const tab=await until(async()=>(await send('Target.getTargets')).targetInfos.find(t=>t.type==='page'&&t.url==='about:blank'));
 const targetId=tab.targetId;
 const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
 const cmd=(method,params)=>send(method,params,sessionId);
 const probe=async expression=>{
  const r=await cmd('Runtime.evaluate',{expression,returnByValue:true});
  assert.ok(!r.exceptionDetails);return r.result.value;
 };
 async function click(selector){
  stage=selector;
  const point=await until(()=>probe(`(()=>{
   const n=document.querySelector(${JSON.stringify(selector)});
   if(!n||n.disabled||!n.getClientRects().length||n.closest('[inert]'))return null;
   n.scrollIntoView({block:'center',behavior:'instant'});
   const b=n.getBoundingClientRect(),x=b.left+b.width/2,y=b.top+b.height/2;
   return n.contains(document.elementFromPoint(x,y))?{x,y}:null;
  })()`));
  for(const type of ['mousePressed','mouseReleased'])
   await cmd('Input.dispatchMouseEvent',{type,...point,button:'left',clickCount:1});
 }
 const view=()=>probe(`(()=>{
  const scene=document.querySelector('#world'),panel=document.querySelector('#battle-panel');
  return {id:scene.dataset.player,entry:scene.dataset.entry,hidden:document.hidden,focused:document.hasFocus(),
   armed:document.querySelector('#assist-potion').checked, target:panel.dataset.target,
   version:Number(panel.dataset.version),enabled:document.getElementById('sound-enabled').checked};
 })()`);
 await cmd('Network.enable');
 await cmd('WebAudio.enable');
 await cmd('Page.navigate',{url:origin+'/?mode=remake'});
 await send('Target.activateTarget',{targetId});
 for(const [selector,text] of [['input[autocomplete=username]',login[0]],['input[type=password]',login[1]]]){
  await click(selector);await cmd('Input.insertText',{text});
 }
 await click('#character-login');
 await click('#character-selection .character-selection-slot label[data-entry-type="1"]');
 await click('.character-selection-panel>button');
 await until(()=>probe("!!document.querySelector('main[data-sync=ready][data-phase=online] #world[data-map=\"003\"]:not([hidden])')"));
 const win=async id=>(await send('Browser.getWindowForTarget',{targetId:id})).windowId;
 const next=await send('Target.createTarget',{url:'about:blank',newWindow:false,background:true});
 const same_window=(await win(targetId))===(await win(next.targetId));
 await send('Target.activateTarget',{targetId});
 await until(()=>probe('document.hasFocus()&&!document.hidden'));
 assert.equal((await view()).id,cid);
 await click('#sound-enabled');
 await click('#minimap-toggle');
 await click('#minimap-toggle');
 await until(()=>tones===1);
 await click('#battle-nearest');
 await click('#battle-approach');
 await until(()=>moves===1);
 await wait(300);
 await until(()=>probe("document.querySelector('#world').dataset.moving==='false'"));
 await click('#battle-nearest');
 await probe(`(()=>{
  window.feedbackTrace=[];
  const record=kind=>feedbackTrace.push({kind,state:document.visibilityState,ms:performance.now()});
  record('initial');
  document.addEventListener('visibilitychange',()=>record('visibility'));
  for(const kind of ['focus','blur'])window.addEventListener(kind,()=>record(kind));
 })()`);
 await click('#battle-attack');
 stage='attack receipt';
 await until(()=>probe(`!!document.querySelector('#battle-panel').dataset.target &&
  !document.querySelector('#battle-stop').disabled`));
 const target=(await view()).target;
 await click('#assist-potion');
 const before=await view(),armed=before.armed;
 stage='assist armed='+armed+' same='+String(before.target===target)+' audio='+before.enabled+
  ' hidden='+before.hidden+' focus='+before.focused;
 assert.ok(armed&&before.target===target&&before.enabled);
 stage='background';
 await send('Target.activateTarget',{targetId:next.targetId});
 const background=await until(async()=>{
  const s=await view();
  return s.hidden&&!s.focused&&!s.armed?s:null;
 });
 assert.equal(background.target,target);
 hidden=true;
 await until(()=>muted_events.length);
 await wait(250);
 hidden=false;
 await send('Target.activateTarget',{targetId});
 await until(()=>probe('document.hasFocus()&&!document.hidden'));
 const after=await view();
 if(after.target)await click('#battle-stop');
 await until(async()=>!(await view()).target);
 await wait(1600);
 const end=await view(), stopped=!end.target&&!end.armed;
 const trace=await probe('feedbackTrace');
 const previous=tones;
 await click('#minimap-toggle');
 await click('#minimap-toggle');
 await until(()=>tones>previous);
 await send('Target.closeTarget',{targetId:next.targetId});
 await click('#live-disconnect');
 await until(()=>closed);
 process.stdout.write(JSON.stringify({version,same_window,logins,closed,before,after,target,armed,
  background,muted_events,tones,hidden_tones,automatic,attacks,stopped,trace,
  blur:trace.some(e=>e.kind==='blur'),focus:trace.some(e=>e.kind==='focus'),
  states:trace.filter(e=>!['focus','blur'].includes(e.kind)).map(e=>e.state)}));
}
run().catch(()=>{process.stderr.write(stage);process.exitCode=1}).finally(async()=>{
 await send('Browser.close').catch(()=>{});
 await exit;
});
