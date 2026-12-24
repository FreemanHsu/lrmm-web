(function(global){
'use strict';
const channels={nearby:'附近',world:'世界',private:'私聊',team:'队伍',guild:'公会',announcement:'公告'};
const audience={nearby:'同图附近的玩家',world:'世界频道的所有玩家',team:'当前队伍成员',guild:'当前公会成员'};
const groups={incoming:'收到的申请',outgoing:'已发出的申请',friends:'我的好友',blocked:'黑名单',nearby:'附近玩家'};
const labels={request:'加好友',accept:'同意',reject:'拒绝',cancel:'撤回',remove:'删除好友',block:'拉黑',unblock:'解除拉黑'};
const compare=(a,b)=>a.length-b.length||(a<b?-1:a>b?1:0);
function readable(view,channel){
 return Object.hasOwn(channels,channel)&&(!['team','guild'].includes(channel)||view[channel]===true);
}
function messages(view,before){
 const byId=new Map();
 for(const m of view.messages||[]){
  if(typeof m?.id!=='string'||!(/^[1-9]\d*$/).test(m.id)||!readable(view,m.channel))continue;
  if(before&&compare(m.id,before)>=0)continue;
  if(m.channel==='private'&&m.from!==view.self&&m.to!==view.self)continue;
  byId.set(m.id,m);
 }
 return [...byId.values()].sort((a,b)=>compare(a.id,b.id));
}
global.RemakeSocial=function(root,send,older){
 const doc=root.ownerDocument;
 const make=(tag,id='',textContent='')=>Object.assign(doc.createElement(tag),{id,textContent});
 const shared=(tag,id)=>doc.getElementById(id)||make(tag,id);
 const line=(...children)=>{
  const row=make('div');row.className='social-line';row.append(...children);return row;
 };
 function button(id,label,click){
  const b=id?shared('button',id):make('button');
  b.type='button';b.textContent=label;b.onclick=click;return b;
 }
 function nameField(id,hint){
  const input=shared('input',id);
  input.autocomplete='off';input.placeholder=hint;input.setAttribute('aria-label',hint);
  input.removeAttribute('maxlength');input.oninput=controls;return input;
 }
 const toggle=button('social-toggle','聊天与好友',()=>open(true)),panel=shared('section','chat-panel');
 const chat=button('social-chat','聊天',()=>tab(false)),friends=button('social-friends','好友',()=>tab(true));
 const close=button('social-close','收起',()=>open(false));
 const feed=make('div','social-feed'),contacts=make('div','chat-contacts');
 const log=shared('ol','chat-messages'),notice=shared('p','chat-status'),policy=shared('small','chat-policy');
 const back=button('social-older','更早消息',history);
 const clear=button('social-clear','清除记录',()=>act('clear'));
 const channel=make('select','social-channel'),recipient=nameField('chat-recipient','私聊角色名');
 const text=shared('textarea','chat-text'),submit=button('chat-send','发送',()=>act('send'));
 const discard=button('chat-clear','清空草稿',()=>{text.value=recipient.value='';controls()});
 const name=nameField('social-name','准确角色名'),list=make('div','social-list');
 const request=button('social-request','加好友',()=>act('request',name.value.trim()));
 const block=button('social-block','拉黑',()=>act('block',name.value.trim()));
 const privacy=button('social-privacy','',()=>act(view.deny_strangers?'allow':'deny'));
 const options={};
 for(const [key,label] of Object.entries(channels)){
  const option=options[key]=make('option','',label);
  option.value=key;channel.append(option);
 }
 channel.setAttribute('aria-label','发送频道');
 channel.onchange=()=>{dismiss();text.value='';recipient.value='';controls()};
 text.setAttribute('aria-label','聊天正文');text.placeholder='输入消息';text.autocomplete='off';
 text.removeAttribute('maxlength');text.oninput=controls;
 const review=make('dialog','chat-review'),warning=make('p','chat-audience');
 const cancel=button('chat-cancel','取消',()=>{dismiss();text.focus()});
 const change=button('chat-select-private','改选私聊',()=>{
  if(!reviewCurrent())return dismiss();
  dismiss();channel.value='private';recipient.value='';controls();recipient.focus();
 });
 const accept=button('chat-confirm','',()=>{
  if(!reviewCurrent())return dismiss();
  dismiss();return act('send','',true);
 });
 review.setAttribute('aria-label','核对发送范围');review.className='window-review';
 review.append(make('strong','','核对发送范围'),warning,line(cancel,change,accept));
 review.oncancel=event=>{event.preventDefault();cancel.click()};
 review.onkeydown=e=>e.stopPropagation();
 let pending=null;
 function dismiss(){
  pending=null;
  if(review.open)review.close();
 }
 function reviewCurrent(){
  return !!pending&&!!view&&!panel.hidden&&pending.channel===channel.value&&pending.draft===text.value&&
   pending.self===view.self&&pending.scope===view[channel.value+'_scope']&&canSend();
 }
 function reviewAudience(){
  const key=channel.value;
  if(review.open||!Object.hasOwn(audience,key))return;
  pending={channel:key,draft:text.value,self:view.self,scope:view[key+'_scope']};
  warning.textContent='斜线开头的内容会原样发送给'+audience[key]+'。如需私聊，请手动指定收件人。';
  accept.textContent='仍发到'+channels[key];
  review.showModal();cancel.focus();
 }
 const hint='每条最多 200 字，10 秒最多 5 条。离线好友可在登录后查看私聊。';
 notice.setAttribute('role','status');
 log.setAttribute('aria-label','聊天记录');log.tabIndex=0;
 toggle.setAttribute('aria-controls',panel.id);
 panel.className='play-panel';panel.setAttribute('aria-label','聊天与好友');
 panel.onkeydown=panel.onkeyup=panel.onkeypress=e=>{
  e.stopPropagation();
  if(e.type==='keydown'&&!e.isComposing&&e.keyCode!==229&&e.key==='Escape')open(false);
 };
 feed.append(line(back,clear),log,line(channel,recipient,discard),line(text,submit),policy);
 contacts.append(line(name,request,block),privacy,list);
 panel.replaceChildren(line(chat,friends,close),feed,contacts,notice,review);
 root.classList.add('remake-social');root.replaceChildren(toggle,panel);

 let view=null,dead=false,flight=null,paging=null,head='',roster='',rows=[],more=false;
 function open(value){
  if(!value)dismiss();
  panel.hidden=!value;toggle.hidden=value;toggle.setAttribute('aria-expanded',String(value));
  if(value){chat.focus();log.scrollTop=log.scrollHeight}
  else if(view){
   paging=null;rows=messages(view);more=view.more;paintMessages();controls();toggle.focus();
  }
 }
 function tab(showFriends){
  feed.hidden=showFriends;contacts.hidden=!showFriends;
  chat.setAttribute('aria-pressed',String(!showFriends));friends.setAttribute('aria-pressed',String(showFriends));
  if(!showFriends)log.scrollTop=log.scrollHeight;
 }
 function reset(){
  view=flight=paging=null;head=roster='';rows=[];more=false;
  name.value=recipient.value=text.value=notice.textContent='';
  channel.value='nearby';log.replaceChildren();list.replaceChildren();
  toggle.textContent='聊天与好友';friends.textContent='好友';
  root.hidden=true;tab(false);open(false);
 }
 function validName(value){
  return !!value&&value!==view.self;
 }
 function canSend(){
  const key=channel.value;
  return readable(view,key)&&key!=='announcement'&&(key!=='private'||validName(recipient.value.trim()))&&
   !!text.value.trim()&&[...text.value].length<=200&&!/\p{Cc}/u.test(text.value);
 }
 function controls(){
  if(!view)return;
  const busy=!!flight;
  for(const key of ['team','guild'])options[key].disabled=!readable(view,key);
  options.announcement.disabled=true;
  recipient.hidden=channel.value!=='private';
  recipient.disabled=text.disabled=channel.disabled=discard.disabled=busy;
  submit.disabled=busy||!canSend();
  const warning=/\p{Cc}/u.test(text.value)?'请删除换行或其他控制字符。':
   [...text.value].length>200?'消息超过 200 字，请缩短后再发送。':hint;
  if(policy.textContent!==warning)policy.textContent=warning;
  back.hidden=!more||!rows.length;back.disabled=busy||!!paging;
  clear.disabled=busy||!rows.length;
  privacy.textContent=view.deny_strangers?'允许陌生人私聊':'拒绝陌生人私聊';
  privacy.disabled=name.disabled=busy;
  request.disabled=block.disabled=busy||!validName(name.value.trim());
  for(const b of list.querySelectorAll('button'))b.disabled=busy;
 }
 function paintMessages(prepend=false){
  const {scrollTop,scrollHeight,clientHeight}=log;
  const nodes=rows.map(m=>{
   const li=make('li'),time=new Date(m.at).toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit'});
   li.dataset.id=m.id;li.dataset.channel=m.channel;
   const author=m.channel==='private'?m.from+' → '+m.to:m.from||'';
   li.append(make('small','',time+' · '+channels[m.channel]+' '+author),make('p','',m.text));
   return li;
  });
  log.replaceChildren(...nodes);
  if(prepend)log.scrollTop=scrollTop+log.scrollHeight-scrollHeight;
  else if(scrollHeight-scrollTop-clientHeight<24)log.scrollTop=log.scrollHeight;
 }
 function paintRoster(){
  const count=view.incoming?.length||0;
  friends.textContent=count?'好友 ('+count+')':'好友';
  toggle.textContent=count?'聊天 · '+count+' 条好友申请':'聊天与好友';
  const nodes=[];
  for(const [group,title] of Object.entries(groups)){
   const people=view[group]||[];
   if(!people.length&&group!=='friends')continue;
   const ul=make('ul');
   nodes.push(make('h3','',title+' ('+people.length+')'),ul);
   for(const person of people){
    const target=person.name;
    if(!validName(target))continue;
    const row=make('li');row.className='social-line';row.dataset.group=group;row.dataset.name=target;
    row.append(make('span','',target+(group==='friends'?(person.online?' · 在线':' · 离线'):'')));
    const add=(action,label=labels[action])=>{
     const b=button('',label,()=>{
      if(!view||flight||!list.contains(b))return;
      if(action!=='private')return act(action,target);
      if(channel.value!=='private'||recipient.value!==target)text.value='';
      channel.value='private';recipient.value=target;tab(false);controls();text.focus();
     });
     b.dataset.action=action;row.append(b);
    };
    if(group==='blocked')add('unblock');
    else if(group==='incoming'){add('accept');add('reject');add('block')}
    else if(group==='outgoing')add('cancel');
    else{
     add('private','私聊');
     if(group==='friends')add('remove');
     else if(!['incoming','outgoing','friends','blocked'].some(k=>view[k]?.some(p=>p.name===target)))add('request');
     add('block');
    }
    ul.append(row);
   }
  }
  list.replaceChildren(...nodes);
 }
 async function act(action,target='',confirmed=false){
  if(!view||flight||dead)return;
  const body={action,target,channel:'',text:''};
  if(action==='send'){
   if(!canSend())return;
   if(!confirmed&&channel.value!=='private'&&text.value.trimStart().startsWith('/'))return reviewAudience();
   body.channel=channel.value;body.text=text.value;
   if(body.channel==='private')body.target=recipient.value.trim();
  }else if(labels[action]&&!validName(target))return;
  if(action==='clear'&&!global.confirm('清除本人全部频道的历史记录？此操作无法撤销。'))return;
  if(action==='remove'&&!global.confirm('确认删除好友「'+target+'」？'))return;
  if(action==='block'&&!global.confirm('确认拉黑「'+target+'」？这会同时删除双方的好友关系和申请。'))return;
  paging=null;
  const token=flight={};notice.textContent='正在提交…';controls();
  try{
   await send(body);
   if(flight!==token)return;
   if(action==='send')text.value='';
   if(action==='clear'){rows=messages(view);more=view.more;paintMessages()}
   notice.textContent=action==='send'?'已发送':action==='clear'?'已清除本人记录':'已提交';
  }catch(error){
   if(flight===token)notice.textContent=error.message||'操作未确认，请核对后再试。';
  }finally{
   if(flight===token){flight=null;controls()}
  }
 }
 async function history(){
  if(!view||!more||!rows.length||paging||flight)return;
  const token=paging={},before=rows[0].id;
  notice.textContent='';controls();
  try{
   const page=await older(before);
   if(paging!==token)return;
   if(page?.self!==view.self||page.team_scope!==view.team_scope||page.guild_scope!==view.guild_scope||!!page.team!==!!view.team||!!page.guild!==!!view.guild)throw Error('聊天权限已变化，请重试。');
   const prefix=messages(page,before);
   rows=prefix.concat(rows);more=!!page.more&&!!prefix.length;paintMessages(true);
  }catch(error){
   if(paging===token)notice.textContent=error.message||'读取失败，请重试。';
  }finally{
   if(paging===token){paging=null;controls()}
  }
 }
 function show(next){
  if(dead)return;
  if(!next?.self||view&&view.self!==next.self)reset();
  for(const key of ['team','guild'])if(view&&view[key+'_scope']!==next?.[key+'_scope']){
   paging=null;head='';
   if(channel.value===key)text.value='';
  }
  if(!next?.self)return;
  view=next;root.hidden=false;
  if(pending&&!reviewCurrent())dismiss();
  // Never carry a restricted draft into a public channel on permission loss.
  if(!readable(view,channel.value)){channel.value='nearby';text.value='';recipient.value=''}
  const key=JSON.stringify([view.messages,view.more,view.team,view.guild,view.blocked,view.deny_strangers]);
  if(key!==head){
   head=key;paging=null;rows=messages(view);more=view.more;paintMessages();
  }
  const people=JSON.stringify(Object.keys(groups).map(k=>view[k]));
  if(roster!==people){roster=people;paintRoster()}
  controls();
 }
 reset();
 return {show,destroy(){if(!dead){dead=true;reset();root.replaceChildren()}}};
};
})(globalThis);
