"""Independent root original-AN/INA versus published208 pixels and clip references."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from PIL import Image
from ina import parse_ina,resolve
from decode import an
def main():
    from decode import ROOT as data_root
    client=data_root.parent
    source=ROOT/'web/gameplay-assets.js'
    actor=json.JSONDecoder().raw_decode(source.read_text().split('window.GAMEPLAY_ASSETS=',1)[1])[0]['208']
    ina=parse_ina(client/'data/sprite/mh067.ina');frames=an('mh067.an')
    atlas=Image.open(ROOT/'web/gameplay/208.png').convert('RGBA');refs=0
    assert set(actor['clips'])=={f'{a}:{d}'for a in range(6)for d in range(8)}
    for a in ina['actions']:
        if a['id'] not in range(6):continue
        for d in range(8):
            clip=actor['clips'][f'{a["id"]}:{d}'];assert len(clip['steps'])==len(a['steps'])
            assert clip['duration']==50*len(a['steps'])
            for step,out in zip(a['steps'],clip['steps']):
                index,flip=resolve(ina,a,step,1,d);t=actor['textures'][out['texture']]
                assert (index,flip,50)==(t['source_frame'],t['flip'],out['ms']);refs+=1
    for t in actor['textures']:
        dx,dy,im=frames[t['source_frame']]
        if t['flip']:dx=-dx-im.width;im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        assert (dx,dy,im.width,im.height)==(t['dx'],t['dy'],t['w'],t['h'])
        assert atlas.crop((t['sx'],t['sy'],t['sx']+t['w'],t['sy']+t['h'])).tobytes()==im.tobytes()
    report={'status':'passed','clips':len(actor['clips']),'references':refs,'textures':len(actor['textures']),'all_original_pixels_and_anchors_equal':True,'source_sha256':{n:hashlib.sha256((client/n).read_bytes()).hexdigest()for n in ['data/sprite/mh067.an','data/sprite/mh067.ina']}}
    (ROOT/'var/t907-root-actor-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
