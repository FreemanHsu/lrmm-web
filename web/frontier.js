/* Only install a graph node when it is actually visited. Index and script
   digests are local build artifacts. They confer no travel permissions. */
(function(root){
 'use strict';
 if(typeof module==='object'&&module.exports)require('./frontier-index.js');
 const maps=root.FRONTIER_MAPS;
 const has=id=>typeof id==='string'&&/^[0-9]{3}$/.test(id)&&Object.hasOwn(maps,id);
 const flights=new Map(),recent=new Set();
 let active;
 function trim(){
  for(const key of recent){
   if(recent.size<=3)break;
   if(key!==active&&!flights.has(key)){
    delete root.MAP_WORLDS[key];recent.delete(key);
   }
  }
 }
 function retain(id){active=id;trim()}
 function load(id){
  if(!has(id))return Promise.reject(Error('没有此地图的本地资源'));
  const worlds=root.MAP_WORLDS;
  if(flights.has(id))return flights.get(id);
  if(worlds[id]){
   recent.delete(id);recent.add(id);return Promise.resolve(worlds[id]);
  }
  const spec=maps[id];
  const flight=new Promise((resolve,reject)=>{
   const tag=document.createElement('script');
   tag.src='maps/'+id+'/world-data.js';
   tag.integrity=spec.integrity;
   const fail=()=>{
    tag.remove();delete worlds[id];
    reject(Error('无法载入或核对'+spec.label+'的资源，请核对本地地图缓存后重新同步。'));
   };
   tag.onerror=fail;
   tag.onload=()=>{
    const data=worlds[id];
    if(!data||data.map!==id||data.label!==spec.label||data.width!==256||data.height!==256||
       data.ground_atlas!=='maps/'+id+'/ground-atlas.png'||data.objects_atlas!=='maps/'+id+'/objects-atlas.png'||
       data.region_metadata?.map!==id)return fail();
    tag.remove();recent.add(id);resolve(data);
   };
   document.head.append(tag);
  }).finally(()=>{flights.delete(id);trim()});
  flights.set(id,flight);return flight;
 }
 root.Frontier=Object.freeze({has,load,retain});
 if(typeof module==='object'&&module.exports)module.exports=root.Frontier;
 if(typeof document==='undefined'||typeof module==='object'&&module.exports)return;
 const debug=document.getElementById('map'),daily=document.getElementById('daily-destination');
 if(!debug||!daily)return;
 const groups=[
  ['马吉利塔东部与草原','160 161 015 021'],
  ['巴尔干与鲁狄斯','033 131 031 067'],
  ['白色荒野与贝赫鲁','035 036 038 060 066 050 052'],
  ['劳吉塔地下 · 进入资格以现场为准','081 082 083 084 085 086 087'],
  ['需先到达当地 · 仅本图步行','115 183 184',true]
 ];
 const landmarks={
  '066':[['gordon','高登（只询问）']],
  '021':[['preda','普莱达（只询问）']],
  '031':[['eva','艾娃（只询问）'],['rudis-guard','守门者蓝焰恶魔']],
  '052':[['elder','村长老奶奶（只询问）'],['eye-south','变异大眼活动区（南）'],['eye-east','变异大眼活动区（东）'],['eye-center','变异大眼活动区（中）'],['eye-north','变异大眼活动区（北）']],
  '087':[['cavern-keeper','卡兰斯（仅查看条件）']],
  '131':[['canyon-guide','莫纳斯（仅查看目的地）']],
  '035':[['oasis-035','仙人掌'],['trial-guard','哨兵（仅查看条件）']], '036':[['oasis-036','仙人掌']], '038':[['oasis-038','仙人掌']],
  '115':[['saruni','萨鲁你']], '183':[['barret-183','巴勒特']], '184':[['barret-184','巴勒特']],
  '015':[['manpis','曼皮斯（只询问）'],['fragrant-tree','香气之树'],['mutant-mouth','变种大嘴怪活动区']],
  '160':[['angel-bee','天使蜜蜂活动区'],['sharp-beetle','尖甲虫活动区']],
  '161':[['pincer','钳子怪活动区']], '050':[['heri','赫理（只询问）'],['sphinx','斯芬克思活动区']], '084':[['ancient-stele','久远的石碑']],
  '060':[['shira','隋拉（只询问）'],['beheru-shop','杂货商人'],['beheru-warehouse','仓库管理员'],['beheru-helper','合成助手'],['beheru-weapon','武器商人'],['beheru-armor','防具商人'],['beheru-jewel','饰品商人']],
  '067':[['rudis-shop','杂货商人'],['rudis-warehouse','仓库管理员'],['rudis-helper','合成助手'],['rudis-weapon','武器商人'],['rudis-armor','防具商人'],['rudis-jewel','饰品商人']]
 };
 daily.querySelector('option[value="057"]')?.after(
  new Option('马吉利塔 · 武器装备商人','town-gear'),
  new Option('马吉利塔 · 光荣石碑','glory'),
  new Option('马吉利塔 · 合成工会罗伊','mix-guild'),new Option('马吉利塔 · 狄默亚','demia'),
  new Option('马吉利塔 · 流氓兔 探险队（只看目的地）','expedition-057'),
  new Option('马吉利塔 · 坎布 探险队（只查入场券）','kambu-057'),
  new Option('马吉利塔 · 宠物兑换C（原级资格）','pet-original-057'),
  new Option('马吉利塔 · 宠物兑换B（升降资格）','pet-level-057'),
  new Option('马吉利塔 · 蓝祭祀（只看等级）','priest-057'),
  new Option('马吉利塔 · 巴勒特','barret-057'),
  new Option('马吉利塔 · 阿弗莱德','alfred-057'),
  new Option('马吉利塔 · 赫斯','hess-057'),
  new Option('马吉利塔 · 合成能手','ditt-057'),
  new Option('马吉利塔 · 兵斌','guild-057'),
  new Option('马吉利塔 · 交易会合点','meet-057'),
  new Option('马吉利塔 · 凯利克','kelly-057'),
  new Option('马吉利塔 · 德比','debi-057'));
 daily.querySelector('option[value="002"]')?.after(new Option('黑尔斯波入口 · 奥丁（只询问）','odin'));
 daily.querySelector('option[value="023"]')?.after(new Option('达Q拉活动区','dracula'));
 daily.querySelector('option[value="059"]')?.after(
  new Option('米格瑞塔 · 流氓兔 探险队（只看入场条件）','expedition-059'),
  new Option('米格瑞塔 · 坎布 探险队（只查入场券）','kambu-059'),
  new Option('米格瑞塔 · 武器商人','migrita-arms'),
  new Option('米格瑞塔 · 防具商人','migrita-armor'),
  new Option('米格瑞塔 · 饰品商人','migrita-accessory'),
  new Option('米格瑞塔 · 媞特','tite'),new Option('米格瑞塔 · 农场主','fruit-farm'),
  new Option('米格瑞塔 · 鲁尼','rooney'));
 daily.querySelector('option[value="063"]')?.after(
  new Option('黑尔斯波 · 流氓兔 探险队（只看入场条件）','expedition-063'),
  new Option('黑尔斯波 · 坎布 探险队（只查入场券）','kambu-063'),
  new Option('黑尔斯波 · 武器商人','hells-arms'),
  new Option('黑尔斯波 · 防具商人','hells-armor'),
  new Option('黑尔斯波 · 饰品商人','hells-accessory'),
  new Option('黑尔斯波 · 水果商贩','fruit-vendor'));
 for(const [title,list,localOnly] of groups){
  const group=document.createElement('optgroup');group.label=title;
  for(const id of list.split(' ')){
   const name=maps[id].label;
   debug.add(new Option(id+' · '+name,id));
   if(!localOnly)group.append(new Option(name,id));
   const town=localOnly?name+'（'+id+'）':name;
   for(const [key,who] of landmarks[id]||[])group.append(new Option(town+' · '+who,key));
  }
  daily.append(group);
 }
 const trial=document.createElement('optgroup');
 trial.label='体验道具 · 查看分类';
 for(const [id,name] of [['057','马吉利塔'],['059','米格瑞塔'],['060','贝赫鲁'],['063','黑尔斯波'],['067','鲁狄斯']]){
  trial.append(new Option(name+' · 体验道具','trial-'+id));
 }
 daily.append(trial);
 const fares=document.createElement('optgroup');
 fares.label='收费旅行 · 仅本城步行';
 fares.append(new Option('马吉利塔 · 莫纳斯','monas-057'));
 fares.append(new Option('米格瑞塔 · 莫纳斯','monas-059'));
 fares.append(new Option('贝赫鲁 · 莫纳斯','monas-060'));
 fares.append(new Option('黑尔斯波 · 莫纳斯','monas-063'));
 fares.append(new Option('鲁狄斯 · 莫纳斯','monas-067'));
 daily.append(fares);
})(typeof window!=='undefined'?window:globalThis);
