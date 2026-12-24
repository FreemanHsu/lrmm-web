/* The personal page owns membership and coordinates. Never derive a party from
   scene visibility or add another player locally after a successful command. */
(function(global){
'use strict';
const labels={create:'创建队伍',invite:'邀请',accept:'接受',reject:'拒绝',cancel:'撤回',remove:'移除',transfer:'转交队长',leave:'退出队伍'};
const modes={round:'轮流',random:'随机'};
const validTime=t=>Number.isSafeInteger(t)&&t>0;
const clock=t=>new Date(t).toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
function candidates(view,p){
 const excluded=new Set([p.self,...p.members.map(m=>m.id),...p.outgoing.map(i=>i.target)]);
 const people=new Map();
 for(const person of [...(view.nearby||[]),...(view.friends||[]).filter(f=>f.online)]){
  if(person.id&&!excluded.has(person.id))people.set(person.id,person);
 }
 return [...people.values()];
}
global.RemakeParty=function(node,send){
 const make=(tag,textContent='',id='')=>Object.assign(node.ownerDocument.createElement(tag),{id,textContent});
 const row=(...children)=>{
  const line=make('div');line.className='party-row';line.append(...children);return line;
 };
 const button=(text,id,onclick)=>Object.assign(make('button',text,id),{type:'button',onclick});
 const toggle=button('队伍','party-toggle',()=>expand(panel.hidden));
 const close=button('收起','party-close',()=>expand(false));
 const panel=make('section','','party-panel'),body=make('div','','party-body'),status=make('p','','party-status');
 const nameInput=make('input','','party-name');
 nameInput.placeholder='准确角色名';nameInput.autocomplete='off';nameInput.setAttribute('aria-label','邀请角色名');
 nameInput.oninput=controls;
 const title=make('strong','队伍','party-title');
 panel.className='play-panel';panel.setAttribute('aria-labelledby',title.id);
 toggle.setAttribute('aria-controls',panel.id);status.setAttribute('role','status');
 panel.append(row(title,close),body,status);
 node.replaceChildren(toggle,panel);
 node.onkeydown=e=>{
  e.stopPropagation();
  if(!e.isComposing&&e.keyCode!==229&&e.key==='Escape'&&!panel.hidden)expand(false);
 };
 let party=null,flight=null,signature='',cards=new Map();
 function expand(open){
  panel.hidden=!open;toggle.setAttribute('aria-expanded',String(open));
  if(party)(open?close:toggle).focus();
 }
 function reset(){
  party=flight=null;signature='';cards.clear();nameInput.value='';
  node.hidden=true;expand(false);body.replaceChildren();status.textContent='';
  toggle.textContent=title.textContent='队伍';toggle.dataset.pending='false';
 }
 function controls(){
  if(!party)return;
  nameInput.disabled=!!flight;
  for(const b of body.querySelectorAll('button')){
   b.disabled=!!flight||(b.id==='party-invite'&&!nameInput.value.trim())||b.dataset.mode===party.mode||Number(b.dataset.expires)<=Date.now();
  }
 }
 function action(kind,{target='',name='',invitation,mode='',byName=false}={}){
  const key=invitation?.id||party.id,party_version=invitation?0:party.version;
  const b=button(mode?modes[mode]:labels[kind],byName?'party-invite':'',async()=>{
   if(flight||!party||panel.hidden||!body.contains(b))return;
   controls();
   if(b.disabled)return;
   const question=kind==='leave'?'确认退出当前队伍？':kind==='remove'?'确认移除队员「'+name+'」？':
    kind==='transfer'?'确认把队长转交给「'+name+'」？':'';
   if(question&&!global.confirm(question))return;
   const token=flight={};status.textContent='正在提交…';controls();
   try{
    const command={action:kind,target,key,mode,party_version};
    if(byName)command.target_name=nameInput.value.trim();
    await send(command);
    if(flight===token){
     if(byName)nameInput.value='';
     status.textContent='已提交';
    }
   }catch(error){
    if(flight===token)status.textContent=error.message||'操作未确认，请核对队伍。';
   }finally{
    if(flight===token){flight=null;controls()}
   }
  });
  b.dataset.action=kind;b.dataset.key=key;
  if(mode){b.dataset.mode=mode;b.setAttribute('aria-pressed',String(mode===party.mode))}
  if(target)b.dataset.target=target;
  if(invitation)b.dataset.expires=String(invitation.expires);
  return b;
 }
 function render(people){
  const p=party,leader=p.self===p.leader,items=[];
  cards.clear();
  if(!p.id){
   for(const invitation of p.incoming){
    if(!validTime(invitation.expires))continue;
    items.push(row(make('strong',invitation.from_name+' 邀请你组队'),action('accept',{invitation}),action('reject',{invitation})),
     make('small','邀请有效至 '+clock(invitation.expires)));
   }
   items.push(make('small','创建队伍后可邀请同图玩家或在线好友，最多 6 人。'),action('create'));
  }else{
   const mode=row(make('span','装备分配'));
   if(leader)mode.append(action('mode',{mode:'round'}),action('mode',{mode:'random'}));
   else mode.append(make('strong',modes[p.mode]));
   items.push(mode);
   for(const member of p.members){
    const holder=make('div'),card=global.BattleHUD.createCard(holder);
    cards.set(member.id,card);card.xp.hidden=true;
    card.card.dataset.member=member.id;card.card.dataset.online=String(member.online);
    const info=make('span'),detail=row(info);card.info=info;
    if(leader&&member.id!==p.self){
     const fields={target:member.id,name:member.name};
     if(member.online)detail.append(action('transfer',fields));
     detail.append(action('remove',fields));
    }
    card.card.append(detail);items.push(holder);
   }
   if(leader){
    for(const invitation of p.outgoing){
     if(!validTime(invitation.expires))continue;
     items.push(row(make('span',invitation.target_name+' · 等待回应至 '+clock(invitation.expires)),action('cancel',{invitation})));
    }
    if(p.members.length<6){
     items.push(make('h3','邀请同图玩家或在线好友'),row(nameInput,action('invite',{byName:true})));
     for(const {id,name} of people)items.push(row(make('span',name),action('invite',{target:id})));
    }else items.push(make('small','队伍已满，离线保留席位计入人数。'));
   }
   items.push(action('leave'));
  }
  body.replaceChildren(...items);
 }
 function paintMember(m,maps){
  const card=cards.get(m.id);
  const role=(party.leader===m.id?'队长':'队员')+(m.id===party.self?' · 我':'');
  global.BattleHUD.paintCard(card,{slot:0,name:m.name,level:m.level,state:role+(m.online?' · 在线':' · 离线'),
   chosen:m.id===party.self,hp:m.online?m.hp:'?',maxHP:m.online?m.max_hp:'?',mp:m.online?m.mp:'?',maxMP:m.online?m.max_mp:'?'});
  card.hp.hidden=card.mp.hidden=!m.online;
  if(!m.online)card.name.textContent=m.name;
  const label=maps?.find(zone=>zone.map===m.map)?.label;
  const position=m.map?(label?label+' ':'')+m.map+(Array.isArray(m.cell)?' ('+m.cell.join(', ')+')':''):'位置未同步';
  card.info.textContent=m.online?position:validTime(m.until)?'席位保留至 '+clock(m.until):'等待席位更新';
 }
 function show(view){
  const p=view?.party;
  if(!p?.self||!Number.isSafeInteger(p.version)||!Array.isArray(p.members)||!Array.isArray(p.incoming)||!Array.isArray(p.outgoing)||
    (p.id?(!p.members.some(m=>m.id===p.self&&m.online)||!p.members.some(m=>m.id===p.leader)):
     p.members.length!==0))return reset();
  if(party&&party.self!==p.self)reset();
  if(p.id&&p.id===party?.id&&p.version<party.version)return;
  if(party?.id!==p.id||p.leader!==p.self)nameInput.value='';
  party=p;node.hidden=false;
  const count=p.members.length,pending=p.incoming.length;
  title.textContent=p.id?'我的队伍 · '+count+' / 6':'组队';
  toggle.textContent=p.id?'队伍 '+count+'/6':pending?'组队邀请 ('+pending+')':'组队';
  toggle.dataset.pending=String(!p.id&&!!pending);
  const people=p.id&&p.self===p.leader&&count<6?candidates(view,p):[];
  // Preserve button focus and scroll during frequent movement/HP refreshes.
  const key=JSON.stringify([p.id,p.version,p.leader,p.mode,p.incoming,p.outgoing,p.members.map(m=>[m.id,m.name,m.online]),people]);
  if(key!==signature){
   const focused=node.ownerDocument.activeElement===nameInput;
   signature=key;render(people);
   if(focused&&body.contains(nameInput))nameInput.focus();
  }
  for(const member of p.members)paintMember(member,view.maps);
  controls();
 }
 reset();
 return {show};
};
})(globalThis);
