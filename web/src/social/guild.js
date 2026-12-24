/* Guild management uses the current personal page. Permissions, public
   directory rows and private member details have different visibility. */
(function(global){
'use strict';
const roles={leader:'会长',deputy:'副会长',member:'成员'};
const labels={create:'创建公会',intro:'更新简介',notice:'发布公告',apply:'申请加入',withdraw:'撤回申请',
 invite:'邀请',revoke:'撤回邀请',accept:'接受邀请',decline:'婉拒',approve:'批准',reject:'拒绝',
 promote:'任命副会长',demote:'降为成员',transfer:'转让会长',kick:'移出',leave:'退出公会',disband:'确认解散公会'};
const valid=(text,min,max)=>!(/\p{Cc}/u.test(text))&&[...text].length>=min&&[...text].length<=max;
function membership(v){
 const g=v.guild;
 if(!v.current)return g?null:'none';
 if(!g||g.id!==v.current||!Number.isSafeInteger(g.version)||!Array.isArray(g.members)||
    g.members.filter(m=>m.role==='leader').length!==1||new Set(g.members.map(m=>m.id)).size!==g.members.length)return null;
 const mine=g.members.find(m=>m.id===v.self);
 return mine&&Object.hasOwn(roles,mine.role)?mine.role:null;
}
function candidates(view,v){
 const g=v.guild,people=new Map();
 const busy=new Set([...g.members,...(g.applicants||[]),...(g.invited||[])].map(m=>m.id));
 for(const p of [...(view.nearby||[]),...(view.friends||[])]){
  if(p.id&&!busy.has(p.id))people.set(p.id,{id:p.id,name:p.name});
 }
 return [...people.values()];
}
global.RemakeGuild=function(node,send){
 const make=(tag,textContent='',id='')=>Object.assign(node.ownerDocument.createElement(tag),{id,textContent});
 const button=(text,id,onclick)=>Object.assign(make('button',text,id),{type:'button',onclick});
 const row=(...nodes)=>{const r=make('div');r.className='guild-row';r.append(...nodes);return r};
 const toggle=button('公会','guild-toggle',()=>open(panel.hidden)),close=button('收起','guild-close',()=>open(false));
 const panel=make('section','','guild-panel'),body=make('div','','guild-body'),status=make('p','','guild-status');
 const heading=make('strong','公会','guild-heading');
 panel.className='play-panel';panel.setAttribute('aria-labelledby',heading.id);
 toggle.setAttribute('aria-controls',panel.id);status.setAttribute('role','status');
 panel.append(row(heading,close),body,status);node.replaceChildren(toggle,panel);
 node.onkeydown=e=>{
  e.stopPropagation();
  if(e.key==='Escape'&&!e.isComposing&&e.keyCode!==229&&!panel.hidden)open(false);
 };
 let current,role,flight,review,fields,stamp;
 const retired=new Map();
 function open(value){
  panel.hidden=!value;toggle.setAttribute('aria-expanded',String(value));
  if(review)review.hidden=true;
  if(current)(value?close:toggle).focus();
 }
 function reset(){
  current=role=flight=review=null;fields={};stamp='';retired.clear();
  open(false);node.hidden=true;body.replaceChildren();delete body.dataset.version;status.textContent='';
  toggle.textContent=heading.textContent='公会';toggle.dataset.pending='false';
 }
 function field(key,label,initial=''){
  if(!fields[key]){
   const input=make('input','','guild-'+key);
   input.autocomplete='off';input.placeholder=label;input.value=initial;
   input.setAttribute('aria-label',label);input.oninput=controls;fields[key]=input;
  }
  return fields[key];
 }
 function controls(){
  if(!current)return;
  const ok={};
  for(const [key,input] of Object.entries(fields)){
   const short=key==='title'||key==='name';
   ok[key]=valid(input.value.trim(),short?2:0,short?12:120);
   input.disabled=!!flight;
   input.setAttribute('aria-invalid',String(!ok[key]&&!!input.value));
  }
  for(const b of body.querySelectorAll('button')){
   let disabled=!!flight;
   switch(b.dataset.action){
   case 'create':disabled||=!ok.title||!ok.intro;break;
   case 'intro':case 'notice':{
    const key=b.dataset.action;
    disabled||=!ok[key]||fields[key].value.trim()===(current.guild[key]||'');break;
   }
   case 'invite':disabled||=!b.dataset.target&&!ok.name;break;
   }
   b.disabled=disabled;
  }
 }
 function command(action,{target='',name='',key=current.current}={}){
  const g=current.guild;
  const suffix={disband:'disband-confirm',intro:'intro-save',notice:'notice-save'}[action]||action;
  const id=target||(!g&&key)?'':'guild-'+suffix;
  const b=button(labels[action],id,async()=>{
   if(flight||!current||panel.hidden||!body.contains(b))return;
   controls();if(b.disabled)return;
   if(action==='disband'&&(!review||review.hidden))return;
   const question=action==='kick'?'确认将「'+name+'」移出公会？':
    action==='transfer'?'确认把「'+g.name+'」的会长转让给「'+name+'」？':
    action==='leave'?'确认退出「'+g.name+'」？':'';
   if(question&&!global.confirm(question))return;
   const request={action};
   if(key)request.key=key;
   if(g)request.guild_version=g.version;
   if(target)request.target=target;
   if(action==='create'){request.title=fields.title.value.trim();request.text=fields.intro.value.trim()}
   if(action==='intro'||action==='notice')request.text=fields[action].value.trim();
   if(action==='invite'&&!target)request.target_name=fields.name.value.trim();
   if(review)review.hidden=true;
   const token=flight={};status.textContent='正在提交…';controls();
   try{
    await send(request);
    if(flight===token){
     if(request.target_name&&fields.name)fields.name.value='';
     status.textContent='已提交';
    }
   }catch(error){
    if(flight===token)status.textContent=error.message||'操作未确认，请核对公会状态。';
   }finally{
    if(flight===token){flight=null;controls()}
   }
  });
  b.dataset.action=action;
  if(key)b.dataset.key=key;
  if(target)b.dataset.target=target;
  return b;
 }
 function directory(v){
  const result=[],pending=new Set();
  function list(title,guilds,actions){
   if(!guilds.length)return;
   result.push(make('h3',title));
   for(const g of guilds){
    const card=make('div');card.className='guild-card';card.dataset.guild=g.id;
    card.append(row(make('strong',g.name+' · '+g.count+' 人'),...actions.map(a=>command(a,{key:g.id}))),
     make('small',g.intro||'暂无简介'));
    pending.add(g.id);result.push(card);
   }
  }
  list('收到的入会邀请',v.invitations||[],['accept','decline']);
  list('已提交申请',v.applications||[],['withdraw']);
  result.push(make('h3','创建公会'),field('title','公会名 · 2–12 字'),
   row(field('intro','简介 · 最多 120 字'),command('create')));
  list('可申请的公会',(v.directory||[]).filter(g=>!pending.has(g.id)),['apply']);
  if(!v.directory?.length)result.push(make('small','目前没有公开的公会。'));
  return result;
 }
 function members(g,people){
  const leader=role==='leader',manager=leader||role==='deputy';
  const result=[make('strong',g.name+' · '+roles[role]+' · '+g.members.length+' 人'),
   make('small','简介　'+(g.intro||'暂无简介'),'guild-intro-text'),
   make('small','公告　'+(g.notice||'暂无公告'),'guild-notice-text'),
   make('small','可在「聊天与好友」中选择公会频道。')];
  if(leader)result.push(row(field('intro','简介 · 最多 120 字',g.intro),command('intro')));
  if(manager){
   result.push(row(field('notice','公告 · 最多 120 字',g.notice),command('notice')));
   const group=(title,rows,actions)=>{
    if(!rows?.length)return;
    result.push(make('h3',title));
    for(const m of rows)result.push(row(make('span',m.name),...actions.map(a=>command(a,{target:m.id}))));
   };
   group('入会申请',g.applicants,['approve','reject']);
   group('已发出的邀请',g.invited,['revoke']);
   result.push(row(field('name','准确角色名'),command('invite')));
   group('邀请附近玩家或好友',people,['invite']);
  }
  result.push(make('h3','公会成员'));
  for(const m of g.members){
   const line=row(make('span',m.name+(m.id===current.self?'（我）':'')+' · '+roles[m.role]+(m.online?' · 在线':' · 离线')));
   line.dataset.member=m.id;line.dataset.role=m.role;
   const target={target:m.id,name:m.name};
   if(leader&&m.id!==current.self)line.append(command(m.role==='deputy'?'demote':'promote',target),command('transfer',target));
   if(manager&&m.id!==current.self&&(leader||m.role==='member'))line.append(command('kick',target));
   result.push(line);
  }
  if(!leader)result.push(command('leave'));
  else{
   const disband=button('解散公会','guild-disband',()=>{
    if(!flight&&!panel.hidden&&body.contains(disband)){review.hidden=false;cancel.focus()}
   });
   const cancel=button('保留公会','guild-disband-cancel',()=>{
    if(body.contains(cancel)){review.hidden=true;disband.focus()}
   });
   review=make('div','','guild-review');review.hidden=true;
   review.append(make('strong','解散「'+g.name+'」？全部 '+g.members.length+' 名成员将离会，无法撤销。'),row(cancel,command('disband')));
   result.push(make('small','会长退出前须先转让会长。'),disband,review);
  }
  return result;
 }
 function show(view){
  const v=view?.guild_view;
  if(!v?.self||view.world?.player&&view.world.player.id!==v.self)return reset();
  if(current&&current.self!==v.self)reset();
  const nextRole=membership(v);
  if(!nextRole)return reset();
  const g=v.guild,prior=current?.guild;
  if(g&&((retired.get(g.id)??-1)>=g.version||prior?.id===g.id&&prior.version>g.version))return;
  if(prior&&prior.id!==g?.id)retired.set(prior.id,prior.version);
  if(g?.id!==prior?.id||g?.version!==prior?.version||role!==nextRole){
   fields={};flight=null;status.textContent='';
  }
  role=nextRole;current=v;node.hidden=false;
  const people=role==='leader'||role==='deputy'?candidates(view,v):[];
  const key=JSON.stringify([v,people]);
  if(stamp===key)return;
  stamp=key;review=null;body.dataset.version=String(g?.version||0);
  const count=g?(role==='member'?0:g.applicants?.length||0):v.invitations?.length||0;
  toggle.textContent=count?'公会 ('+count+')':'公会';toggle.dataset.pending=String(!!count);
  heading.textContent=g?'我的公会':'公会大厅';
  const focused=node.ownerDocument.activeElement;
  body.replaceChildren(...(g?members(g,people):directory(v)));controls();
  if(focused&&body.contains(focused))focused.focus({preventScroll:true});
 }
 reset();
 return {show};
};
})(globalThis);
