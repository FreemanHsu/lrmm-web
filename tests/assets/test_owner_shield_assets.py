"""Finite source decoder tests; no shared cache writes."""
import os,sys,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(os.environ.get('SHIELD_ROOT',Path(__file__).resolve().parents[2]))
sys.path[:0]=[os.environ.get('SHIELD_TOOLS',str(ROOT/'tools')),str(ROOT/'tools'),str(ROOT/'gateway')]
from build_owner_shield_assets import build_pack,javascript,PINS
CLIENT=Path(os.environ.get('LRMM_CLIENT_ROOT','/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if not CLIENT.is_dir():raise unittest.SkipTest("Set LRMM_CLIENT_ROOT to original assets")
 def test_exact_pack_and_pcm(self):
  pack,wav=build_pack(CLIENT);self.assertEqual(pack['creation_count'],1);self.assertEqual(len(pack['effect']['frames']),30);self.assertEqual(sum(len(f['pixels'])for f in pack['effect']['frames']),159674)
  self.assertEqual(pack['effect']['completion_step'],29);self.assertEqual(pack['caster']['step_ms'],[50,25]*10);self.assertEqual(hashlib.sha256(wav).hexdigest(),PINS['data/effect/0096.wav'])
  second,again=build_pack(CLIENT);self.assertEqual(javascript(pack),javascript(second));self.assertEqual(wav,again)
 def test_changed_or_truncated_original_rejected(self):
  read=Path.read_bytes
  for name in ('data/script/spl160.sct','data/sprite/ef180.ina','data/sprite/ef180.an','data/effect/0096.wav'):
   def altered(p):
    b=read(p);return b[:-1]if p==CLIENT/name else b
   with self.subTest(name=name),patch.object(Path,'read_bytes',altered),self.assertRaisesRegex(ValueError,'Source SHA differs'):build_pack(CLIENT)
if __name__=='__main__':unittest.main(verbosity=2)
