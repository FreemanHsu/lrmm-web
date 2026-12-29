/* Optional assistance for one active, explicitly ordered fight. It never
   selects a monster, sends an attack order, or stores a preference. */
(function(root){
'use strict';
const alive=p=>p?.place==='team'&&(p.effective_hp??p.hp)>0;
function order(w,pet,skill,potion){
 const g=w.game,hp=w.player.stats.hp;
 if(g.skills.casting||hp<=0||g.rest||!g.target)return null;
 if(potion&&(!g.solo||g.solo==='hero')&&hp*5<g.max_hp*2){
  const pick=kind=>g.bag?.find(i=>i.kind===kind&&i.id&&i.qty>0);
  const item=pick(4338)||pick(8344);
  if(item)return ['use',{target:item.id,mode:'auto'}];
 }
 if(g.solo==='hero')return null;
 const row=g.skills.rows.find(r=>r.key===skill&&r.pet&&r.level>0);
 if(!row||!alive(pet)||row.remaining_ms||row.remaining||(pet.effective_mp??pet.mp)<row.mp)return null;
 if(row.key==='pet_mend'&&(pet.effective_hp??pet.hp)>=(pet.effective_max_hp??pet.max_hp))return null;
 const fields={key:row.key,other:pet.id,mode:'auto'};
 if(row.enemy)fields.target=g.target;
 return ['cast',fields];
}
class Assist {
 constructor(game,ui,panel){
  this.game=game;
  const {make,line}=ui;
  const toggle=(id,text)=>{
   const node=make('input',id),label=make('label');
   node.type='checkbox';node.checked=false;label.append(node,text);
   node.onchange=()=>this.arm();
   return [node,label];
  };
  const [med,medLabel]=toggle('assist-potion','低于 40% 自动补血');
  const [pet,petLabel]=toggle('assist-pet','自动宠技');
  this.med=med;this.pet=pet;
  this.skill=make('select','assist-skill');
  this.skill.setAttribute('aria-label','选择已学宠技');
  this.skill.onchange=()=>this.clear();
  this.note=make('small','assist-note');
  panel.append(line(medLabel),line(petLabel,this.skill),this.note);
  this.last=-1;this.until=0;
  this.clear();
  game.monsters.addEventListener('change',()=>this.clear());
  game.pets.list.addEventListener('change',()=>this.clear());
  game.panel.addEventListener('pointerdown',()=>this.manual(),true);
  // Also catch keyboard activation and commands dispatched through the
  // scene. A refused command need not produce a new target or a snapshot.
  game.panel.addEventListener('click',e=>{
   const button=e.target.closest?.('button');
   if(['battle-stop','battle-attack','game-rest','pet-attack','pet-follow'].includes(button?.id))this.disarm();
  },true);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)this.clear()});
 }
 clear(newEntry=false){
  if(newEntry){
   this.last=-1;this.until=0;this.keys=null;
   this.skill.replaceChildren();
  }
  clearTimeout(this.timer);this.timer=null;
  this.lock=null;this.med.checked=this.pet.checked=false;
  this.note.textContent='仅限当前战斗，换目标即关闭。优先大红，其次小红。';
 }
 disarm(){
  if(!this.lock)return;
  this.clear();
  this.note.textContent='自动协助已关闭。请核对当前战斗后再手动开启。';
 }
 manual(){
  clearTimeout(this.timer);this.timer=null;
  this.until=performance.now()+1200;
 }
 current(){
  const game=this.game,{net,w}=game,g=w?.game;
  if(!net.connected||!net.state?.ready||document.hidden||!g?.target||g.rest||
     !net.gameOp||w.player.stats.hp<=0||game.enemy()?.id!==g.target)return null;
  const p=game.pets.selected();
  if(this.pet.checked&&(!alive(p)||!this.skill.value||g.solo&&g.solo!==p.id))return null;
  return {generation:net.generation,entry:net.state.entry_generation,map:w.map,target:g.target,
          solo:g.solo,pet:this.pet.checked?p.id:'',skill:this.pet.checked?this.skill.value:''};
 }
 arm(){
  if(!this.med.checked&&!this.pet.checked)return this.clear();
  this.lock=this.current();
  if(!this.lock){
   this.clear();
   this.note.textContent='请先主动攻击所选目标。自动宠技还需选择存活的出战宠物和已学宠技。';
   return;
  }
  this.note.textContent='仅本次战斗生效，手动操作优先。取消勾选即可停用。';
  this.sync();
 }
 matches(){
  const live=this.current();
  return !!live&&!!this.lock&&Object.keys(this.lock).every(k=>live[k]===this.lock[k]);
 }
 sync(){
  const choices=this.game.w.game.skills.rows.filter(r=>r.pet&&r.level>0);
  const keys=choices.map(s=>s.key).join(',');
  if(this.keys!==keys){
   const prev=this.skill.value;
   this.keys=keys;
   this.skill.replaceChildren(...choices.map(r=>new Option(r.name,r.key)));
   if(choices.some(r=>r.key===prev))this.skill.value=prev;
   this.pet.disabled=this.skill.disabled=!choices.length;
  }
  if(!this.lock)return;
  if(!this.matches())return this.clear();
  if(!this.timer)this.timer=setTimeout(()=>{this.timer=null;this.send()},Math.max(180,this.until-performance.now()));
 }
 send(){
  if(!this.matches())return this.clear();
  const {net,w,pets}=this.game,g=w.game;
  if(net.busy||net.gameOp.id||this.game.npcs?.desk?.modal||performance.now()<this.until||!Number.isSafeInteger(g.version)||
     g.version===this.last||net.state.world?.game?.version!==g.version||net.state.world.game.target!==this.lock.target)return;
  const command=order(w,pets.selected(),this.lock.skill,this.med.checked);
  if(!command)return;
  this.last=g.version;
  this.until=performance.now()+1200;
  net.game(...command);
 }
}
if(typeof module==='object'&&module.exports)module.exports={Assist,order};
root.RemakeAssist=Assist;
})(globalThis);
