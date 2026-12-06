"""Render stills from the SAME corrected world export used by the browser."""
from decode import OUT
from PIL import Image
import json


def render():
    data=json.loads((OUT/'world.json').read_text())
    ground=Image.open(OUT/data['ground_atlas']).convert('RGBA')
    objects=Image.open(OUT/data['objects_atlas']).convert('RGBA')
    tx=[objects.crop((t['sx'],t['sy'],t['sx']+t['w'],t['sy']+t['h'])) for t in data['textures']]
    tiles=[ground.crop((i%16*128,i//16*64,i%16*128+128,i//16*64+64)) for i in range(ground.height//64*16)]
    # Canvas dimensions retained for the INA laboratory page.
    sx,sy=data['spawn'];cx,cy=(sx+sy+1)*32,(sy-sx+1)*16;left,top=cx-640,cy-450
    scene=Image.new('RGBA',(1280,900),'#263331');whole=Image.new('RGBA',(2064,1040),'#18262b')
    def put(img,x,y):
        if x+img.width>=left and x<left+1280 and y+img.height>=top and y<top+900:
            scene.alpha_composite(img,(round(x-left),round(y-top)))
        small=img.resize((max(1,round(img.width/8)),max(1,round(img.height/8))),Image.Resampling.LANCZOS)
        whole.alpha_composite(small,(round(x/8)+8,round((y+4096)/8)+8))
    for x in range(128):
        for y in range(128):put(tiles[data['ground'][x*128+y]],(x+y)*64,(y-x)*32-16)
    rank={2:0,0:1,1:2}
    for o in sorted(data['objects'],key=lambda o:(rank[o['category']],o['y'] if o['category']!=1 else o['id'],o['id'])):
        if not o['visible']:continue
        t=data['textures'][o['texture']];put(tx[o['texture']],o['x']+t['dx'],o['y']+t['dy'])
    scene.convert('RGB').save(OUT/'scene.png');whole.convert('RGB').save(OUT/'map-overview.jpg',quality=92)
    # Legacy preview.png is now a still of the corrected offline map at spawn.
    animations=json.loads((OUT/'animations.json').read_text())
    for name,cell in [('pet',data['pet_spawn']),('character',data['spawn'])]:
        a=animations['actors'][name];clip=next(c for c in a['clips'] if c['action']==0 and c['direction']==0);tile=clip['steps'][0]['tile']
        sheet=Image.open(OUT/a['atlas']);im=sheet.crop((tile%10*160,tile//10*160,tile%10*160+160,tile//10*160+160))
        x,y=cell;scene.alpha_composite(im,(round((x+y+1)*32-left-80),round((y-x+1)*16-top-120)))
    scene.convert('RGB').save(OUT/'preview.png')
    print('Corrected scene.png, preview.png and map-overview.jpg rendered')

if __name__=='__main__':
    if not (OUT/'world.json').exists():
        from build_world import build
        build()
    render()
