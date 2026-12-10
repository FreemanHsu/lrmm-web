'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const listeners=[],els=new Map();let showCount=0,closeCount=0;
function el(id){if(!els.has(id))els.set(id,{id,hidden:true,open:false,dataset:{},textContent:'',listeners:{},addEventListener(k,f){this.listeners[k]=f},setAttribute(k,v){this[k]=v},focus(){},scrollIntoView(){},showModal(){this.open=true;showCount++},close(){this.open=false;closeCount++}});return els.get(id)}
const button=el('world-map-toggle');button.dataset.panelTarget='world-map-panel';const close=el('map-close');close.dataset.panelClose='world-map-panel';
let mapOpened=0;const doc={dispatchEvent(e){assert.equal(e.type,"world-map-open");mapOpened++},getElementById:el,querySelectorAll:s=>s==='[data-panel-target]'?[button]:s==='[data-panel-close]'?[close]:[],addEventListener:(k,f,capture)=>listeners.push({k,f,capture:!!capture})};
vm.runInNewContext(fs.readFileSync('web/play-shell.js','utf8'),{document:doc,Event:class{constructor(type){this.type=type}},window:{},MutationObserver:class{observe(){}},Map});
function key(key,extra={}){const e={key,target:{tagName:'BUTTON'},preventDefault(){this.defaultPrevented=true},stopImmediatePropagation(){this.stopped=true},...extra};for(const h of [...listeners.filter(x=>x.capture),...listeners.filter(x=>!x.capture)]){if(e.stopped)break;h.f(e)}return e}
key('m');assert(el('world-map-panel').open);assert.equal(button['aria-expanded'],'true');
assert(key('i').stopped);assert(key('F1').stopped);assert(key('y').stopped);assert(key('Tab').stopped);assert.equal(key('Tab').defaultPrevented,undefined);
key('m');assert.equal(el('world-map-panel').open,false);assert.equal(showCount,1);assert.equal(closeCount,1);
for(const extra of [{target:{tagName:'INPUT'}},{target:{isContentEditable:true}},{isComposing:true},{repeat:true},{ctrlKey:true},{altKey:true},{metaKey:true}]){key('m',extra);assert.equal(el('world-map-panel').open,false)}
button.listeners.click();assert(el('world-map-panel').open);el('world-map-panel').listeners.cancel({preventDefault(){}});assert.equal(el('world-map-panel').open,false);assert.equal(button['aria-expanded'],'false');
const source=fs.readFileSync('web/world-player.js','utf8');let mutations=0,dragging;
for(const kind of ['pointerdown','pointermove','pointerup']){
 const line=source.split('\n').find(x=>x.startsWith("canvas.addEventListener('"+kind+"'"));assert(line);
 let handler;const c={canvas:{addEventListener:(name,f)=>handler=f},el:()=>({open:true}),dragging:{start:{x:1,y:1}},pointer(){mutations++;throw Error('pointer reached')},travelGeneration:0};vm.createContext(c);vm.runInContext(line,c);handler({});assert.equal(c.dragging,null);assert.equal(mutations,0);
}
assert.equal(mapOpened,2);
let openHandler;const state={document:{addEventListener:(k,f)=>openHandler=f},dragging:{pointerId:7},hover:{x:1},canvas:{hasPointerCapture:id=>id===7,releasePointerCapture:id=>assert.equal(id,7)}};vm.createContext(state);vm.runInContext(source.split('\n').find(x=>x.startsWith("document.addEventListener('world-map-open'")),state);openHandler();assert.equal(state.dragging,null);assert.equal(state.hover,null);
console.log('PASS shell modal/M/filter/cancel and three actual pointer gates; pure DOM mocks, no browser');
