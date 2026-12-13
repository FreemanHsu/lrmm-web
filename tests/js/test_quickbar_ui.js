'use strict';
const assert=require('node:assert/strict');
const QuickbarUI=require('../../web/quickbar-ui.js');
class Node {
 constructor(tag,doc){this.tagName=tag.toUpperCase();this.ownerDocument=doc;this.children=[];this.events=new Map();this.attrs={};this.value='';this.textContent='';this.replacements=0;this.disabled=false}
 setAttribute(k,v){this.attrs[k]=v}
 appendChild(n){this.children.push(n);return n}
 replaceChildren(...rows){this.children=rows;this.replacements++}
 addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn)}
 removeEventListener(type,fn){this.events.get(type)?.delete(fn)}
 fire(type,opts={}){const e={target:this,prevented:0,preventDefault(){this.prevented++;this.defaultPrevented=true},...opts};for(const fn of this.events.get(type)||[])fn(e);return e}
}
class Document extends Node {constructor(){super('#document');this.ownerDocument=this}createElement(tag){return new Node(tag,this)}}
const skill=id=>({kind:'skill',id,caster:0}),item=id=>({kind:'item',id,caster:0});
const row=(b,label='测试来源',available=true)=>({...b,label,available});
function fixture(saved=new Map()){
 const doc=new Document(),element=doc.createElement('section'),calls=[],inputSources=[],writes=[];
 const state={context:{ready:true,identity:'角色一',token:'epoch1/stream1'},sources:[row(skill(1),'回避术'),row(item(3705),'MP药水')]};
 const storage={getItem:k=>saved.get(k)??null,setItem(k,v){saved.set(k,v);writes.push([k,v])}};
 const ui=new QuickbarUI({element,getContext:()=>state.context,getSources:()=>state.sources,onActivate:(b,source)=>{calls.push(b);inputSources.push(source);return {ok:true,message:'已打开预览'}},storage});
 return {doc,element,ui,state,storage,saved,calls,inputSources,writes,key:(key,opts={})=>doc.fire('keydown',{key,target:{tagName:'BODY'},...opts})};
}
// All ten F keys address precisely the active page. Repainting never invokes use.
{
 const f=fixture();f.state.sources=Array.from({length:20},(_,i)=>row(skill(i+1),'技能'+(i+1)));f.ui.paint();
 for(let i=0;i<20;i++)assert.equal(f.ui.bind(i,skill(i+1)),true);
 f.ui.page=0;f.ui.paint();
 for(let i=1;i<=10;i++){const before=f.calls.length;assert.equal(f.key('F'+i).prevented,1);assert.equal(f.calls.length,before+1);assert.deepEqual(f.calls.at(-1),skill(i));assert.equal(f.inputSources.at(-1),'function-key')}
 assert.equal(f.key('Tab').prevented,1);assert.equal(f.ui.page,1);
 for(let i=1;i<=10;i++){const before=f.calls.length;f.key('F'+i);assert.equal(f.calls.length,before+1);assert.deepEqual(f.calls.at(-1),skill(i+10));assert.equal(f.inputSources.at(-1),'function-key')}
 const before=f.calls.length;f.ui.slots[2].fire('click');assert.equal(f.calls.length,before+1);assert.deepEqual(f.calls.at(-1),skill(13));assert.equal(f.inputSources.at(-1),'pointer');
 f.ui.paint();assert.equal(f.calls.length,before+1);
 f.ui.pageButton.fire('click');assert.equal(f.ui.page,0);f.ui.destroy();
}
// Input source is a transient callback argument; defaults and accessible clicks preview.
{
 const f=fixture();f.ui.bind(0,item(3705));
 const original=JSON.stringify(f.ui.bindings),writes=f.writes.length;
 assert.equal(f.ui.activate(0),true);assert.equal(f.ui.activate(0,undefined),true);
 f.ui.slots[0].fire('click',{detail:0});f.ui.slots[0].fire('click',{detail:1});
 assert.deepEqual(f.inputSources,['pointer','pointer','pointer','pointer']);
 assert.equal(f.ui.activate(0,'pointer'),true);assert.equal(f.ui.activate(0,'function-key'),true);
 assert.equal(f.inputSources.at(-1),'function-key');
 const before=f.calls.length,note=f.ui.note;
 for(const source of [null,false,0,'','keyboard','Pointer','function-Key',{},['pointer'],new String('pointer')])assert.equal(f.ui.activate(0,source),false);
 assert.equal(f.calls.length,before);assert.equal(f.ui.note,note);
 assert.equal(JSON.stringify(f.ui.bindings),original);assert.equal(f.writes.length,writes);
 assert.deepEqual(JSON.parse(f.ui.dragPayload(item(3705))),{binding:item(3705),token:'epoch1/stream1'});
 assert.equal(f.ui.drop(1,JSON.stringify({binding:{...item(3705),source:'function-key'},token:'epoch1/stream1'})),false);
 assert.equal(f.ui.drop(1,JSON.stringify({binding:item(3705),token:'epoch1/stream1',source:'function-key'})),false);
 const help=f.element.children.at(-1).textContent;
 assert.match(help,/当前唯一成员/);assert.match(help,/支持直用的普通 HP\/MP 药对当前唯一成员使用1件/);assert.match(help,/满值仍消耗/);assert.match(help,/鼠标.*预览/);assert.match(help,/其余物品与技能进入选择/);
 f.ui.destroy();
}
// Item F1/F10 on both pages retain focus/IME/repeat guards before any callback.
{
 const f=fixture();for(const index of [0,9,10,19])f.ui.bind(index,item(3705));
 for(const page of [0,1]){
  f.ui.page=page;f.ui.paint();
  for(const key of ['F1','F10']){
   const before=f.calls.length;
   for(const opts of [{repeat:true},{isComposing:true},{keyCode:229},{shiftKey:true},{ctrlKey:true},{altKey:true},{metaKey:true},{defaultPrevented:true},{target:{tagName:'INPUT'}},{composedPath:()=>[{tagName:'SPAN'},{isContentEditable:true}]}])assert.equal(f.key(key,opts).prevented,0);
   assert.equal(f.calls.length,before);assert.equal(f.key(key).prevented,1);
   assert.equal(f.calls.length,before+1);assert.deepEqual(f.calls.at(-1),item(3705));assert.equal(f.inputSources.at(-1),'function-key');
  }
 }
 f.ui.destroy();
}
// The component displays the synchronous adapter message, never infers confirmation.
{
 const f=fixture();f.ui.bind(0,item(3705));
 f.ui.onActivate=()=>({ok:true,message:'已提交，等待服务器结果。'});
 assert.equal(f.ui.activate(0,'function-key'),true);assert.equal(f.ui.status.textContent,'已提交，等待服务器结果。');
 f.ui.onActivate=()=>({ok:false,message:'请先选择唯一成员。'});
 assert.equal(f.ui.activate(0,'function-key'),false);assert.equal(f.ui.status.textContent,'请先选择唯一成员。');
 for(const result of [null,{ok:1,message:'已确认'},{ok:true,message:'已确认',extra:true},Promise.resolve({ok:true,message:'已确认'})]){
  f.ui.onActivate=()=>result;assert.equal(f.ui.activate(0,'function-key'),false);assert.doesNotMatch(f.ui.status.textContent,/已确认/);
 }
 f.ui.onActivate=()=>{throw Error('adapter failure')};assert.equal(f.ui.activate(0,'function-key'),false);assert.doesNotMatch(f.ui.status.textContent,/已确认/);f.ui.destroy();
}
// Keyboard editing, modifiers, IME, already handled keys and held keys keep focus.
{
 const f=fixture();f.ui.bind(0,skill(1));
 for(const key of ['F1','F10','Tab']){
  for(const target of [{tagName:'INPUT'},{tagName:'TEXTAREA'},{tagName:'SELECT'},{isContentEditable:true}])assert.equal(f.key(key,{target}).prevented,0);
  for(const field of ['shiftKey','ctrlKey','altKey','metaKey','repeat','isComposing','defaultPrevented'])assert.equal(f.key(key,{[field]:true}).prevented,0);
  assert.equal(f.key(key,{keyCode:229}).prevented,0);
  assert.equal(f.key(key,{composedPath:()=>[{tagName:'SPAN'},{isContentEditable:true}]}).prevented,0);
 }
 for(const key of ['F0','F11','f1','y','i','Enter'])assert.equal(f.key(key).prevented,0);
 assert.equal(f.calls.length,0);assert.equal(f.ui.page,0);
 for(const target of [{tagName:'BUTTON'},{tagName:'A'},f.ui.bindButton,f.ui.clearButton])assert.equal(f.key('Tab',{target}).prevented,0);
 assert.equal(f.key('Tab',{target:f.ui.slots[0]}).prevented,1);assert.equal(f.ui.page,1);
 assert.equal(f.key('Tab',{target:f.ui.pageButton}).prevented,1);assert.equal(f.ui.page,0);
 assert.equal(f.key('Tab',{target:{tagName:'CANVAS'}}).prevented,1);assert.equal(f.ui.page,1);f.ui.page=0;f.ui.paint();
 f.state.context.ready=false;assert.equal(f.key('F1').prevented,0);assert.equal(f.ui.bind(0,item(3705)),false);assert.equal(f.ui.clearSlot(0),false);assert.deepEqual(f.ui.bindings[0],skill(1));
 f.ui.destroy();
}
// Accessible selects, empty-slot selection, right-click and clear button remain local.
{
 const f=fixture();assert.equal(f.ui.sourceSelect.attrs['aria-label'],'快捷栏绑定来源');
 f.ui.slots[4].fire('click');assert.equal(f.ui.selected,4);assert.equal(f.calls.length,0);
 f.ui.sourceSelect.value='item:3705:0';f.ui.sourceSelect.fire('change');f.ui.bindButton.fire('click');assert.deepEqual(f.ui.bindings[4],item(3705));
 f.ui.targetSelect.value='16';f.ui.targetSelect.fire('change');assert.equal(f.ui.page,1);assert.equal(f.ui.selected,16);f.ui.bindButton.fire('click');
 assert.deepEqual(f.ui.bindings[16],item(3705));assert.equal(f.ui.slots[6].fire('contextmenu').prevented,1);assert.equal(f.ui.bindings[16],null);assert.deepEqual(f.ui.bindings[4],item(3705));
 f.ui.targetSelect.value='4';f.ui.targetSelect.fire('change');f.ui.clearButton.fire('click');assert.equal(f.ui.bindings[4],null);assert.equal(f.calls.length,0);
 f.ui.destroy();
}
// Zero count, total source absence and later replenishment preserve the item ID.
{
 const f=fixture();f.ui.bind(0,item(3705));const saved=f.saved.values().next().value;
 f.state.sources=[row(item(3705),'MP药水',false)];f.ui.paint();f.ui.slots[0].fire('click');assert.equal(f.calls.length,0);assert.deepEqual(f.ui.bindings[0],item(3705));assert.match(f.ui.slots[0].textContent,/暂不可用/);
 f.state.sources=[];f.ui.paint();f.key('F1');assert.equal(f.calls.length,0);assert.equal(f.saved.values().next().value,saved);
 f.state.sources=[row(item(3705),'MP药水（新槽）')];f.ui.paint();f.key('F1');assert.deepEqual(f.calls,[item(3705)]);f.ui.destroy();
}
// Repaint leaves source option DOM and current select values stable when unchanged.
{
 const f=fixture();f.ui.sourceSelect.value='item:3705:0';f.ui.sourceSelect.fire('change');const first=f.ui.sourceSelect.children[0],count=f.ui.sourceSelect.replacements,slots=[...f.ui.slots];
 for(let i=0;i<20;i++)f.ui.paint();assert.equal(f.ui.sourceSelect.replacements,count);assert.equal(f.ui.sourceSelect.children[0],first);assert.equal(f.ui.sourceSelect.value,'item:3705:0');assert.deepEqual(f.ui.slots,slots);f.ui.destroy();
}
// Character identity separation and reconnect/reload persistence, with no token stored.
{
 const f=fixture();f.ui.bind(0,skill(1));f.ui.note='请点击目标';
 f.state.context.token='epoch2/stream1';f.ui.paint();
 assert.equal(f.ui.note,'');assert.deepEqual(f.ui.bindings[0],skill(1));
 f.ui.note='请再次选择';f.state.context.ready=false;f.ui.paint();assert.equal(f.ui.note,'');
}
{
 const f=fixture();f.ui.bind(0,skill(1));f.state.context={ready:true,identity:'角色二',token:'epoch2/stream1'};f.ui.paint();assert.equal(f.ui.bindings[0],null);f.ui.bind(0,item(3705));
 f.state.context={ready:false,identity:'角色一',token:'epoch3/stream1'};f.ui.paint();assert.deepEqual(f.ui.bindings[0],skill(1));assert.equal(f.ui.slots[0].disabled,true);
 f.state.context.ready=true;f.ui.paint();f.key('F1');assert.deepEqual(f.calls,[skill(1)]);
 assert.equal(f.saved.size,2);for(const [k,v] of f.saved){assert.match(k,/^lrmm\.quickbar\.v1:/);assert.deepEqual(Object.keys(JSON.parse(v)),['version','bindings']);assert.doesNotMatch(v,/epoch|stream|label|token|source|function-key|pointer/)}
 const reload=fixture(f.saved);assert.deepEqual(reload.ui.bindings[0],skill(1));reload.ui.destroy();f.ui.destroy();
}
// Context changes between paint and action reject the stale action, then re-render.
{
 const f=fixture();f.ui.bind(0,skill(1));f.state.context.token='epoch2/stream1';f.key('F1');assert.equal(f.calls.length,0);f.key('F1');assert.equal(f.calls.length,1);
 f.state.context.identity='角色二';f.ui.slots[0].fire('click');assert.equal(f.calls.length,1);assert.equal(f.ui.bindings[0],null);f.ui.destroy();
}
// Defensive local storage: schema, nested duplicate keys, lengths, read/write failures.
{
 const valid={version:1,bindings:Array(20).fill(null)};valid.bindings[0]=skill(1);
 const bad=[null,[],{...valid,extra:0},{...valid,version:2},{...valid,bindings:[]},{...valid,bindings:valid.bindings.map((b,i)=>i===0?{...b,slot:1}:b)},{...valid,bindings:valid.bindings.map((b,i)=>i===0?{...b,caster:1}:b)}].map(JSON.stringify);
 bad.push('{',' '.repeat(8192),JSON.stringify(valid).replace('"version":1','"version":0,"version":1'),JSON.stringify(valid).replace('"id":1','"id":1,"\\u0069d":1'));
 for(const raw of bad){const f=fixture(new Map([[QuickbarUI.STORAGE_PREFIX+encodeURIComponent('角色一'),raw]]));assert.equal(f.ui.bindings.every(b=>b===null),true);assert.match(f.ui.status.textContent,/读取失败/);f.ui.destroy()}
 const f=fixture();f.storage.setItem=()=>{throw Error('QuotaExceededError')};assert.equal(f.ui.bind(0,skill(1)),true);assert.match(f.ui.status.textContent,/保存失败/);f.key('F1');assert.equal(f.calls.length,1);
 f.storage.getItem=()=>{throw Error('SecurityError')};f.state.context.identity='角色二';f.ui.paint();assert.match(f.ui.status.textContent,/读取失败/);f.ui.destroy();
 const doc=new Document(),ui=new QuickbarUI({element:doc.createElement('div'),getContext:()=>({ready:true,identity:'a',token:'b'}),getSources:()=>[],onActivate:()=>{},storage:null});assert.match(ui.status.textContent,/读取失败/);ui.destroy();
}
// Drag copy is exact, bounded, current-token and current-source only.
{
 const f=fixture(),mime=QuickbarUI.MIME;f.ui.bind(0,skill(1));const payload=f.ui.dragPayload(skill(1));assert.deepEqual(JSON.parse(payload),{binding:skill(1),token:'epoch1/stream1'});
 let transferred;const dt={types:[mime],setData(type,data){assert.equal(type,mime);transferred=data},getData:()=>payload};
 f.ui.slots[0].fire('dragstart',{dataTransfer:dt});assert.equal(transferred,payload);assert.equal(dt.effectAllowed,'copy');assert.equal(f.ui.slots[1].fire('dragover',{dataTransfer:dt}).prevented,1);
 f.ui.slots[1].fire('drop',{dataTransfer:dt});assert.deepEqual(f.ui.bindings[0],skill(1));assert.deepEqual(f.ui.bindings[1],skill(1));
 const malformed=[{binding:{...skill(1),extra:1},token:'epoch1/stream1'},{binding:skill(1),token:'old'},{binding:skill(1),token:'epoch1/stream1',extra:true},{binding:{...skill(1),caster:1},token:'epoch1/stream1'},{binding:item(65536),token:'epoch1/stream1'},{binding:skill(2),token:'epoch1/stream1'}].map(JSON.stringify);
 malformed.push('{','x'.repeat(513),payload.replace('"token":','"token":"bad","token":'),payload.replace('"id":1','"id":2,"id":1'));
 for(const raw of malformed){assert.equal(f.ui.drop(2,raw),false);assert.equal(f.ui.bindings[2],null)}
 const before=f.writes.length;f.ui.slots[2].fire('drop',{dataTransfer:{types:['text/plain'],getData:()=>payload}});assert.equal(f.writes.length,before);
 f.state.context.token='epoch2/stream1';f.ui.paint();assert.equal(f.ui.drop(2,payload),false);
 f.state.sources=[row(skill(1),'未学',false)];f.ui.paint();assert.equal(f.ui.dragPayload(skill(1)),null);assert.equal(f.ui.slots[0].fire('dragstart',{dataTransfer:dt}).prevented,1);
 f.state.context.token='汉'.repeat(170);f.state.sources=[row(skill(1))];f.ui.paint();assert.equal(f.ui.dragPayload(skill(1)),null);assert.equal(f.ui.drop(2,JSON.stringify({binding:skill(1),token:f.state.context.token})),false);
 assert.equal(f.calls.length,0);f.ui.destroy();
}
// Invalid or ambiguous providers never enable a binding; caster 1 is not coerced.
{
 const f=fixture();f.ui.bind(0,skill(1));
 for(const sources of [[row({...skill(1),caster:1})],[row(skill(1)),row(skill(1))],[{...row(skill(1)),available:1}],[{...row(skill(1)),extra:'x'}]]){f.state.sources=sources;f.ui.paint();f.key('F1');assert.equal(f.calls.length,0);assert.equal(f.ui.dragPayload(skill(1)),null)}
 f.ui.destroy();
}
// Explicit skill pruning has the original empty/level-zero scope; absence alone does not prune.
{
 const f=fixture();f.state.sources.push(row(skill(2)));f.ui.paint();f.ui.bind(0,skill(1));f.ui.bind(1,skill(2));f.ui.bind(2,item(3705));f.state.sources=[];f.ui.paint();assert.deepEqual(f.ui.bindings.slice(0,3),[skill(1),skill(2),item(3705)]);
 assert.equal(f.ui.clearSkills([1]),true);assert.deepEqual(f.ui.bindings.slice(0,3),[null,skill(2),item(3705)]);assert.equal(f.ui.clearSkills(['2']),false);assert.equal(f.ui.clearSkills(),true);assert.deepEqual(f.ui.bindings.slice(0,3),[null,null,item(3705)]);f.ui.destroy();
}
// No DOM injection, and each mounted instance removes its single keyboard listener.
{
 const f=fixture();f.state.sources=[row(skill(1),'<img src=x onerror=boom>')];f.ui.paint();assert.equal(f.ui.sourceSelect.children[0].textContent,'<img src=x onerror=boom>');assert.equal(f.doc.events.get('keydown').size,1);
 f.ui.bind(0,skill(1));f.ui.destroy();f.ui.destroy();assert.equal(f.doc.events.get('keydown').size,0);assert.equal(f.element.children.length,0);assert.equal(f.key('F1').prevented,0);assert.equal(f.calls.length,0);
 const source=require('node:fs').readFileSync(__dirname+'/../../web/quickbar-ui.js','utf8');assert.doesNotMatch(source,/innerHTML|fetch\s*\(|XMLHttpRequest|WebSocket|setInterval|querySelectorAll/);
}
console.log('Quickbar UI: transient pointer/function-key sources, strict/default source handling, synchronous status, two-page F keys, focus guards, explicit local editing, item restoration, identity persistence, storage failures, strict drag payloads, skill prune scope and lifecycle passed; no game requests.');
