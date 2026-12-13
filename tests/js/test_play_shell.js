'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');
const source=fs.readFileSync(__dirname+'/../../web/play-shell.js','utf8');
// experience.js moves the three named shell areas into #command-body.
// An undeclared area creates an implicit column even with two explicit tracks.
{
 const shell=fs.readFileSync(__dirname+'/../../web/play-shell.css','utf8');
 const css=fs.readFileSync(__dirname+'/../../web/experience.css','utf8');
 const areas=['battle-hud','member-selection','battle-panel'].map(id=>{
  const rule=shell.match(new RegExp('#'+id+'\\s*\\{[^}]*?grid-area:\\s*([\\w-]+)'));
  assert.ok(rule,id+' must have a grid area');return rule[1];
 });
 assert.match(css,/#command-body\s*>\s*div\s*\{[^}]*display:\s*contents/,'the squad wrapper must expose both grid items');
 const widths=new Set();
 for(const [,template] of css.matchAll(/#command-body\s*\{[^}]*grid-template-areas:\s*([^;}]+)/g)){
  const rows=[...template.matchAll(/"([^"]+)"/g)].map(m=>m[1].trim().split(/\s+/));
  assert.deepEqual(new Set(rows.flat()),new Set(areas),'each command layout must place all three areas');
  assert.ok(rows.every(row=>row.length===rows[0].length));
  widths.add(rows[0].length);
 }
 assert.ok(widths.has(1)&&widths.has(2),'compact and wide command layouts');
}
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size,'DOM IDs must stay unique');
const nodes=new Map(),observers=[];
class Node {
 constructor(id,hidden=false){this.id=id;this.hidden=hidden;this.dataset={};this.attrs={};this.events={};this.textContent='';this.focusCount=0;this.scrollCount=0}
 addEventListener(name,fn){this.events[name]=fn}
 click(){this.onclick?.()}
 setAttribute(name,value){this.attrs[name]=value}
 focus(){this.focusCount++}
 scrollIntoView(){this.scrollCount++}
 showModal(){this.open=true}
 close(){this.open=false}
}
for(const match of html.matchAll(/<[^>]+\bid="([^"]+)"[^>]*>/g))nodes.set(match[1],new Node(match[1],/\bhidden\b/.test(match[0])));
const buttons=[],closes=[];
for(const match of html.matchAll(/<button[^>]+data-panel-(target|close)="([^"]+)"[^>]*>/g)){
 const button=new Node();button.dataset[match[1]==='target'?'panelTarget':'panelClose']=match[2];
 (match[1]==='target'?buttons:closes).push(button);
}
const panels=['technique-panel','command-panel','system-panel','chat-panel','minimap-panel','role-panel','bag-panel','pets-panel','npc-panel','storage-panel','shop-panel','pet-revive-panel','pet-synthesis-panel','starter-reward-panel','skill-learning-panel','quest-panel','world-map-panel'];
assert.deepEqual(buttons.map(b=>b.dataset.panelTarget).sort(),[...panels].sort());
assert.deepEqual(closes.map(b=>b.dataset.panelClose).sort(),[...panels].sort());
const $=id=>nodes.get(id);
let originalCalls=0;
const original=()=>originalCalls++;
for(const id of ['skills-toggle','npc-close','shop-close','pet-revive-close','starter-reward-cancel'])$(id).onclick=original;
const forbidden=()=>{throw Error('Shell must not make requests or invoke game commands')};
const documentEvents={};
let dragOpen=0,dragClose=0,mapOpens=0;
vm.runInNewContext(source,{
 window:{inventoryDragUI:{paint(){dragOpen++},close(){dragClose++}}},
 document:{getElementById:$,querySelectorAll:s=>s==='[data-panel-target]'?buttons:closes,addEventListener:(name,fn)=>{(documentEvents[name]??=[]).push(fn)},dispatchEvent:event=>{assert.equal(event.type,'world-map-open');mapOpens++}},
 MutationObserver:class {constructor(fn){this.fn=fn}observe(node){observers.push({node,fn:this.fn})}},
 Event:class {constructor(type){this.type=type}},
 fetch:forbidden,XMLHttpRequest:forbidden,EventSource:forbidden,WebSocket:forbidden
});
const mutate=id=>{for(const observer of observers)if(observer.node===$(id))observer.fn()};
const button=id=>buttons.find(b=>b.dataset.panelTarget===id);
const close=id=>closes.find(b=>b.dataset.panelClose===id);
for(const b of buttons){
 const p=$(b.dataset.panelTarget);assert.equal(p.hidden,true);
 b.events.click();assert.equal(p.hidden,false);assert.equal(b.attrs['aria-expanded'],'true');assert.equal(p.focusCount,1);
 close(p.id).events.click();assert.equal(p.hidden,true);assert.equal(b.attrs['aria-expanded'],'false');assert.equal(b.focusCount,1);
 assert.match($('panel-notice').textContent,/没有撤销/);
}
// Closing only the outer shell preserves pending text and inner menu state.
assert.equal(dragOpen,1);assert.equal(dragClose,1,'bag close invalidates only its unsent drag preview');
$('shop-purchase-status').textContent='正在等待服务器确认';$('shop-catalog').hidden=false;
button('shop-panel').events.click();close('shop-panel').events.click();
assert.equal($('shop-purchase-status').textContent,'正在等待服务器确认');assert.equal($('shop-catalog').hidden,false);
for(const [child,parent] of [['npc-dialog','npc-panel'],['starter-reward-preview','starter-reward-panel'],['quest-action-preview','quest-panel']]){
 $(parent).scrollTop=240;
 $(child).hidden=false;mutate(child);assert.equal($(parent).hidden,false);
 if(child==='quest-action-preview')assert.equal($(parent).scrollTop,0);
 close(parent).events.click();mutate(child);assert.equal($(parent).hidden,true,'ordinary repaint must not reopen a folded panel');
 $(child).hidden=true;mutate(child);$(child).hidden=false;mutate(child);assert.equal($(parent).hidden,false,'new preview/dialog stays reachable');
 close(parent).events.click();
}
// Repeated intentional map selection can reopen the same NPC, without sending dialogue.
for(let i=0;i<2;i++){
 $('npc-status').textContent='已选择NPC；靠近后点击“对话”。';mutate('npc-status');assert.equal($('npc-panel').hidden,false);close('npc-panel').events.click();
}
$('npc-status').textContent='连接变化，对话已失效。';mutate('npc-status');assert.equal($('npc-panel').hidden,true);
$('skills-panel').hidden=false;mutate('skills-panel');assert.equal($('skills-panel').focusCount,1);mutate('skills-panel');assert.equal($('skills-panel').focusCount,1);
for(const id of ['skills-toggle','npc-close','shop-close','pet-revive-close','starter-reward-cancel'])assert.equal($(id).onclick,original);
assert.equal(originalCalls,0);
let prevented=0;
const key=options=>{let stopped=false;const event={key:'y',target:{tagName:'BODY'},preventDefault(){prevented++},stopImmediatePropagation(){stopped=true},...options};for(const fn of documentEvents.keydown){fn(event);if(stopped)break}};
for(const target of [{tagName:'INPUT'},{tagName:'TEXTAREA'},{tagName:'SELECT'},{isContentEditable:true}])key({target});
for(const option of ['ctrlKey','altKey','metaKey','repeat','isComposing','defaultPrevented'])key({[option]:true});
assert.equal(prevented,0);assert.equal($('role-panel').hidden,true);
key({key:'Y'});assert.equal($('role-panel').hidden,false);assert.equal(prevented,1);
$('growth-status').textContent='等待服务器确认';
key({});assert.equal($('role-panel').hidden,true);assert.equal(prevented,2);
assert.equal($('growth-status').textContent,'等待服务器确认');
// U/T only expose the existing playable panels; input and pending work stay untouched.
for(const [letter,id] of [['u','bag-panel'],['t','pets-panel']]){
 const initial=prevented;assert.equal($(id).hidden,true);
 for(const target of [{tagName:'INPUT'},{tagName:'TEXTAREA'},{tagName:'SELECT'},{isContentEditable:true}])key({key:letter,target});
 for(const option of ['ctrlKey','altKey','metaKey','repeat','isComposing','defaultPrevented'])key({key:letter,[option]:true});
 assert.equal(prevented,initial);assert.equal($(id).hidden,true);
 key({key:letter.toUpperCase()});assert.equal($(id).hidden,false);assert.equal(button(id).attrs['aria-expanded'],'true');
 key({key:letter});assert.equal($(id).hidden,true);assert.equal(prevented,initial+2);
 assert.match($('panel-notice').textContent,/没有撤销/);
 assert.equal($('shop-purchase-status').textContent,'正在等待服务器确认');
 assert.equal(originalCalls,0);
}
// Even when localStorage is unavailable, layout changes work for this page.
const layout=$('change-window-keys');
assert.equal(layout.checked,false);
for(const alternate of [false,true,false]){
 layout.checked=alternate;layout.events.change();
 const inactive=prevented;
 for(const letter of alternate?'ytu':'chs')key({key:letter});
 assert.equal(prevented,inactive);
 const letters=alternate?'chi':'ytu';
 for(const [letter,id] of [[letters[0],'role-panel'],[letters[1],'pets-panel'],[letters[2],'bag-panel'],['n','minimap-panel'],['q','quest-panel']]){
  assert.equal(button(id).attrs['aria-keyshortcuts'],letter.toUpperCase());
  assert.match(button(id).textContent,new RegExp('（'+letter.toUpperCase()+'）'));
  assert.equal($(id).hidden,true);
  key({key:letter});assert.equal($(id).hidden,false);
  key({key:letter});assert.equal($(id).hidden,true);
 }
 const shortcut=alternate?'s':'i',calls=originalCalls;
 assert.equal($('skills-toggle').attrs['aria-keyshortcuts'],shortcut.toUpperCase());
 for(const extra of [{defaultPrevented:true},{keyCode:229},{ctrlKey:true},{altKey:true},{metaKey:true},{repeat:true},{isComposing:true},{target:{isContentEditable:true}}])key({key:shortcut,...extra});
 assert.equal(originalCalls,calls);
 key({key:shortcut});assert.equal(originalCalls,calls+1);
 assert.equal($('bag-panel').hidden,true);
}
// M controls the separate original world map; modal keys cannot trigger game panels.
const beforeMap=prevented;
key({key:'M'});assert.equal($('world-map-panel').open,true);assert.equal($('minimap-panel').hidden,true);
key({key:'y'});assert.equal($('role-panel').hidden,true);assert.equal(prevented,beforeMap+1);
key({key:'m',repeat:true});assert.equal($('world-map-panel').open,true);
key({key:'m'});assert.equal($('world-map-panel').open,false);assert.equal(prevented,beforeMap+2);
key({key:'m'});$('world-map-panel').events.cancel({preventDefault(){}});assert.equal($('world-map-panel').open,false);
assert.equal(mapOpens,3,'button and two M opens emit local pointer-release notification');
console.log('Play shell: both key layouts, M/N/Q, focus and modal guards, pending-state preservation, dialog/reward transitions, repeated NPC selection, skill visibility and original handlers passed; no game requests.');
