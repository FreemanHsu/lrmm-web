import subprocess
import unittest
from PIL import Image
from .main import A, HERE, WEB, compare_pixels, fixtures, markers, clips


class TestLayers(unittest.TestCase):
    def test_assets(self):
        packs=fixtures()
        rows=[]
        for c in packs[A]['clips']:
            if c['action']!=1:
                continue
            tile=c['steps'][0]['tile']
            rows.append({'images':[dict(path=A,alpha=1,w=160,h=160,sx=tile%10*160,sy=tile//10*160)]})
        self.assertTrue(all(clips(rows,packs[A]).values()))

    def test_samples(self):
        # 82,107 maps to 6080,416. Use source pixels from the published atlas.
        with Image.open(WEB/'objects-atlas.png') as im:
            obj=dict(x=0,y=0,alpha=128/255,probes=[])
            f={'order':[A,'376'],'fade':obj}
            image=im.convert('RGBA')
            for d in (55,3):
                x,y=187,142-d
                src=image.getpixel((536+x,1807+y))
                after=[round(128*v/255) for v in src[:3]]+[255]
                obj['probes'].append(dict(x=x,y=y,before=[0,0,0,255],after=after))
            compare_pixels(f,image)
            f['order'].reverse()
            with self.assertRaises(AssertionError):
                compare_pixels(f,image)

    def test_arcs(self):
        row=dict(map='057',owner=True,legend='■ 自己　出战宠物　◜ 1',total=[30,0,0],
                 cell=[91,110],slots=[dict(id='p',slot=0,hp=1,cell=[90,109])],
                 probes=[dict(slot=0,hits=9)],aria='位置，出战宠物 1')
        markers(row,{0:'p'})
        row['slots'][0]['cell']=[91,110]
        with self.assertRaises(AssertionError):
            markers(row,{0:'p'})
        row['slots'][0]['cell']=[90,109]
        row['total'][2]=31
        with self.assertRaises(AssertionError):
            markers(row,{0:'p'})
        row['total'][2]=0
        row['probes'][0]['hits']=0
        with self.assertRaises(AssertionError):
            markers(row,{0:'p'})

    def test_js(self):
        for name in ('observe.js','pixels.js'):
            script=(HERE/name).read_text()
            for forbidden in ('fetch(', 'localStorage','sessionStorage','LRMM_', 'RemakeWorld', '.click('):
                self.assertNotIn(forbidden,script)
            subprocess.run(['node','--check'],input=script,text=True,check=True)
