// Synthetic actor state and no transport. Real browser loaders, images, navigation and canvas.
async ({map,zone,cell,entry,quests})=>{
 const check=(ok,what)=>{if(!ok)throw Error(map+' '+what)};
 const probe=globalThis.probe??={
  mini:new MinimapUI(),music:new MapBGMUI({storage:null,source:'remake'}),
  canvas:document.getElementById('world')
 };
 const {mini,music,canvas}=probe;
 const pos=WorldNavigation.gridToWorld(...cell),player={cell:{x:cell[0],y:cell[1]},pos};
 const pets=[0,1,2].map(slot=>({id:'p'+slot,slot,hp:1,kind:[2,5,85][slot]}));
 const actors=new Map(pets.map(p=>[p.id,{row:{...p,mine:true},pos}]));
 const world={map,pets,player:{map,id:'offline',type:0},maps:[{map}]};
 const exits=zone.portals.map(g=>({to:g.to,x:g.exit[0],y:g.exit[1],label:g.to}));
 const routes={markers:()=>exits,edge:(_,key)=>exits.find(x=>x.to===key)};
 const state={world,map,routes,source:'remake',phase:'online',connected:true,ready:true,entry_generation:entry,epoch:1};
 music.sync(state,1);
 check(music.context?.track===zone.bgm,'track');
 mini.sync(state,1);
 check(mini.canvas.hidden,'old map still visible');
 const camera={x:pos.x-320,y:pos.y-200};
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 const view={token:{},state,self:{ready:Promise.resolve(),avatar:{current:true}},canvas,
   draw(){WorldScene.begin({...this.assets,ctx,camera,player,buffered:true}).finish()},hud(){}};
 await RemakeWorld.prototype.load.call(view,view.token);
 const {data,ground,objects,nav}=view.assets;
 check(data.map===map && objects.naturalWidth>0 && ground.naturalWidth>0,'atlas');
 const colors=new Set(new Uint32Array(ctx.getImageData(0,0,640,400).data.buffer)).size;
 check(colors>16,'empty scenery');
 check(nav.walkable(player.cell)&& !nav.walkable({x:-1,y:0}),'landing');
 const blocked=nav.flags.findIndex(x=>x===7);
 check(blocked>=0 && !nav.walkable({x:blocked>>8,y:blocked%256}),'collision');
 const frame={data,ground,liveMode:true,ready:true,generation:1,world,player,pets:actors,
   epoch:1,entry_generation:entry,destination:''};
 mini.paint(frame);
 await mini.atlas.decode();
 mini.paint(frame);
 check(mini.terrain?.native&&mini.terrain.labels.points.length===exits.length,'marker count');
 check(mini.canvas.getAttribute('aria-label').includes('出战宠物 1、2、3'),'party legend');
 const rgb=mini.ctx.getImageData(0,0,560,280).data;
 const palette=new Set();
 for(let i=0;i<rgb.length;i+=4)palette.add((rgb[i]<<16)|(rgb[i+1]<<8)|rgb[i+2]);
 check([0xffdb65,0x63e1ff,0xff96c8,0x00ff00].every(c=>palette.has(c)),'pet/owner pixels');
 for(const gate of exits){
   check(nav.walkable(gate),'gate collision');
   mini.paint({...frame,destination:gate.to});
   check(mini.legend.textContent.includes('往'+gate.to+'（本段目标）'),'highlight');
 }
 const tasks=quests.map(q=>({...q,state:0}));
 const journal={data:{quests:{rows:tasks},skills:{}},zone:map};
 // Repeated NPC names at one cell must expose the next stage after the earlier one completes.
 for(const q of tasks){
   const point=WorldNavigation.gridToWorld(...q.cell);
   const hits=[],labels=[];
   RemakeAdventure.prototype.queue.call(journal,ctx,{x:point.x-320,y:point.y-240},
     c=>WorldNavigation.gridToWorld(...c),(_,text)=>labels.push(text),hits);
   const hit=hits.find(h=>h.id===q.id);
   check(hit&&hit.action==='quest'&&hit.x>=0&&hit.y>=0&&hit.y+hit.h<=400&&labels.includes('◆ '+q.npc),'NPC '+q.id);
   q.state=2;
 }
 mini.paint({...frame,entry_generation:entry-1});
 check(mini.canvas.hidden && mini.legend.hidden,'stale entry');
 mini.paint(frame);
 check(!mini.canvas.hidden,'valid entry');
 return {map,cell,colors,gates:exits.length,track:zone.bgm,quests:tasks.map(q=>q.id),pets:3,
   terrain:[ground.naturalWidth,ground.naturalHeight],objects:[objects.naturalWidth,objects.naturalHeight]};
}
