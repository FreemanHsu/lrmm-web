import _paths
import unittest,tempfile,json
from pathlib import Path
from ina import parse_ina,resolve,duration_ms,FormatError
from decode import ROOT,OUT

class InaTests(unittest.TestCase):
 def test_source_sequences_and_nonuniform_holds(self):
  c=parse_ina(ROOT/'sprite/hg000.ina');p=parse_ina(ROOT/'sprite/mh001.ina')
  self.assertEqual([len(a['steps']) for a in c['actions']],[15,24,18,20,18,1,19,21,17])
  self.assertEqual([s['layers'][1]['frame'] for s in c['actions'][2]['steps']],[13]*4+[14]*4+[15]*4+[16]*2+[17]*4)
  self.assertEqual([s['layers'][0]['frame'] for s in p['actions'][1]['steps']],sum(([i]*3 for i in range(6,12)),[]))
 def test_direction_and_death_offset(self):
  p=parse_ina(ROOT/'sprite/mh001.ina');a=p['actions'][4];s=a['steps'][0]
  self.assertEqual(resolve(p,a,s,0,0),(53,False)) # 24+29; header rotates missing front death to bank 1
  a=p['actions'][1];s=a['steps'][0]
  self.assertEqual(resolve(p,a,s,0,7),(35,True)) # direction 7 -> mirrored bank 1
 def test_timing(self):
  self.assertEqual([duration_ms('player',i) for i in range(6)],[50,25,50,25,50,25])
  self.assertEqual(sum(duration_ms('player',i) for i in range(24)),900)
  self.assertEqual(sum(duration_ms('pet',i) for i in range(18)),900)
 def test_corrupt_input_rejected(self):
  b=(ROOT/'sprite/mh001.ina').read_bytes()
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'broken.ina'
   for bad in [b[:-1],b+b'\0',b'BAD!'+b[4:]]:
    f.write_bytes(bad)
    with self.assertRaises(FormatError):parse_ina(f)
 def test_export_complete_and_consistent(self):
  data=json.loads((OUT/'animations.json').read_text())
  for name,count in [('character',9),('pet',6)]:
   actor=data['actors'][name];self.assertEqual(len(actor['clips']),count*8)
   for c in actor['clips']:
    self.assertEqual(c['duration_ms'],sum(s['ms'] for s in c['steps']))
    self.assertTrue(all(0<=s['tile']<actor['unique_images'] for s in c['steps']))
if __name__=='__main__':unittest.main()
