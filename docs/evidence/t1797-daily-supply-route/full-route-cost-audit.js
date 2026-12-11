const {frame}=require('./full-route-audit.js'),path=require('node:path');
const D=require(path.resolve(__dirname,'../../../web/daily-route.js')),N=require(path.resolve(__dirname,'../../../web/navigation.js'));
const e=D.edge('003','023'),f=frame('003',{x:114,y:139}),view=new DataView(f.collision.metadata.buffer),safe=new N.Navigation(256,256,f.nav.flags);
const allowed=p=>{const a=view.getUint16(2*(p.x*256+p.y),true);return a<100||a===e.attr&&p.x>=e.bounds[0]&&p.x<=e.bounds[1]&&p.y>=e.bounds[2]&&p.y<=e.bounds[3]};
for(let x=0;x<256;x++)for(let y=0;y<256;y++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
const cost=p=>p.slice(1).reduce((n,b,i)=>n+Math.hypot(b.x-p[i].x,b.y-p[i].y),0),rows=[];
for(const cell of [{x:112,y:143},{x:114,y:139},{x:114,y:141},{x:116,y:142}]){
 const routes=[];
 for(let x=e.bounds[0];x<=e.bounds[1];x++)for(let y=e.bounds[2];y<=e.bounds[3];y++){
  if(view.getUint16(2*(x*256+y),true)!==e.attr)continue;
  const p=safe.find(cell,{x,y});if(p.status==='ok')routes.push({goal:{x,y},cost:cost(p.path),path:p.path});
 }
 routes.sort((a,b)=>a.cost-b.cost);const best=routes[0];
 rows.push({cell,min_remaining_cost:best.cost,exit:best.goal,astar_first8:best.path.slice(0,9)});
}
console.log(JSON.stringify({scope:'fresh synthetic exact masked A* minimum over legal current gate cells; diagonal sqrt(2)',rows},null,2));
