/* Static walking routes. Each plan is scoped to the current map and collision snapshot. */
(function(root){
'use strict';
const N=typeof module==='object'&&module.exports?require('./navigation.js'):root.WorldNavigation;
const C=typeof module==='object'&&module.exports?require('./map-collision.js'):root.MapCollision;
const integer=(v,lo=0,hi=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=lo&&v<=hi;
const point=p=>p&&integer(p.x,0,255)&&integer(p.y,0,255);
const pair=p=>Array.isArray(p)&&p.length===2&&p.every(v=>integer(v,0,255));
const same=(a,b)=>a.x===b.x&&a.y===b.y;
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const inBox=(p,b)=>p.x>=b[0]&&p.x<=b[1]&&p.y>=b[2]&&p.y<=b[3];
const bytesEqual=(a,b)=>a?.length===b?.length&&a.every((v,i)=>v===b[i]);
// Offline, reviewed s_gate rows + registered XMP. Reproduce with
// tools/build_daily_routes.py. [attribute, bounds, layer, arrival bounds, pin].
// A pin marks one accessible cell. A bounding box alone never authorizes a
// crossing, nor does an arrival region predict the server's next position.
const rows={
 '023:006':[104,[19,26,170,177],101,[224,229,181,193],[26,173]],
 '006:003':[103,[48,63,220,226],102,[70,77,33,36],[55,220]],
 '003:057':[103,[19,21,179,187],101,[173,177,81,89],[21,183]],
 '057:003':[101,[179,181,83,86],103,[22,26,178,186],[179,84]],
 '003:006':[102,[69,78,27,30],103,[50,62,215,219],[73,30]],
 '006:023':[101,[230,234,182,193],104,[28,35,168,177],[230,187]],
 '003:017':[101,[231,236,26,39],102,[32,37,132,141],[231,34]],
 '017:003':[102,[26,30,132,143],101,[226,230,29,39],[30,137]],
 '017:059':[101,[193,204,24,27],102,[71,78,228,230],[197,27]],
 '059:017':[102,[71,78,232,233],101,[188,201,29,32],[74,232]],
 '059:023':[101,[25,26,62,71],101,[219,225,63,66],[26,66]],
 '023:059':[101,[228,233,63,70],101,[28,30,62,71],[228,64]],
 '023:014':[102,[160,167,28,35],103,[149,154,217,225],[163,35]],
 '014:023':[103,[147,155,226,231],102,[160,167,37,42],[151,226]],
 '014:025':[101,[179,194,18,32],103,[151,173,224,226],[185,29]],
 '025:014':[103,[151,172,227,231],101,[176,184,31,38],[161,227]],
 '025:063':[102,[19,22,130,143],101,[220,222,184,192],[22,136]],
 '063:025':[101,[220,229,188,197],102,[23,29,130,143],[224,193]],
 '063:002':[104,[38,40,187,198],101,[228,232,88,100],[40,192]],
 '002:063':[101,[233,238,84,104],104,[43,45,188,195],[233,95]],
 '002:006':[103,[120,141,231,236],102,[42,53,32,39],[131,231]],
 '006:002':[102,[42,54,29,31],103,[123,137,226,230],[47,31]],
 '111:112':[152,[208,214,118,132],101,[25,29,174,182],[208,124]],
 '112:111':[101,[20,24,174,182],152,[199,207,114,129],[24,178]],
 '111:113':[151,[159,173,21,25],151,[117,129,224,229],[167,25]],
 '113:111':[151,[117,130,230,234],151,[160,173,26,30],[122,230]],
 '113:114':[152,[226,229,57,65],101,[29,33,196,204],[226,62]],
 '114:113':[101,[25,28,198,206],152,[216,225,58,65],[28,202]],
 '002:052':[102,[159,179,21,32],103,[148,155,228,232],[168,32]],
 '015:021':[101,[125,133,17,21],103,[80,89,217,221],[129,21]],
 '015:063':[102,[41,42,175,184],102,[211,213,61,69],[42,179]],
 '015:025':[103,[155,169,214,218],101,[138,153,34,40],[163,214]],
 '017:161':[103,[30,36,168,175],102,[156,164,33,38],[34,170]],
 '021:033':[101,[171,181,23,40],103,[164,173,222,228],[176,39]],
 '021:015':[103,[80,88,223,226],101,[126,133,22,25],[84,223]],
 '025:015':[101,[139,153,28,33],103,[160,169,202,209],[146,33]],
 '031:067':[101,[223,224,142,151],101,[30,32,173,178],[223,146]],
 '031:033':[102,[28,29,89,97],101,[228,234,131,137],[29,93]],
 '033:031':[101,[200,239,24,138],102,[31,33,90,96],[235,134]],
 '033:021':[103,[162,174,229,233],101,[172,179,28,32],[168,229]],
 '033:131':[102,[176,183,28,34],105,[218,225,230,232],[179,34]],
 '033:035':[104,[53,60,140,153],101,[215,221,123,131],[60,148]],
 '035:036':[103,[46,56,44,50],103,[119,125,218,223],[50,50]],
 '035:033':[101,[222,227,117,137],104,[62,68,142,150],[222,127]],
 '036:038':[102,[28,31,112,122],101,[219,225,149,156],[31,117]],
 '036:035':[103,[115,127,224,228],103,[48,53,51,58],[121,224]],
 '038:036':[101,[226,231,149,157],102,[32,37,115,121],[226,153]],
 '038:060':[103,[58,68,224,229],101,[91,102,35,37],[65,224]],
 '050:066':[101,[210,224,20,26],102,[37,46,210,214],[216,26]],
 '050:052':[102,[77,88,235,239],102,[145,158,23,28],[82,235]],
 '052:063':[101,[232,237,155,169],103,[41,43,66,71],[232,162]],
 '052:050':[102,[143,161,17,22],102,[78,85,229,234],[152,22]],
 '052:002':[103,[144,159,233,238],102,[159,173,33,37],[151,233]],
 '057:160':[102,[179,180,137,140],101,[29,36,74,93],[179,138]],
 '060:038':[101,[93,103,31,32],103,[60,67,218,222],[98,32]],
 '060:066':[102,[29,31,94,106],101,[234,236,96,101],[31,100]],
 '060:081':[103,[213,215,134,139],102,[72,74,126,130],[213,136]],
 '063:015':[102,[216,218,59,70],102,[43,48,175,184],[216,65]],
 '063:052':[103,[37,39,66,75],101,[226,230,159,165],[39,69]],
 '066:060':[101,[238,239,94,102],102,[35,37,93,104],[238,98]],
 '066:050':[102,[37,160,215,236],101,[211,219,28,33],[41,215]],
 '067:031':[101,[26,27,173,182],101,[219,221,143,150],[27,178]],
 '081:082':[101,[146,148,128,130],102,[190,192,126,130],[146,129]],
 '081:060':[102,[69,70,125,131],103,[209,210,134,139],[70,128]],
 '082:083':[101,[194,196,199,201],101,[134,136,176,180],[194,200]],
 '082:081':[102,[194,196,126,130],101,[142,144,126,130],[194,128]],
 '083:082':[101,[138,139,176,180],101,[190,192,198,202],[138,178]],
 '083:084':[102,[144,147,124,128],102,[149,151,100,104],[144,126]],
 '084:085':[101,[153,155,144,146],101,[146,148,27,31],[153,145]],
 '084:083':[102,[153,155,100,103],102,[141,143,124,128],[153,102]],
 '085:084':[101,[150,151,28,30],101,[149,151,143,147],[150,28]],
 '085:086':[102,[151,153,236,238],101,[166,168,59,64],[151,237]],
 '086:085':[101,[170,172,59,62],102,[147,149,234,238],[170,61]],
 '086:087':[102,[208,211,175,177],101,[103,105,81,85],[208,176]],
 '087:086':[101,[107,109,81,84],102,[204,206,174,179],[107,82]],
 '131:033':[105,[219,223,234,238],102,[170,174,33,37],[221,234]],
 '160:057':[101,[24,27,74,94],102,[173,177,135,143],[27,84]],
 '160:161':[102,[232,234,69,82],101,[61,70,223,227],[232,75]],
 '161:160':[101,[62,72,229,231],102,[223,229,73,84],[67,229]],
 '161:017':[102,[154,167,25,31],103,[34,38,164,169],[160,31]],
 '014:023:alt':[102,[60,71,225,237],103,[86,92,42,48],[67,229]],
 '023:014:alt':[103,[89,97,29,36],102,[67,73,222,228],[93,36]],
 '035:036:alt':[102,[133,143,35,40],104,[220,223,217,222],[138,40]],
 '036:038:alt':[101,[24,28,54,64],102,[219,225,68,72],[28,59]],
 '036:035:alt':[104,[220,227,225,229],102,[133,142,41,45],[223,225]],
 '038:036:alt':[102,[226,231,66,73],101,[29,36,56,62],[226,70]],
 '082:083:alt':[103,[194,195,55,57],103,[145,147,76,80],[194,56]],
 '083:082:alt':[103,[149,150,77,79],103,[190,192,54,58],[149,78]]
};
const neighbors=new Map();
for(const key of Object.keys(rows)){
 if(key.endsWith(':alt'))continue;
 const [from,to]=key.split(':');
 if(!neighbors.has(from))neighbors.set(from,[]);
 neighbors.get(from).push(to);
}
// Original NPC positions and practice areas are landmarks only. They never
// identify a current entity or grant access to its services.
const landmarks=new Map([
 ['rudis-jewel',{map:'067',x:234,y:33,label:'鲁狄斯饰品商人'}],
 ['rudis-armor',{map:'067',x:222,y:23,label:'鲁狄斯防具商人'}],
 ['rudis-weapon',{map:'067',x:225,y:28,label:'鲁狄斯武器商人'}],
 ['rudis-helper',{map:'067',x:171,y:204,label:'鲁狄斯合成助手'}],
 ['beheru-jewel',{map:'060',x:98,y:161,label:'贝赫鲁饰品商人'}],
 ['beheru-armor',{map:'060',x:100,y:171,label:'贝赫鲁防具商人'}],
 ['beheru-weapon',{map:'060',x:98,y:169,label:'贝赫鲁武器商人'}],
 ['beheru-helper',{map:'060',x:179,y:53,label:'贝赫鲁合成助手'}],
 ['supply',     {map:'057',x:100,y:104,label:'道具商人',local:true}],
 ['synthesis',  {map:'057',x:119,y:108,label:'合成师',local:true}],
 ['warehouse', {map:'057',x:72,y:82,label:'仓库管理员'}],
 ['teleporter',{map:'057',x:159,y:101,label:'瞬移能手'}],
 ['guild',      {map:'057',x:70,y:151,label:'贝乐'}],
 ['eckert',    {map:'017',x:202,y:164,label:'埃克特'}],
 ['flying-pig',{map:'017',x:181,y:90,label:'飞天猪活动区',practice:true}],
 ['ling',      {map:'014',x:37,y:61,label:'凌柏林'}],
 ['tree',       {map:'017',x:125,y:87,label:'神树'}],
 ['migrita-shop',{map:'059',x:212,y:101,label:'杂货商人'}],
 ['bumai-shop', {map:'111',x:175,y:120,label:'杂货商人'}],
 ['friendship', {map:'111',x:154,y:106,label:'沃普（只询问）'}],
 ['monas-111', {map:'111',x:133,y:89,label:'莫纳斯'}],
 ['forest-guide',{map:'113',x:63,y:41,label:'卡勒尼'}],
 // T950 observed several species nearby. The point lies within southern
 // XMP layer 1 (128..138,187..208) and never selects or promises a spawn.
 ['wetland',    {map:'014',x:133,y:198,label:'湿地练级点',practice:true}],
 // T1800 observed green vegetables near the belt drop. The southern
 // practice ground is a separate destination, not a reliable quest marker.
 ['green-veg',  {map:'014',x:173,y:122,label:'绿蔬活动区',practice:true}],
 ['hells-shop', {map:'063',x:145,y:174,label:'杂货商人'}],
 ['beheru-shop',{map:'060',x:100,y:87,label:'贝赫鲁杂货商人'}],
 ['rudis-shop', {map:'067',x:115,y:90,label:'鲁狄斯杂货商人'}],
 ['beheru-warehouse',{map:'060',x:98,y:144,label:'贝赫鲁仓库管理员'}],
 ['rudis-warehouse',{map:'067',x:214,y:134,label:'鲁狄斯仓库管理员'}],
 ['fragrant-tree',{map:'015',x:86,y:79,label:'香气之树'}],
 ['ancient-stele',{map:'084',x:119,y:124,label:'久远的石碑'}],
 ['mix-guild',{map:'057',x:145,y:192,label:'合成工会罗伊'}],
 ['town-gear',{map:'057',x:97,y:95,label:'武器装备商人'}],
 ['glory',{map:'057',x:89,y:118,label:'光荣石碑'}],
 ['migrita-arms',{map:'059',x:211,y:49,label:'武器商人'}],
 ['migrita-armor',{map:'059',x:206,y:44,label:'防具商人'}],
 ['migrita-accessory',{map:'059',x:208,y:56,label:'饰品商人'}],
 ['hells-arms',{map:'063',x:192,y:140,label:'武器商人'}],
 ['hells-armor',{map:'063',x:183,y:138,label:'防具商人'}],
 ['hells-accessory',{map:'063',x:183,y:130,label:'饰品商人'}],
 ['demia',{map:'057',x:128,y:86,label:'狄默亚'}],
 ['dracula',{map:'023',x:55,y:69,label:'达Q拉活动区',practice:true}],
 ['mutant-mouth',{map:'015',x:123,y:39,label:'变种大嘴怪活动区',practice:true}],
 // Previous player positions in 160 (t1802-world/pet-skills), not spawn points.
 ['angel-bee',{map:'160',x:48,y:90,label:'天使蜜蜂活动区',practice:true}],
 ['sharp-beetle',{map:'160',x:37,y:102,label:'尖甲虫活动区',practice:true}],
 ['pincer',{map:'161',x:112,y:84,label:'钳子怪活动区',practice:true}],
 ['sphinx',{map:'050',x:119,y:66,label:'斯芬克思活动区',practice:true}],
 ['eye-south',{map:'052',x:122,y:176,label:'变异大眼活动区（南）',practice:true}],
 ['eye-center',{map:'052',x:123,y:117,label:'变异大眼活动区（中）',practice:true}],
 ['eye-north',{map:'052',x:111,y:76,label:'变异大眼活动区（北）',practice:true}],
 ['eye-east',{map:'052',x:167,y:115,label:'变异大眼活动区（东）',practice:true}],
 ['fruit-farm',{map:'059',x:91,y:112,label:'农场主'}],
 ['fruit-vendor',{map:'063',x:189,y:80,label:'水果商贩'}],
 ['tite',       {map:'059',x:173,y:192,label:'媞特'}],
 ['lovid',      {map:'002',x:134,y:121,label:'洛维德'}],
 ['flying-dragon',{map:'002',x:179,y:203,label:'飞天龙活动区',practice:true}],
 // Original mob 85 uses resource 101 on layer 1. The southern rectangle
 // is shared with other monsters. Check current visible targets on arrival.
 ['boxing-rabbit',{map:'025',x:78,y:208,label:'拳击兔活动区',practice:true}],
 ['practice',   {map:'023',x:203,y:149,label:'南侧练级点',practice:true}],
 ['chinchilla', {map:'023',x:98,y:196,label:'龙猫活动区',practice:true}],
 // NPC travel is a separate interaction. None of these landmarks is a gate.
 ['rooney',{map:'059',x:160,y:69,label:'鲁尼'}],
 ['saruni',{map:'115',x:148,y:119,label:'萨鲁你',local:true}],
 ['barret-057',{map:'057',x:159,y:104,label:'巴勒特'}],
 ['alfred-057',{map:'057',x:88,y:131,label:'阿弗莱德'}],
 ['hess-057',{map:'057',x:70,y:126,label:'赫斯'}],
 ['ditt-057',{map:'057',x:152,y:47,label:'合成能手'}],
 ['guild-057',{map:'057',x:121,y:95,label:'兵斌'}],
 ['kelly-057',{map:'057',x:130,y:95,label:'凯利克'}],
 ['eva',{map:'031',x:96,y:191,label:'艾娃（只询问）'}],
 ['odin',{map:'002',x:153,y:156,label:'奥丁（只询问）'}],
 ['shira',{map:'060',x:75,y:58,label:'隋拉（只询问）'}],
 ['heri',{map:'050',x:138,y:98,label:'赫理（只询问）'}],
 ['gordon',{map:'066',x:170,y:171,label:'高登（只询问）'}],
 ['manpis',{map:'015',x:168,y:123,label:'曼皮斯（只询问）'}],
 ['elder',{map:'052',x:45,y:39,label:'村长老奶奶（只询问）'}],
 ['preda',{map:'021',x:191,y:194,label:'普莱达（只询问）'}],
 ['rudis-guard',{map:'031',x:202,y:138,label:'守门者蓝焰恶魔'}],
 ['oasis-035',{map:'035',x:167,y:65,label:'仙人掌'}],
 ['trial-guard',{map:'035',x:203,y:98,label:'哨兵（仅查看条件）'}],
 ['canyon-guide',{map:'131',x:99,y:152,label:'莫纳斯（仅查看目的地）'}],
 ['cavern-keeper',{map:'087',x:120,y:160,label:'卡兰斯（仅查看条件）'}],
 ['oasis-036',{map:'036',x:130,y:69,label:'仙人掌'}],
 ['oasis-038',{map:'038',x:148,y:85,label:'仙人掌'}],
 ['barret-183',{map:'183',x:206,y:126,label:'巴勒特',local:true}],
 ['barret-184',{map:'184',x:206,y:126,label:'巴勒特',local:true}],
 // D020.0.1–5. A route confers no menu or item entitlement.
 ['trial-057',{map:'057',x:71,y:90,label:'体验道具'}],
 ['trial-059',{map:'059',x:126,y:123,label:'体验道具'}],
 ['trial-060',{map:'060',x:93,y:145,label:'体验道具'}],
 ['trial-063',{map:'063',x:66,y:147,label:'体验道具'}],
 ['trial-067',{map:'067',x:212,y:142,label:'体验道具'}],
 ['monas-057',{map:'057',x:162,y:96,label:'莫纳斯',local:true}],
 ['monas-067',{map:'067',x:93,y:169,label:'莫纳斯',local:true}],
 // Preserve all existing legend numbers when adding town services.
 ['expedition-057',{map:'057',x:162,y:105,label:'流氓兔 探险队（只看目的地）'}],
 ['expedition-059',{map:'059',x:91,y:162,label:'流氓兔 探险队（只看入场条件）'}],
 ['expedition-063',{map:'063',x:129,y:73,label:'流氓兔 探险队（只看入场条件）'}],
 ['kambu-057',{map:'057',x:154,y:93,label:'坎布 探险队（只查入场券）'}],
 ['kambu-059',{map:'059',x:99,y:166,label:'坎布 探险队（只查入场券）'}],
 ['kambu-063',{map:'063',x:134,y:106,label:'坎布 探险队（只查入场券）'}],
 ['monas-059',{map:'059',x:91,y:153,label:'莫纳斯',local:true}],
 ['monas-060',{map:'060',x:75,y:74,label:'莫纳斯',local:true}],
 ['monas-063',{map:'063',x:130,y:64,label:'莫纳斯',local:true}],
 ['meet-057',{map:'057',x:117,y:99,label:'交易会合点',local:true,meeting:true}],
 ['debi-057',{map:'057',x:163,y:89,label:'德比'}],
 ['pet-original-057',{map:'057',x:108,y:119,label:'宠物兑换C（原级资格）'}],
 ['pet-level-057',{map:'057',x:118,y:93,label:'宠物兑换B（升降资格）'}],
 ['priest-057',{map:'057',x:92,y:196,label:'蓝祭祀（只看等级）'}]
]);
// Presentation only. An intermediate map must still describe its own exit.
function landmarkLabel(map,destination){
 const site=landmarks.get(destination);
 return site&&site.map===map?site.label:null;
}
function itinerary(map,destination){
 const site=landmarks.get(destination),end=site?.map??destination;
 // A local landmark needs no walking connection to another map.
 if(site?.local)return map===end?[map]:[];
 if(!neighbors.has(map)||!neighbors.has(end))return [];
 const queue=[[map]],seen=new Set([map]);
 for(const path of queue){
  const current=path.at(-1);
  if(current===end)return path;
  for(const next of neighbors.get(current)){
   if(seen.has(next))continue;
   seen.add(next);queue.push([...path,next]);
  }
 }
 return [];
}
function edge(map,destination,alternate=false){
 if(typeof alternate!=='boolean')return null;
 const site=landmarks.get(destination);
 if(site&&site.map===map){
  if(alternate)return null;
  const {x,y}=site,radius=site.meeting?0:site.practice?2:4;
  return Object.freeze({from:map,to:map,destination,kind:site.meeting?'meeting':site.practice?'practice':'supply',
   anchor:Object.freeze({x,y}),radius,bounds:Object.freeze([x-radius,x+radius,y-radius,y+radius])});
 }
 const to=itinerary(map,destination)[1];
 if(!to)return null;
 const row=rows[map+':'+to+(alternate?':alt':'')];
 if(!row)return null;
 const [attr,bounds,arrivalLayer,arrival]=row;
 return Object.freeze({from:map,to,destination,attr,bounds:Object.freeze([...bounds]),arrivalLayer,
  arrival:Object.freeze([...arrival]),...(alternate?{alternate:true}:{})});
}
// Static map annotations share the planner's gate and landmark definitions.
function markers(map){
 const result=(neighbors.get(map)||[]).map(to=>{
  const [x,y]=rows[map+':'+to][4];
  return {to,x,y};
 });
 for(const [destination,site] of landmarks)if(site.map===map){
  result.push({destination,x:site.x,y:site.y,label:site.label});
 }
 // Append after landmarks so existing minimap numbers remain stable.
 for(const to of neighbors.get(map)||[]){
  const row=rows[map+':'+to+':alt'];
  if(row){const [x,y]=row[4];result.push({to,x,y,alternate:true})}
 }
 return result;
}
const canonical=e=>e&&equal(e,edge(e.from,e.destination,e.alternate));
const pointEdge=e=>e.kind==='supply'||e.kind==='practice'||e.kind==='meeting';
function landingMatches(e,map,cell){
 return !!canonical(e)&&!pointEdge(e)&&map===e.to&&pair(cell)&&inBox({x:cell[0],y:cell[1]},e.arrival);
}
function read(frame,e){
 if(!canonical(e)||!frame||!N||!C)return null;
 const {live,world,data,nav,sim,collision}=frame,p=collision?.projection;
 if(!live?.ready||!world||!data||!nav||!sim||live.collision?.status!=='active'||live.collision.current!==collision||
    world.map!==e.from||data.map!==e.from||p?.map!==e.from||p.status!=='active'||p.epoch!==live.epoch||
    !integer(live.epoch)||!integer(live.generation)||!integer(p.entry_generation,1)||!integer(p.revision)||
    p.width!==256||p.height!==256||data.width!==256||data.height!==256||nav.width!==256||nav.height!==256||
    !nav.collisionActive||!integer(nav.collisionRevision)||!C.resource(data)||p.map_sha256!==C.resource(data)||
    p.schema!==1||p.profile!==C.PROFILE||p.scope!==C.SCOPE||p.complete!==false||typeof p.initial_list_observed!=='boolean'||
    !(nav.flags instanceof Uint8Array)||nav.flags.length!==65536||!(collision.flags instanceof Uint8Array)||
    !(collision.metadata instanceof Uint8Array)||collision.metadata.length!==131072||!bytesEqual(nav.flags,collision.flags)||
    world.owner_motion_eligibility?.epoch!==live.epoch||world.owner_motion_eligibility.entry_generation!==p.entry_generation||
    world.entry_generation!==undefined&&world.entry_generation!==p.entry_generation||
    !integer(world.player?.hp,1,65535)||world.player.status===1||!integer(world.player.entity_id,0,8191)||
    typeof world.player.name!=='string'||!world.player.name||!integer(world.player.type,0,255)||
    live.pending?.size!==0||live.movingPost||world.combat?.target||Object.keys(world.pickup_pending||{}).length||
    !Array.isArray(sim.pets)||!Array.isArray(sim.updates)||sim.updates.length)return null;
 for(const key of ['inventory_operation','skill_operation','pet_operation','shop_operation']){
  const op=world[key];if(op&&op.prior_session!==true&&!['confirmed','rejected'].includes(op.status))return null;
 }
 const actors=[sim.player,...sim.pets];
 if(!Array.isArray(live.slots)||live.slots.length!==actors.length||new Set(live.slots).size!==actors.length||
    live.ownerRevision===null||!integer(live.ownerRevision))return null;
 const members=[];
 for(const a of actors){
  const m=live.motion?.get(a?.serverSlot),pet=a?.serverSlot?live.ownerPets?.['0:'+(a.serverSlot-1)]:null;
  const proof=world.owner_motion_eligibility;
  // Real 66 entry seed has no revision. Only this exact stationary owner
  // envelope shares the existing hydrate/track comparison baseline of zero.
  // Keep the raw record untouched: null, malformed and ordinary missing
  // revisions are not entry seeds, and later raw drift still invalidates.
  const entrySeed=a?.serverSlot===0&&a.generation===0&&a.motionRevision===0&&m?.slot===0&&m.generation===0&&
   m.motion_revision===undefined&&m.position_valid===true&&!m.position_requires_resync&&pair(m.cell)&&pair(m.target)&&
   equal(m.cell,m.target)&&point(a.cell)&&a.cell.x===m.cell[0]&&a.cell.y===m.cell[1]&&
   proof.kind==='entry'&&integer(proof.generation,1)&&proof.confirmed===false&&proof.target===null&&proof.motion_revision===null&&
   proof.epoch===live.epoch&&proof.entry_generation===p.entry_generation;
  const motionRevision=integer(m?.motion_revision)?m.motion_revision:entrySeed?0:null;
  if(!a||!integer(a.serverSlot,0,3)||!live.slots.includes(a.serverSlot)||actors.filter(v=>v.serverSlot===a.serverSlot).length!==1||
     !integer(a.generation)||!point(a.cell)||!point(a.target)||!Array.isArray(a.history)||!a.history.length||!a.history.every(point)||
     a.action||a.segment||!Array.isArray(a.route)||a.route.length||!m||m.generation!==a.generation||
     motionRevision===null||!pair(m.cell)||!pair(m.target)||
     pet&&(![0,1].includes(pet.variant)||pet.generation!==a.generation)||a.serverSlot&&!pet)return null;
  members.push({actor:a,motion:m,motionRevision,pet,variant:a.serverSlot?pet.variant:0});
 }
 if(sim.player.serverSlot!==0)return null;
 if(pointEdge(e)&&(members[0].motion.position_valid!==true||members[0].motion.position_requires_resync))return null;
 const metadata=new DataView(collision.metadata.buffer,collision.metadata.byteOffset,collision.metadata.byteLength);
 const allowed=p=>point(p)&&(metadata.getUint16(2*(p.x*256+p.y),true)<100||
    !pointEdge(e)&&metadata.getUint16(2*(p.x*256+p.y),true)===e.attr&&inBox(p,e.bounds));
 return {frame,members,allowed,metadata};
}
function supplyEnvelope(r,e){
 return withinNpcRange(r.members[0].motion,r.frame.sim.player.cell,r.frame.nav,[e.anchor.x,e.anchor.y]);
}
function withinNpcRange(m,a,nav,destination){
 if(!pair(m?.cell)||!pair(m.target)||!point(a)||!pair(destination)||!nav)return false;
 const near=p=>Math.max(Math.abs(p[0]-destination[0]),Math.abs(p[1]-destination[1]));
 const [c,t]=[m.cell,m.target];
 if(t[0]!==a.x||t[1]!==a.y||!nav.walkable({x:c[0],y:c[1]})||
    !nav.walkable({x:t[0],y:t[1]})||near(c)>16||near(t)>16)return false;
 // Existing reported_near radius16 bound. This proves only a planning
 // envelope around the landmark; fresh NPC identity/catalog remain required.
 const dx=Math.abs(c[0]-t[0]),dy=Math.abs(c[1]-t[1]);
 return Math.max(dx,dy)<=1||near(t)+Math.floor((Math.max(dx,dy)+dx+dy)/2)<=16;
}
function walkEnvelope(r){
 const m=r.members[0].motion,a=r.frame.sim.player.cell,c={x:m.cell[0],y:m.cell[1]};
 if(m.target[0]!==a.x||m.target[1]!==a.y||!r.allowed(c)||!r.frame.nav.walkable(c))return false;
 // A walking destination without a service has no NPC service radius. Preserve the reported
 // segment and the same native/mask budget used before dispatch instead.
 const reported=r.frame.nav.findNative(c,a,0);
 return reported.status==='ok'&&reported.path.length<=49&&reported.path.every(r.allowed);
}
const pointEnvelope=(r,e)=>e.kind!=='supply'?walkEnvelope(r):supplyEnvelope(r,e);
function exitCell(r,e,p){
 return inBox(p,e.bounds)&&r.metadata.getUint16(2*(p.x*256+p.y),true)===e.attr;
}
// Being on a gate is evidence for waiting only. Local landmarks retain
// their own arrival contract and no gate observation can produce a command.
function atExit(frame,e){
 try{
  if(!e||pointEdge(e))return false;
  const r=read(frame,e);if(!r)return false;
  const p=frame.sim.player.cell,m=r.members[0].motion;
  return m.position_valid===true&&!m.position_requires_resync&&exitCell(r,e,p)&&
   frame.nav.walkable(p)&&m.target[0]===p.x&&m.target[1]===p.y;
 }catch(_){return false}
}
function arrived(frame,e){
 try{
  if(!e||!pointEdge(e))return false;
  const r=read(frame,e),p=frame?.sim?.player?.cell;
  return !!r&&inBox(p,e.bounds)&&r.allowed(p)&&frame.nav.walkable(p)&&pointEnvelope(r,e);
 }catch(_){return false}
}
const actorState=a=>({slot:a.serverSlot,generation:a.generation,cell:a.cell,target:a.target,pos:a.pos,history:a.history,
 action:a.action,route:a.route,segment:a.segment,motionRevision:a.motionRevision,budget:a.budget,deadline:a.deadline});
const petState=p=>p?{generation:p.generation,resource:p.resource,variant:p.variant,status:p.status,hp:p.hp}:null;
const CONTEXT=Symbol('daily-route-frame');
function bind(r,e){
 const f=r.frame,{live,world,data,nav,sim,collision}=f,p=collision.projection;
 const stamp={epoch:live.epoch,generation:live.generation,entry:p.entry_generation,revision:p.revision,
  navRevision:nav.collisionRevision,ownerRevision:live.ownerRevision,slots:JSON.stringify(live.slots),
  player:JSON.stringify([world.player.name,world.player.type,world.player.entity_id,world.player.hp,world.player.status]),
  projection:JSON.stringify(p),ownerMotion:JSON.stringify(world.owner_motion_eligibility)};
 const refs={live,world,data,nav,sim,collision,projection:p,flags:nav.flags,collisionFlags:collision.flags,metadata:collision.metadata,player:world.player};
 const flags=nav.flags.slice(),metadata=collision.metadata.slice();
 const actors=r.members.map(m=>({actor:m.actor,motion:m.motion,pet:m.pet,
  state:JSON.stringify(actorState(m.actor)),motionState:JSON.stringify(m.motion),petState:JSON.stringify(petState(m.pet))}));
 const current=next=>{
  const fresh=read(next,e);if(!fresh)return false;
  const l=next.live,w=next.world,c=next.collision;
  return Object.entries(refs).every(([k,v])=>(k==='projection'?c.projection:k==='flags'?next.nav.flags:
   k==='collisionFlags'?c.flags:k==='metadata'?c.metadata:k==='player'?w.player:next[k])===v)&&
   l.epoch===stamp.epoch&&l.generation===stamp.generation&&c.projection.entry_generation===stamp.entry&&
   c.projection.revision===stamp.revision&&next.nav.collisionRevision===stamp.navRevision&&l.ownerRevision===stamp.ownerRevision&&
   JSON.stringify(l.slots)===stamp.slots&&JSON.stringify([w.player.name,w.player.type,w.player.entity_id,w.player.hp,w.player.status])===stamp.player&&
   JSON.stringify(c.projection)===stamp.projection&&JSON.stringify(w.owner_motion_eligibility)===stamp.ownerMotion&&
   bytesEqual(next.nav.flags,flags)&&bytesEqual(c.flags,flags)&&bytesEqual(c.metadata,metadata)&&actors.length===fresh.members.length&&
   actors.every((old,i)=>{const m=fresh.members[i];return old.actor===m.actor&&old.motion===m.motion&&old.pet===m.pet&&
    old.state===JSON.stringify(actorState(m.actor))&&old.motionState===JSON.stringify(m.motion)&&old.petState===JSON.stringify(petState(m.pet))});
 };
 return Object.freeze({[CONTEXT]:true,edge:e,...refs,epoch:stamp.epoch,generation:stamp.generation,entry_generation:stamp.entry,
  collisionRevision:stamp.revision,actors:Object.freeze(actors.map(m=>Object.freeze({actor:m.actor,motion:m.motion,pet:m.pet}))),current});
}
function nativePlan(r,goal){
 const {nav,sim}=r.frame;
 const pets=sim.pets.map(a=>({...a,variant:r.members.find(m=>m.actor===a).variant}));
 return N.planPartyMove(nav,sim.player,pets,goal,{route:'native',maxSteps:8,maxNativeSteps:9});
}
function pathsValid(r,p){
 if(!p||p.status!=='ok'||!point(p.target)||!Array.isArray(p.path)||p.path.length<2||p.path.length>10||
    !p.path.every(r.allowed)||!Array.isArray(p.actors)||!Array.isArray(p.targets))return false;
 const active=r.members.filter(m=>!m.actor.serverSlot||m.variant===0);
 if(p.actors.length!==active.length||new Set(p.actors.map(a=>a.slot)).size!==active.length)return false;
 for(const expected of active){
  const a=p.actors.find(a=>a.slot===expected.actor.serverSlot);
  if(!a||a.generation!==expected.actor.generation||!pair(a.target))return false;
  const to={x:a.target[0],y:a.target[1]},channel=a.slot?1:0;
  const local=r.frame.nav.findNative(expected.actor.cell,to,channel);
  const reported=r.frame.nav.findNative({x:expected.motion.cell[0],y:expected.motion.cell[1]},to,channel);
  if(local.status!=='ok'||reported.status!=='ok'||local.path.length>17||reported.path.length>49||
     !local.path.every(r.allowed)||!reported.path.every(r.allowed))return false;
 }
 const owner=p.actors.find(a=>a.slot===0);
 return owner&&owner.target[0]===p.target.x&&owner.target[1]===p.target.y;
}
function checked(r,e,goal,remaining){
 let p=nativePlan(r,goal);
 if(!pathsValid(r,p))return null;
 // Root dispatches the returned next target with these same native limits.
 goal={...p.target};p=nativePlan(r,goal);
 if(!pathsValid(r,p)||!same(p.target,goal))return null;
 return Object.freeze({status:'ok',goal:Object.freeze(goal),edge:e,context:bind(r,e),
  actors:Object.freeze(p.actors.map(a=>Object.freeze({...a,target:Object.freeze([...a.target])}))),
  targets:Object.freeze(p.targets.map(a=>Object.freeze([...a]))),remaining});
}
// Propagate costs backwards from all currently legal cells in one pass.
// The undirected grid uses Navigation.edge (including blocked corners). This
// field stores geometry only. Every step still needs a fresh native plan and
// a complete dispatch proof for the current members and server positions.
const costFields=new WeakMap();
function costs(r,e,destination){
 const {nav,collision}=r.frame,p=collision.projection;
 const last=costFields.get(nav),key=JSON.stringify(e);
 if(last&&last.projection===p&&last.revision===p.revision&&last.entry===p.entry_generation&&
    last.key===key&&bytesEqual(last.flags,nav.flags)&&bytesEqual(last.metadata,collision.metadata))return last;
 const safe=new N.Navigation(256,256,nav.flags);
 const size=65536,cost=new Float64Array(size),nearest=new Uint16Array(size);
 const queue=new Uint16Array(size),queued=new Uint8Array(size);
 let head=0,tail=0;
 cost.fill(Infinity);
 for(let x=0;x<256;x++)for(let y=0;y<256;y++){
  const cell={x,y},id=safe.id(cell);
  if(!r.allowed(cell))safe.flags[id]|=7;
  else if(inBox(cell,e.bounds)&&destination(cell)&&safe.walkable(cell)){
   cost[id]=0;nearest[id]=id;queue[tail++]=id;queued[id]=1;
  }
 }
 // A cell can improve after first discovery (diagonals cost sqrt(2)).
 // Revisit on improvement, with at most one queued copy of each cell.
 while(head<tail){
  const id=queue[head++%size],a=safe.cell(id);queued[id]=0;
  for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
   const b={x:a.x+dx,y:a.y+dy};
   if(!safe.edge(a,b))continue;
   const j=safe.id(b),next=cost[id]+(dx&&dy?Math.SQRT2:1);
   if(next>=cost[j]-1e-9)continue;
   cost[j]=next;nearest[j]=nearest[id];
   if(!queued[j]){queue[tail++%size]=j;queued[j]=1}
  }
 }
 const field={safe,cost,nearest,key,projection:p,revision:p.revision,entry:p.entry_generation,
  flags:nav.flags.slice(),metadata:collision.metadata.slice()};
 costFields.set(nav,field);return field;
}
function plan(frame,e){
 try{
  const r=read(frame,e);if(!r)return {status:'unavailable',reason:'current-frame'};
  const {nav,sim}=frame,from=sim.player.cell;
  if(!nav.walkable(from))return {status:'no-route',reason:'blocked-origin',edge:e};
  const destination=p=>pointEdge(e)?inBox(p,e.bounds)&&r.allowed(p)&&nav.walkable(p):exitCell(r,e,p);
  if(destination(from))return pointEdge(e)?(pointEnvelope(r,e)?
   (e.kind!=='supply'?{status:'at-'+e.kind,edge:e}:{status:'at-service',edge:e,requiresFreshService:true}):
   {status:'unavailable',reason:e.kind!=='supply'?e.kind+'-motion-unconfirmed':'service-motion-unconfirmed',edge:e}):{status:'at-exit',edge:e};
  // 082→083: the edge cell (194,199) left the player on floor two.
  // Both verified crossings used the central marker. Keep the full exit
  // mask for the waiting check above, but never aim at an unverified edge.
  const marker=e.from==='082'&&e.to==='083'?rows[e.alternate?'082:083:alt':'082:083'][4]:null;
  const landing=p=>!marker||p.x===marker[0]&&p.y===marker[1];
  const {safe,cost,nearest}=costs(r,e,p=>destination(p)&&landing(p)),id=safe.id(from),before=cost[id];
  if(!Number.isFinite(before))return {status:'no-route',reason:'no-current-gate-path',edge:e};
  const route=safe.find(from,safe.cell(nearest[id]));
  if(route.status!=='ok')return {status:'no-route',reason:'no-current-gate-path',edge:e};
  const progress=p=>{
   if(!p||marker&&destination(p.goal)&&!landing(p.goal))return null;
   // 1707 may keep both the start and the target of the last move.
   // Finish on an adjacent step so our own endpoints fit the trade gate.
   // The peer's endpoints still need an independent check at invitation.
   if(e.kind==='meeting'&&destination(p.goal)&&
      Math.max(Math.abs(from.x-p.goal.x),Math.abs(from.y-p.goal.y))>1)return null;
   const remaining=cost[safe.id(p.goal)];
   return remaining<before-1e-6?Object.freeze({...p,remaining,previousRemaining:before}):null;
  };
  // Nearby fallbacks can share candidates with the primary path.
  const candidateCache=new Map(),candidate=goal=>{
   const key=goal.x+','+goal.y;
   if(!candidateCache.has(key))candidateCache.set(key,progress(checked(r,e,goal,null)));
   return candidateCache.get(key);
  };
  const {path}=route;
  for(let i=Math.min(8,path.length-1);i>0;i--){
   const p=candidate(path[i]);if(!p)continue;
   // At a tight bend, the next report can still name this segment's start
   // as C. If native steering from here stalls just beyond the proposed
   // endpoint, leave one A* cell in reserve for the turn. This only ranks
   // fully checked current moves; the next frame must supply its own C/T.
   if(i>1&&path[i+1]&&same(p.goal,path[i])&&nav.findNative(from,path[i+1]).status==='stalled'){
    const shorter=candidate(path[i-1]);
    if(shorter&&same(shorter.goal,path[i-1]))return shorter;
   }
   return p;
  }
  // Existing T944 eight-neighbour progress fallback; no hypothetical position bridge.
  const alternatives=[];
  for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
   if(!dx&&!dy)continue;
   const goal={x:from.x+dx,y:from.y+dy};if(!r.allowed(goal)||!safe.walkable(goal))continue;
   const p=candidate(goal);if(!p||!same(p.goal,goal))continue;
   alternatives.push({p,remaining:p.remaining});
  }
  alternatives.sort((a,b)=>a.remaining-b.remaining||a.p.goal.x-b.p.goal.x||a.p.goal.y-b.p.goal.y);
  return alternatives.length?alternatives[0].p:{status:'no-route',reason:'native-segment-unavailable',edge:e};
 }catch(_){return {status:'unavailable',reason:'invalid-frame'}}
}
function valid(frame,p,actualPlan){
 try{
  if(p?.status!=='ok'||p.context?.[CONTEXT]!==true||p.context.edge!==p.edge||!canonical(p.edge)||!p.context.current(frame))return false;
  const r=read(frame,p.edge);
  if(!r||!pathsValid(r,actualPlan)||!same(actualPlan.target,p.goal))return false;
  const sorted=a=>[...a].sort((a,b)=>a.slot-b.slot);
  // planMove may order targets by live.slots; actor mapping owns the comparison.
  if(!equal(sorted(actualPlan.actors),sorted(p.actors)))return false;
  if(actualPlan.targets.length!==frame.live.slots.length)return false;
  return frame.live.slots.every((slot,i)=>{
   const a=actualPlan.actors.find(a=>a.slot===slot),m=r.members.find(m=>m.actor.serverSlot===slot);
   return pair(actualPlan.targets[i])&&equal(actualPlan.targets[i],a?a.target:[m.actor.cell.x,m.actor.cell.y]);
  });
 }catch(_){return false}
}
const api=Object.freeze({edge,plan,valid,arrived,atExit,landingMatches,itinerary,landmarkLabel,markers,withinNpcRange});
if(typeof module==='object'&&module.exports)module.exports=api;else root.DailyRoute=api;
})(typeof window==='object'?window:globalThis);
