const {frame}=require('./full-route-audit.js'),path=require('node:path');
const D=require(path.resolve(__dirname,'../../../web/daily-route.js')),N=require(path.resolve(__dirname,'../../../web/navigation.js'));
const start={x:116,y:142},reported={x:112,y:143},f=frame('003',start),e=D.edge('003','023');
f.live.motion.get(0).cell=[reported.x,reported.y];
const view=new DataView(f.collision.metadata.buffer),safe=new N.Navigation(256,256,f.nav.flags);
const allowed=p=>{const a=view.getUint16(2*(p.x*256+p.y),true);return a<100||a===e.attr&&p.x>=e.bounds[0]&&p.x<=e.bounds[1]&&p.y>=e.bounds[2]&&p.y<=e.bounds[3]};
for(let x=0;x<256;x++)for(let y=0;y<256;y++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
const cost=p=>p.slice(1).reduce((n,b,i)=>n+Math.hypot(b.x-p[i].x,b.y-p[i].y),0),routes=[],cache=new Map();
for(let x=e.bounds[0];x<=e.bounds[1];x++)for(let y=e.bounds[2];y<=e.bounds[3];y++){
 if(view.getUint16(2*(x*256+y),true)!==e.attr)continue;
 const p=safe.find(start,{x,y});if(p.status==='ok')routes.push(p);
}
const remaining=goal=>{
 const key=goal.x+','+goal.y;if(cache.has(key))return cache.get(key);
 let result=Infinity;for(const route of routes){const p=safe.find(goal,route.path.at(-1));if(p.status==='ok')result=Math.min(result,cost(p.path))}
 cache.set(key,result);return result;
};
const before=remaining(start),primary=new Map();
for(const r of routes)for(let i=Math.min(8,r.path.length-1);i>0;i--)primary.set(r.path[i].x+','+r.path[i].y,r.path[i]);
function inspect(goal,kind){
 const local=f.nav.findNative(start,goal),server=f.nav.findNative(reported,goal),plan=N.planPartyMove(f.nav,f.sim.player,[],goal,{route:'native',maxSteps:8,maxNativeSteps:9});
 const row={kind,requested:goal,walkable:safe.walkable(goal),allowed:allowed(goal),requested_cost:remaining(goal),
  requested_local:{status:local.status,path:local.path},requested_reported:{status:server.status,path:server.path},plan_status:plan.status,reject:[]};
 if(plan.status!=='ok'){row.reject.push('native-plan-'+plan.status);return row}
 const actualLocal=f.nav.findNative(start,plan.target),actualReported=f.nav.findNative(reported,plan.target);
 row.actual={target:plan.target,cost:remaining(plan.target),local_status:actualLocal.status,reported_status:actualReported.status,
  local_points:actualLocal.path.length,reported_points:actualReported.path.length};
 if(kind==='neighbor'&&(plan.target.x!==goal.x||plan.target.y!==goal.y))row.reject.push('fallback-requires-exact-neighbor');
 if(actualLocal.status!=='ok'||actualReported.status!=='ok')row.reject.push('native-local-or-reported-failure');
 if(actualLocal.path.length>17||actualReported.path.length>49)row.reject.push('native-path-budget');
 if(!actualLocal.path.every(allowed)||!actualReported.path.every(allowed))row.reject.push('exit-mask');
 if(!(row.actual.cost<before-1e-6))row.reject.push('no-strict-gate-cost-decrease');
 return row;
}
const neighbors=[];for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++)if(dx||dy)neighbors.push(inspect({x:start.x+dx,y:start.y+dy},'neighbor'));
console.log(JSON.stringify({scope:'offline synthetic stopped frame; no old request reuse',start,reported_C:reported,reported_T:start,before,
 module_result:D.plan(f,e),primary:[...primary.values()].map(p=>inspect(p,'primary')),neighbors},null,2));
