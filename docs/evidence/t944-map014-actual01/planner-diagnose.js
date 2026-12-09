const fs=require('fs'),vm=require('vm');
const root='/Users/jun/Repos/lrmm-web';
const N=require(root+'/web/navigation.js');
const r=JSON.parse(fs.readFileSync(root+'/var/t944-map014-actual01/report.json'));
const s=r.steps.find(z=>z.step==='failed_current').state,m=s.latest[0],last=r.moves.at(-1).plan;
const flags=Uint8Array.from(Buffer.from(s.world.map_collision.flags_b64,'base64'));
const bytes=Buffer.from(s.world.map_collision.metadata_b64,'base64'),meta=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
const nav=new N.Navigation(256,256,flags),safe=new N.Navigation(256,256,flags),from=last.target;
const bounds=[160,167,28,35],attr=102;
const allowed=p=>p.x>=0&&p.x<256&&p.y>=0&&p.y<256&&(meta.getUint16(2*(p.x*256+p.y),true)<100||meta.getUint16(2*(p.x*256+p.y),true)===attr&&p.x>=160&&p.x<=167&&p.y>=28&&p.y<=35);
for(let x=0;x<256;x++)for(let y=0;y<256;y++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
const player={cell:from,history:[from,from,from],serverSlot:0,generation:0,action:0,route:[],segment:null};
const w={nav,sim:{player,pets:[]},live:{ready:true,pending:new Set(),epoch:s.epoch,generation:last.stream},planMove:(goal,opts)=>N.planPartyMove(nav,player,[],goal,opts)};
const planCode=fs.readFileSync(root+'/tests/browser/test_map113_live.py','utf8').match(/PLAN = r'''([\s\S]*?)'''/)[1];
const context={worldPreview:w,WorldNavigation:N,atob:x=>Buffer.from(x,'base64').toString('binary'),Uint8Array,DataView,Error};
const plan=vm.runInNewContext('('+planCode+')',context);
let reproduced;try{reproduced=plan({state:s,gate:attr,bounds,goal:null})}catch(e){reproduced=e.message}
const routes=[];for(let x=160;x<=167;x++)for(let y=28;y<=35;y++){const goal={x,y},route=safe.find(from,goal);if(allowed(goal)&&route.status==='ok')routes.push(route)}routes.sort((a,b)=>a.path.length-b.path.length);
const opts={route:'astar',maxSteps:8,maxNativeSteps:9};
const evaluate=goal=>{const p=w.planMove(goal,opts);if(p.status!=='ok'||p.path.length<2)return {goal,status:p.status};const local=nav.findNative(from,p.target),reported=nav.findNative({x:m.cell[0],y:m.cell[1]},p.target);return{goal,target:p.target,status:p.status,local:local.status,localLength:local.path.length,reported:reported.status,reportedLength:reported.path.length,reportedEnd:reported.path.at(-1),safe:local.path.every(allowed)&&reported.path.every(allowed),valid:local.status==='ok'&&reported.status==='ok'&&local.path.length<=17&&reported.path.length<=49&&local.path.every(allowed)&&reported.path.every(allowed)}};
const reasons={},unique={};for(const route of routes)for(let i=Math.min(8,route.path.length-1);i>0;i--){const z=evaluate(route.path[i]);unique[JSON.stringify(z.goal)]=z;reasons[z.reported??z.status]=(reasons[z.reported??z.status]||0)+1}
const alternatives=[];for(let dx=-8;dx<=8;dx++)for(let dy=-8;dy<=8;dy++){const goal={x:from.x+dx,y:from.y+dy};if(!allowed(goal))continue;const z=evaluate(goal);if(z.valid){const remaining=safe.find(z.target,{x:160,y:35});if(remaining.status==='ok')alternatives.push({...z,remaining:remaining.path.length})}}
alternatives.sort((a,b)=>a.remaining-b.remaining||a.localLength-b.localLength);
const out={sourceCommit:r.source_commit,simFrom:from,reportedFrom:m.cell,reproduced,routeCount:routes.length,shortest:routes[0].path.length,reasons,candidates:Object.values(unique),alternatives:alternatives.slice(0,12)};
fs.writeFileSync('/private/tmp/lrmm-t946-review/diagnosis.json',JSON.stringify(out,null,2));console.log(JSON.stringify(out,null,2));
const cost=p=>p.slice(1).reduce((v,b,i)=>v+Math.hypot(b.x-p[i].x,b.y-p[i].y),0);
const closestCost=start=>{let best=Infinity;for(let x=160;x<=167;x++)for(let y=28;y<=35;y++){const q=safe.find(start,{x,y});if(q.status==='ok')best=Math.min(best,cost(q.path));}return best};
const adjacent=[];for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){if(!dx&&!dy)continue;const z=evaluate({x:from.x+dx,y:from.y+dy});if(z.valid)adjacent.push({...z,gateCost:closestCost(z.target)})}
console.log(JSON.stringify({currentGateCost:closestCost(from),adjacent},null,2));
const nextFrom={x:67,y:95};player.cell=nextFrom;
const nextState=JSON.parse(JSON.stringify(s));nextState.latest[0].cell=[67,96];nextState.latest[0].target=[67,95];
try{const next=plan({state:nextState,gate:attr,bounds,goal:null});console.log('OFFLINE hypothetical next planning:',JSON.stringify({goal:next.goal,target:next.target,paths:next.paths}));}catch(e){console.log('OFFLINE hypothetical next:',e.message)}
