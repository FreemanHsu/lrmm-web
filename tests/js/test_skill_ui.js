'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Node {
 constructor(){this.children=[];this.dataset={};this.hidden=true;this.textContent=''}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
 set innerHTML(_){throw Error('Skill text must not become HTML')}
}
const nodes=new Map(),handlers={};
global.document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)},createElement(){return new Node()},addEventListener(k,fn){handlers[k]=fn}};
global.window={SkillCatalog:{entries:{6:{name:'<img src=x>',description:'原文@<script>literal</script>'}}}};
for(const name of ['skill-ui','gameplay-ui','live-connection'])vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8'));
const $=id=>document.getElementById(id);
(async()=>{
 const panel=new window.SkillPanel(),world={skills:[],skill_points:null,skills_snapshot_complete:false,player:{stats:Array(14).fill(0)},pets:{},entities:{}};
 const u=Object.create(window.GameplayUI.prototype),c=new window.LiveConnection(()=>{},()=>{},()=>{},e=>u.event(e));
 c.ready=true;c.epoch=7;let posts=0;c.post=()=>posts++;
 Object.assign(u,{world,v:{live:c},paint(){panel.paint(this.world,c.ready)}});
 panel.paint(world,true);assert.match($('skills-status').textContent,/等待/);assert.equal($('skills-list').children.length,0);
 let id=0;const event=patch=>c.event({id:++id,epoch:7,type:'skills_state',skills:[{skill:6,level:0,allocated_sp:70},{skill:30,level:1,allocated_sp:65535}],skill_points:90,complete:true,...patch});
 await event();assert.match($('skills-points').textContent,/90/);assert.equal($('skills-list').children.length,2);
 const first=$('skills-list').children[0];assert.match(first.children[0].textContent,/<img src=x> · 等级 0/);assert.equal(first.children[1].textContent,'原文@<script>literal</script>');
 assert.match($('skills-list').children[1].children[0].textContent,/技能 30/);
 const original=JSON.stringify(world);for(const epoch of [6,8])await event({epoch,skills:[]});assert.equal(JSON.stringify(world),original);
 await c.event({id:++id,epoch:7,type:'skills_state',complete:true,skills:[],skill_points:0},c.generation-1);assert.equal(JSON.stringify(world),original);
 await c.event({id:++id,epoch:7,type:'vitals',actor_kind:3,index:11,value:432});assert.equal(world.player.stats[11],432);assert.equal($('skills-mp').textContent,'角色 MP 432');
 const key=patch=>{let prevented=false;handlers.keydown({key:'i',preventDefault(){prevented=true},target:{closest(){return null}},...patch});return prevented};
 assert.equal(key({}),true);assert.equal($('skills-panel').hidden,false);assert.equal($('skills-toggle')['aria-expanded'],'true');
 for(const patch of [{defaultPrevented:true},{keyCode:229},{repeat:true},{ctrlKey:true},{altKey:true},{metaKey:true},{isComposing:true},{target:{closest(){return {}}}},{key:'x'}]){assert.equal(key(patch),false);assert.equal($('skills-panel').hidden,false)}
 $('skills-toggle').onclick();assert.equal($('skills-panel').hidden,true);
 $('skills-toggle').hasAttribute=name=>name==='aria-keyshortcuts';
 assert.equal(key({}),false);assert.equal($('skills-panel').hidden,true,'shell handles I when present');
 await event({complete:false,skills:[],skill_points:null});assert.equal($('skills-list').children.length,0);assert.match($('skills-status').textContent,/等待/);
 await event({skills:[],skill_points:0});assert.match($('skills-status').textContent,/没有角色技能/);assert.match($('skills-points').textContent,/0/);
 panel.paint(null,false);assert.equal($('skills-list').children.length,0);assert.equal($('skills-mp').textContent,'角色 MP —');assert.equal(posts,0);
 console.log('Skills UI: authoritative list/points/MP, literal text, epoch/stream isolation, zero skills and safe I shortcut; no commands');
})().catch(error=>{console.error(error);process.exitCode=1});
