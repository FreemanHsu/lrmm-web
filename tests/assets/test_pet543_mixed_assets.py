"""T931 source-backed coverage, independent decoded pixels and native placement."""
import _paths
import hashlib
import base64
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import build_pet543_assets as B
from build_character_heads import configured_client_root
from ina import parse_ina_bytes
from research_core_icons import an_frames, pixels

ROOT=Path(__file__).resolve().parents[2]
def unpack(frame,marked=False):
 raw=base64.b64decode(frame['pixels_base64'],validate=True)
 result=list(struct.iter_unpack('<HHBH' if marked else '<HHH',raw))
 assert len(result)==frame['pixel_count']
 return [list(p) for p in result]
class Pet543MixedAssetsTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  try: cls.source=configured_client_root()
  except ValueError: raise unittest.SkipTest('Original client root unavailable')
  if not all((cls.source/n).is_file() for n in B.PINS): raise unittest.SkipTest('Original source unavailable')
  cls.blobs={n:(cls.source/n).read_bytes() for n in B.PINS}
  for n,h in B.PINS.items(): assert B.sha(cls.blobs[n])==h,n
  cls.pack=B.make_pack(cls.blobs)
 def test_native_aux_all_directions_and_signed_rounding(self):
  self.assertEqual([B.aux_offset([-3,2,-9],d) for d in range(8)],
   [(-3,-7),(-7,-6),(-9,5),(-1,12),(3,11),(7,10),(9,-1),(1,-8)])
  from research_character_options import pe_read
  raw=self.blobs['MixMaster.exe']
  for va,n,h in B.WINDOWS:self.assertEqual(B.sha(pe_read(raw,va,n)),h)
  self.assertEqual(struct.unpack('<8I',pe_read(raw,0x459130,32)),
   (0x458f9b,0x458fbc,0x458ff5,0x459012,0x45904b,0x459072,0x4590a6,0x4590c4))
  # Exact first write then decrement: mirror maps x -> origin - anchor - x.
  self.assertEqual(pe_read(raw,0x4579f0,13).hex(),'668b2e66892a0fb72c4883ea02')
  self.assertEqual(pe_read(raw,0x456674,16).hex(),'83e8028944243083c7030bf166897002')
 def test_every_reference_matches_original_ina(self):
  ina=parse_ina_bytes(self.blobs['data/sprite/mh124.ina']);visible=hidden=0
  for action in ina['actions']:
   for d in range(8):
    clip=self.pack['clips'][f"{action['id']}:{d}"]
    self.assertEqual(clip['duration'],len(action['steps'])*50)
    for i,step in enumerate(action['steps']):
     out=clip['steps'][i];self.assertEqual(out['events'],step['events'])
     expected=sorted((0,1),key=lambda l:step['layers'][l]['order'][d])
     self.assertEqual([r['layer'] for r in out['layers']],expected)
     sums=[0,0]
     for ref in out['layers']:
      rec=step['layers'][ref['layer']];self.assertEqual(ref['raw_aux'],rec['raw_aux'])
      on=rec['frame']>=0 and rec['flags']&240>16
      self.assertEqual(ref['visible'],on)
      if not on: hidden+=1;self.assertEqual(ref['frame'],-1);continue
      visible+=1;rd=(d+action['direction_offsets'][d]+rec['rotation'])%8
      bank=rd if rd<5 else 8-rd
      self.assertEqual(ref['frame'],rec['frame']+[29,68][ref['layer']]*bank)
      self.assertEqual(ref['flip'],rd>=5)
      a,b,c=rec['raw_aux'];halfa=(abs(a)//2)*(-1 if a<0 else 1);halfc=(abs(c)//2)*(-1 if c<0 else 1)
      matrix=[(a,b+c),(a+halfc,b+c-halfa),(c,b-a),(halfc-a,b-c-halfa),(-a,b-c),(-a-halfc,b-c+halfa),(-c,b+a),(a-halfc,b+c+halfa)]
      sums=[sums[j]+matrix[rd][j] for j in range(2)]
      self.assertEqual(ref['offset'],sums)
  self.assertEqual((visible,hidden),(1984,16))
 def test_all_ordinary_pixels_independent_decoder(self):
  for source,out in zip(an_frames(self.blobs['data/sprite/mh124.an']),self.pack['layers'][0]['frames']):
   if source is None:self.assertEqual(unpack(out),[]);continue
   self.assertEqual(unpack(out),[list(p) for p in pixels(source)])
   self.assertEqual([out[k] for k in ('x','y','width','height')],[source[k] for k in ('x','y','w','h')])
 def test_all_marked_pixels_direct_record_reference(self):
  raw=self.blobs['data/sprite/mh248.an'];pos=4;count=0;keeps=set()
  for out in self.pack['layers'][1]['frames']:
   marker,=struct.unpack_from('<H',raw,pos);pos+=2
   if marker==0x7530:self.assertEqual(unpack(out),[]);continue
   x,y,w,h,size=struct.unpack_from('<hhHHI',raw,pos);pos+=12;end=pos+size
   self.assertEqual([out[k] for k in ('x','y','width','height')],[x,y,w,h])
   n,=struct.unpack_from('<H',raw,pos);pos+=2;px=py=0;expected=[]
   for _ in range(n):
    high,low,run=struct.unpack_from('<HHH',raw,pos);pos+=6;px+=high*65536+low
    if run==65535:
     row,=struct.unpack_from('<H',raw,pos);pos+=2;self.assertEqual(row,w);px=0;py+=1
    else:
     for _ in range(run):
      keep,color=struct.unpack_from('<BH',raw,pos);pos+=3
      expected.append([px,py,keep,color]);px+=1;count+=1;keeps.add(keep)
   self.assertEqual(pos,end);self.assertEqual(unpack(out,True),expected)
  self.assertEqual(pos,len(raw));self.assertEqual(count,1349088);self.assertEqual(keeps,set(range(31)))
 def test_builder_publishes_hashes_and_rejects_before_write(self):
  parent=Path(os.environ.get('LRMM_ASSET_TEST_TMP',ROOT/'var/t931/tests'));parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=parent) as temp:
   target=Path(temp)/'assets'
   result=B.build_pet543_assets(self.source,target)
   self.assertEqual(result['pixel_counts'],[1927586,1349088])
   self.assertEqual(B.sha((target/'pet543-assets.js').read_bytes()),result['output_sha256']['pet543-assets.js'])
   with self.assertRaisesRegex(ValueError,'Fresh'):B.build_pet543_assets(self.source,target)
   with patch.dict(B.PINS,{'data/sprite/mh124.ina':'0'*64}):
    with self.assertRaisesRegex(ValueError,'fingerprint'):B.build_pet543_assets(self.source,Path(temp)/'rejected')
   self.assertFalse((Path(temp)/'rejected').exists())
if __name__=='__main__':unittest.main()
