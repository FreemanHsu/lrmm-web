"""Compare remote clip caching to direct full atlas draws in offline Chrome."""
from argparse import ArgumentParser

from offline_page import run_page

CHECK = """async software=>{
 const assert=(ok,message)=>{if(!ok)throw Error(message)};
 const camera={x:5.5,y:7.25};
 const renderer=new AvatarRenderer(LRMM_AVATARS);
 const results=[];
 for(const key of ['0:192:5905:23017','3:6111:6102:605','1:0:0:10719','1:200:5905:10719',
                   '2:219:5905:5624','0:9315:9001:8569']){
  const [type,weapon,armor,color]=key.split(':').map(Number);
  const slots={};
  if(weapon)slots[1]={slot:1,item:weapon};
  if(armor)slots[3]={slot:3,item:armor};
  await renderer.selectVisible({kind:3,resource:type,type,color,equipment_observed:slots});
  const pack=LRMM_AVATARS[key];
  assert(pack&&renderer.current===pack&&renderer.image?.naturalWidth&&!renderer.clipCache,'selection '+key);
  const {tile_width:w,tile_height:h,atlas_columns:n}=pack;
  const width=w+14,height=h+14;
  const create=()=>{
   const c=document.createElement('canvas');
   c.width=width;c.height=height;
   return c.getContext('2d',software?{willReadFrequently:true}:{});
  };
  const actual=create(),expected=create();
  let pixels=0,comparisons=0,stripDraws=0,last;
  const actor={pos:{x:pack.anchor[0]+12,y:pack.anchor[1]+14},direction:0,elapsed:0};
  const draw=actual.drawImage.bind(actual);
  actual.drawImage=(src,...args)=>{
   last=[src===renderer.image,actual.globalAlpha,...args];
   if(src!==renderer.image)stripDraws++;
   draw(src,...args);
  };
  function compare(clip,i,timed=false){
   const {direction,action,steps}=clip;
   actor.direction=direction;
   actor.elapsed=steps.slice(0,i).reduce((sum,step)=>sum+step.ms,0);
   const tile=steps[i].tile;
   for(const ctx of [actual,expected]){
    ctx.clearRect(0,0,width,height);
    if(i%2){ctx.fillStyle='#31604b';ctx.fillRect(0,0,width,height)}
    ctx.globalAlpha=i%3===2?0.6:1;
   }
   expected.drawImage(renderer.image,tile%n*w,Math.floor(tile/n)*h,w,h,7,7,w,h);
   renderer.draw(actual,actor,camera,action,timed?null:{action,direction,step:i});
   const a=new Uint32Array(actual.getImageData(0,0,width,height).data.buffer);
   const b=new Uint32Array(expected.getImageData(0,0,width,height).data.buffer);
   for(let j=0;j<a.length;j++)if(a[j]!==b[j])
    throw Error(JSON.stringify({key,action,direction,i,timed,pixel:j,actual:a[j],expected:b[j],last,
     alpha:expected.globalAlpha,tile,software}));
   comparisons++;pixels+=a.length;
  }
  for(const clip of pack.clips){
   const seen=new Set();
   for(const [index,step] of clip.steps.entries()){
    if(seen.has(step.tile))continue;
    seen.add(step.tile);
    compare(clip,index);
   }
   const cached=renderer.clipCache;
   compare(clip,clip.steps.length-1,true);
   assert(cached===renderer.clipCache,'cache replaced on same pose');
   if(seen.size<=8&&w*h<=32768&&w<=256&&h<=256){
    assert(cached?.strip?.slots.size===seen.size,'missing frame');
    assert(cached.strip.canvas.width===seen.size*w&&cached.strip.canvas.height===h,'strip extent');
   }
  }
  assert(stripDraws>0,'never used cache');
  const clip=pack.clips[0];
  compare(clip,0);
  const count=stripDraws;
  renderer.clipCache.strip.canvas.dispatchEvent(new Event('contextlost'));
  compare(clip,0);
  assert(stripDraws===count,'lost context was reused');
  results.push({key,software,clips:pack.clips.length,comparisons,pixels,stripDraws});
 }
 renderer.clear();
 assert(!renderer.clipCache&&!renderer.current&&!renderer.remote,'stale frame');
 return results;
}"""


def verify(page, out, report):
    checks = [row for mode in (True,False) for row in page.evaluate(CHECK,mode)]
    assert len(checks) == 12 and all(r['clips'] == 72 for r in checks), checks
    report['checks'] = checks
    print({k:sum(r[k] for r in checks) for k in ('clips','comparisons','pixels','stripDraws')})


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'remote-avatar-', (__file__,), verify))
