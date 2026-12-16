"""Compare the normal ground viewport with the unbuffered draw, full RGBA in Chrome."""
from argparse import ArgumentParser

from offline_page import run_page

CHECK = """async ()=>{
 const r=MapObjectRenderer;
 const make=()=>document.createElement('canvas').getContext('2d',{willReadFrequently:true});
 const reference=make(),actual=make();
 const results=[];
 const images={};
 for(const id of ['057','050','003']){
  if(!MAP_WORLDS[id])await Frontier.load(id);
  const atlas=new Image();
  atlas.src=MAP_WORLDS[id].ground_atlas;
  await atlas.decode();
  images[id]=atlas;
 }
 let comparisons=0,pixels=0;
 for(const [width,height] of [[1280,720],[1366,768],[1440,900],[1920,1080],[457,211],[2304,1440]]){
  for(const c of [reference,actual]){
   c.canvas.width=width;c.canvas.height=height;
   c.imageSmoothingEnabled=false;
  }
  const compare=(id,x,y)=>{
   const world=MAP_WORLDS[id],camera={x,y};
   reference.fillStyle='#263331';reference.fillRect(0,0,width,height);
   r.drawGround(reference,images[id],world,camera);
   actual.fillStyle='#ef00ff';actual.fillRect(0,0,width,height);
   r.drawBase(actual,images[id],world,camera);
   const a=new Uint32Array(reference.getImageData(0,0,width,height).data.buffer);
   const b=new Uint32Array(actual.getImageData(0,0,width,height).data.buffer);
   for(let i=0;i<a.length;i++)if(a[i]!==b[i])
    throw Error(JSON.stringify({id,width,height,x,y,pixel:[i%width,Math.floor(i/width)],expected:a[i],actual:b[i]}));
   comparisons++;pixels+=a.length;
  };
  const cx=6752-width/2,cy=48-height/2;
  for(const [dx,dy] of [[0,0],[0,0],[5,-2.5],[128,64],[-128,-64],[-128.5,0],
      [-129.4,-65.5],[0.5,0.5],[0.51,0.49],[740,101]])compare('057',cx+dx,cy+dy);
  for(const id of ['050','003','057']){
   compare(id,cx,cy);
   compare(id,5.5,-17.5);
   compare(id,-width+1,-height);
   compare(id,16384-width/2,0);
  }
  results.push({width,height,comparisons,pixels});
 }
 return results;
}"""


def verify(page, out, report):
    results = page.evaluate(CHECK)
    assert results[-1]['comparisons'] == 132
    report['checks'] = results
    print(results[-1])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'ground-viewport-', (__file__,), verify))
