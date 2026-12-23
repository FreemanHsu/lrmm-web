'use strict';
// Only use via background.py after the installation and account checks.
const {spawn}=require('node:child_process');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');
const {setTimeout:wait}=require('node:timers/promises');
const {origin,profile,login}=JSON.parse(readFileSync(0,'utf8'));
assert.equal(origin,'http://[::1]:18974');
assert.ok(profile.split('/').at(-1).startsWith('c11-chrome-'));
const browser=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
 '--user-data-dir='+profile,'--remote-debugging-pipe','--no-first-run','--no-default-browser-check',
 '--disable-background-networking','--disable-sync','--disable-component-update','--no-proxy-server',
 '--enable-features=ThrottleMainFrameTo60Hz','--window-size=1366,768','about:blank'
],{stdio:['ignore','ignore','ignore','pipe','pipe']});
const pending=new Map();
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
 const ready=()=>probe("!!document.querySelector('main[data-sync=ready][data-phase=online] #world[data-map=\"050\"][data-pets=\"3\"]:not([hidden])')");
 await cmd('Network.enable');
 await cmd('Page.navigate',{url:origin+'/?mode=remake'});
 await send('Target.activateTarget',{targetId});
 for(const [selector,text] of [['input[autocomplete=username]',login[0]],['input[type=password]',login[1]]]){
  await click(selector);await cmd('Input.insertText',{text});
 }
 await click('#character-login');
 await click('#character-selection .character-selection-slot label[data-entry-type="0"]');
 await click('.character-selection-panel>button');
 await until(ready);
 await until(()=>probe("document.hasFocus()&&!document.hidden&&!!document.querySelector('#monster-list option')"));
 const before=await probe("document.getElementById('world').dataset.player");
 await probe(`(()=>{window.c11Visibility=[];const record=()=>c11Visibility.push({
  state:document.visibilityState,ms:performance.now(),entry:document.getElementById('world').dataset.entry
 });record();document.addEventListener('visibilitychange',record)})()`);
 await click('#battle-nearest');await click('#battle-approach');
 await until(()=>moves===1);
 stage='background';
 const win=async id=>(await send('Browser.getWindowForTarget',{targetId:id})).windowId;
 const next=await send('Target.createTarget',{url:'about:blank',newWindow:false});
 const same_window=(await win(targetId))===(await win(next.targetId));
 await send('Target.activateTarget',{targetId:next.targetId});
 await wait(3200);
 await send('Target.activateTarget',{targetId});
 await until(()=>probe('document.hasFocus()&&!document.hidden'));
 await until(ready);
 const trace=await probe('c11Visibility');
 await send('Target.closeTarget',{targetId:next.targetId});
 const unchanged=before===await probe("document.getElementById('world').dataset.player");
 const previous=await probe("document.getElementById('world').dataset.cell");
 for(const [selector,text] of [['#path-x','215'],['#path-y','30']]){
  await click(selector);await cmd('Input.insertText',{text});
 }
 await click('#path-go');
 await until(()=>moves===2);
 await until(()=>probe("document.getElementById('world').dataset.cell==='215,30'&&document.getElementById('world').dataset.moving==='false'"));
 await click('#live-disconnect');
 await until(()=>closed);
 process.stdout.write(JSON.stringify({version,same_window,trace,states:trace.map(r=>r.state),
  unchanged,previous,logins,moves,closed}));
}
run().catch(()=>{process.stderr.write(stage);process.exitCode=1}).finally(async()=>{
 await send('Browser.close').catch(()=>{});
 await exit;
});
