// Opt-in observer for the isolated browser harness. No game calls, names or text in output.
(() => {
 let last, start, current, rows=[], n=0;
 const node=id=>document.getElementById(id);
 function vitals(world) {
  const cards=document.querySelectorAll('#battle-hud .party-card');
  let i=0, result='';
  for(let slot=0;slot<3;slot++) {
   const pet=world.pets?.['0:'+slot];
   if(!pet){result+='-';continue}
   const card=cards[++i];
   if(!card||card.hidden||!card.querySelector('strong')?.textContent.startsWith('宠'+(slot+1)+' ')){
    result+='x';continue;
   }
   const hp=card.querySelector('.hp').textContent,mp=card.querySelector('.mp').textContent;
   const match=hp==='HP '+pet.hp+' / '+pet.max_hp&&mp==='MP '+pet.stats?.[11]+' / '+pet.stats?.[13];
   result+=match?'=':hp==='HP 待同步'&&mp==='MP 待同步'?'?':'!';
  }
  return result;
 }
 function flush(){
  if(!current)return;
  window.recordSample({field:current,from:start,to:last,intervals:rows,series:++n,
    stamp:performance.timeOrigin+last});
  rows=[];
 }
 function read(t){
  const v=window.worldPreview,g=window.gameplay,l=v?.live,w=v?.liveWorld;
  if(!l?.ready&&!current){requestAnimationFrame(read);return}
  const active=!!(l?.ready&&w&&g?.world===w&&v.data?.map===w.map);
  const fight=active&&!!(g.fighting?.size||g.attackFlight||w.combat?.target);
  const motion=active&&!!(v.sim?.player?.segment||v.sim?.player?.route?.length);
  const row={map:active?w.map:null,epoch:l?.epoch,entry:l?.entryGeneration,visible:!document.hidden,
    mode:!active?'sync':fight?(motion?'pursuit':'combat'):motion?'walk':'still',
    open:active&&l.collision?.status==='active'&&node('battle-stop')?.disabled===false,
    nearest:active&&node('battle-nearest')?.disabled===false,
    bars:active?vitals(w):null};
  if(!current||Object.keys(row).some(k=>current[k]!==row[k])||rows.length>=120){
   flush();
   current=row;start=t;
  }
  // The first interval ends on this state and can straddle an entry. Keep it separate.
  rows.push(last==null?null:Math.round((t-last)*100)/100);
  last=t;
  requestAnimationFrame(read);
 }
 requestAnimationFrame(read);
})();
