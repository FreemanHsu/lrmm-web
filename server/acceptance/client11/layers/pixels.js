c=>{
 const ctx=c.getContext('2d'),w=c.width,h=c.height,colors=[0xffdb65,0x63e1ff,0xff96c8,0x00ff00];
 const world=document.querySelector('#world'),cell=world.dataset.cell.split(',').map(Number);
 const project=([x,y])=>[Math.trunc((x+y+1)*32*278/16384)*w/280,
   (Math.trunc((y-x+1)*16*139/8192)+68)*h/140];
 const slots=Array.from(document.querySelectorAll('#pet-list option[data-place="team"]'),o=>({
   slot:+o.dataset.slot,id:o.dataset.id,cell:o.dataset.cell?.split(',').map(Number)||[],hp:+o.dataset.hp
 })).sort((a,b)=>a.slot-b.slot);
 const bytes=ctx.getImageData(0,0,w,h).data;
 function color(x,y){
   const i=(y*w+x)*4;
   return (bytes[i]<<16)|(bytes[i+1]<<8)|bytes[i+2];
 }
 const total=[0,0,0],probes=[];
 for(let i=0;i<w*h;i++){
   const t=colors.indexOf(color(i%w,Math.floor(i/w)));
   if(t>=0&&t<3)total[t]++;
 }
 const [px,py]=project(cell);
 for(const pet of slots){
   const [a,b]=project(pet.cell),start=pet.slot*2*Math.PI/3-Math.PI/2;
   let hits=0;
   for(let i=1;i<=9;i++){
     const theta=start+2*Math.PI/3*i/10;
     if(color(Math.floor(a+13*Math.cos(theta)),Math.floor(b+13*Math.sin(theta)))===colors[pet.slot])hits++;
   }
   probes.push({slot:pet.slot,point:[a,b],hits});
 }
 const box=c.getBoundingClientRect();
 return {total,probes,slots,cell,owner:color(Math.round(px),Math.round(py))===colors[3],
   aria:c.getAttribute('aria-label'),legend:document.querySelector('#minimap-legend').innerText,
   map:world.dataset.map,entry:world.dataset.entry,peers:world.dataset.peers,
   native:[w,h],css:[box.width,box.height],dpr:devicePixelRatio,scale:visualViewport.scale};
}
