'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
function fixture(){
 const calls=[],item=(slot,id=3705,option=0)=>({slot,item:id,count:2,option,option_level:0,duration:0,synergy:0,synergy_level:0});
 const w={map:'057',player:{name:'TEST',type:0},skills_snapshot_complete:true,skills:[{skill:1,level:2},{skill:2,level:1},{skill:6,level:5}],inventory:{pocket:{3:item(3)}},consumable_capabilities:{profiles:[{item:3705,target:3,quantity:1,stat:'mp'}]}};
 const view={liveWorld:w,live:{ready:true,epoch:1,generation:1},selfEvasionGate:()=>''};
 const panel={world:w,ready:true,busy:false,selected:false,open(v){calls.push(['openSkill',v])},selectSelf(){this.selected=true;calls.push(['healSelect']);return true}};
 const self={busy:false,available:()=>w.skills.filter(r=>[1,2,3,7].includes(r.skill)&&r.level>0),paint(){},gate:()=>'',select(){this.busy=true;calls.push(['effectSelect',this.selectedKey]);return true}};
 const game={world:w,skillPanel:panel,selectInventory(slot){this.inventorySelection={source_slot:slot,expected:structuredClone(w.inventory.pocket[slot])};calls.push(['itemSelect',slot])}};
 const element={},bag={hidden:true},button={click(){bag.hidden=false;calls.push(['openBag'])}};
 const document={addEventListener(){},removeEventListener(){},querySelectorAll:()=>[],getElementById:id=>id==='bag-panel'?bag:null,querySelector:()=>button};
 class QuickbarUI{constructor(options){this.options=options;this.clear=[]}paint(){}clearSkills(ids){this.clear.push(ids)}destroy(){}dragPayload(){return null}}
 const window={QuickbarUI,gameplay:game,selfEvasionUI:self,SkillCatalog:{entries:{}},GAME_CATALOG:{items:{}},SkillPanel:{canCast:()=>panel.ready&&!panel.busy}};
 const context={window,document,location:{origin:'http://127.0.0.1:18800'},structuredClone,fetch(){throw Error('forbidden network')}};
 vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/quickbar-integration.js','utf8'),context);
 const adapter=new window.QuickbarIntegration(view,element);
 return {adapter,w,view,calls,window,self,panel,game,item};
}
{
 const f=fixture(),b={kind:'skill',id:2,caster:0};
 assert.equal(f.adapter.activate(b).ok,true);assert.deepEqual(f.calls,[['openSkill',true],['effectSelect','2:1']]);
 assert.equal(f.adapter.activate(b).ok,false);assert.equal(f.calls.length,2,'repeat cannot replace pending preview');
}
{
 const f=fixture();f.self.gate=()=> 'MP不足';assert.equal(f.adapter.activate({kind:'skill',id:1,caster:0}).ok,false);assert.equal(f.calls.length,0);
 f.self.gate=()=>'';f.view.live.ready=false;assert.equal(f.adapter.activate({kind:'skill',id:1,caster:0}).ok,false);assert.equal(f.calls.length,0);
}
{
 const f=fixture();assert.equal(f.adapter.activate({kind:'skill',id:6,caster:0}).ok,true);assert.equal(f.panel.selected,true);assert.deepEqual(f.calls,[['openSkill',true],['healSelect']]);
}
{
 const f=fixture(),b={kind:'item',id:3705,caster:0};f.w.inventory.pocket={9:f.item(9),1:f.item(1)};
 assert.equal(f.adapter.activate(b).ok,true);assert.equal(f.game.inventorySelection.source_slot,1);
 delete f.w.inventory.pocket[1];assert.equal(f.adapter.activate(b).ok,true);assert.equal(f.game.inventorySelection.source_slot,9,'fresh ID resolution after source moved');
 f.w.inventory.pocket[0]=f.item(0,3705,1);
 assert.equal(f.adapter.sources().find(x=>x.kind==='item').available,false);
 assert.equal(f.adapter.activate(b).ok,false,'do not skip modified first same-ID stack');
 f.w.inventory.pocket={};assert.equal(f.adapter.activate(b).ok,false);assert.equal(f.adapter.sources().find(x=>x.kind==='item').available,false);
 f.w.inventory.pocket[7]=f.item(7);assert.equal(f.adapter.activate(b).ok,true);
}
{
 const f=fixture();f.game.selectInventory=slot=>{f.game.inventorySelection={source_slot:slot,expected:structuredClone(f.w.inventory.pocket[slot])};f.view.live.generation++};
 assert.equal(f.adapter.activate({kind:'item',id:3705,caster:0}).ok,false,'stream change invalidates selection');
 assert.equal(f.calls.length,0,'no panel action on stale selection');
}
{
 const f=fixture();f.view.selfEvasionGate=()=> '已有操作';assert.equal(f.adapter.activate({kind:'item',id:3705,caster:0}).ok,false);assert.equal(f.calls.length,0);
}
{
 const f=fixture();f.adapter.paint();assert.deepEqual(f.adapter.ui.clear,[]);
 f.w.skills=[{skill:1,level:0},{skill:2,level:1}];f.adapter.paint();assert.equal(JSON.stringify(f.adapter.ui.clear), '[[1]]');
 f.w.skills=[];f.adapter.paint();assert.equal(f.adapter.ui.clear.at(-1),null);
 f.view.live.ready=false;const n=f.adapter.ui.clear.length;f.adapter.paint();assert.equal(f.adapter.ui.clear.length,n,'incomplete/offline state cannot erase preferences');
}
{
 const f=fixture(),binding={kind:'skill',id:8,caster:0};f.w.skills.push({skill:8,level:5});
 assert.equal(f.adapter.sources().some(x=>x.id===8&&x.kind==='skill'),false);
 const fire={busy:false,capability:{skill:8,level:5},getProfile(){return this.capability},gate:()=>'',select(){this.busy=true;f.calls.push(['fireballSelect']);return true}};f.window.fireballUI=fire;
 assert.equal(f.adapter.activate(binding).ok,true);assert.deepEqual(f.calls,[['openSkill',true],['fireballSelect']]);
 assert.equal(f.adapter.activate(binding).ok,false);assert.equal(f.calls.length,2);
 fire.busy=false;fire.gate=()=> '请选择目标';f.calls.length=0;
 assert.equal(f.adapter.activate(binding).ok,false);assert.deepEqual(f.calls,[['openSkill',true]]);
 f.w.skills.find(x=>x.skill===8).level=4;assert.equal(f.adapter.sources().some(x=>x.id===8&&x.kind==='skill'),false);
 fire.capability.level=4;assert.equal(f.adapter.sources().some(x=>x.id===8&&x.kind==='skill'),true,'same binding follows current verified learned level');
 fire.capability=null;assert.equal(f.adapter.sources().some(x=>x.id===8&&x.kind==='skill'),false,'incomplete configuration hides stale level');
}
console.log('Quickbar integration: guarded zero-POST skill/item selection, first same-ID stack, context change and bounded skill clearing passed');

for(const [skill,max,name] of [[8,5,'fireballUI'],[4,6,'monsterStunUI'],[9,5,'ownerWeakenUI'],[10,5,'ownerBindUI']]){
 for(let level=1;level<=max;level++){
  const f=fixture();f.w.skills=[{skill,level}];let chosen=0;
  const ui={busy:false,getProfile:()=>({skill,level}),gate:()=>'',select(){chosen++;return true}};f.window[name]=ui;
  assert.equal(f.adapter.sources().filter(x=>x.kind==='skill'&&x.id===skill).length,1);
  assert.equal(f.adapter.activate({kind:'skill',id:skill,caster:0}).ok,true);assert.equal(chosen,1);
  ui.getProfile=()=>({skill,level:level===max?1:level+1});assert.equal(f.adapter.sources().some(x=>x.id===skill),false);
 }
}
console.log('Target skill family quickbar: all21 current-level entries, stale/mismatched configuration and zero-transport selection passed');
