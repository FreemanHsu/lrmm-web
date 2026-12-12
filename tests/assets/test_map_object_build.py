"""T286 reproducible production builds; no registry expansion or shared cache writes.

Run with explicit LRMM_CLIENT_ROOT and LRMM_CONFIG pointing to a missing path.
Outputs intentionally stay in this checkout's ignored var/t286 for Chrome checks.
"""
import _paths
import contextlib
import hashlib
import io
import unittest
from pathlib import Path
from unittest.mock import patch
from build_world import MAPS, build

OUT=Path(__file__).resolve().parents[2]/'var/t286'
# Baseline 11fd96f build_world.py, same Python/Pillow and exact original sources.
EXPECTED={
 '057': ('35115855f3ada449b23e122ab2ccf696e8b5a5ea2c7c51bbe2e9ad5963ba9b6c','d7ac5370acfbb30e5ec10ab047c3c782392410c3d083dae517c8c097f3f2b4c9'),
 '111': ('52461b644b0801f7e9d87057bce3e6dc6052b760141e151e4d71571c65c17efa','2fa01553efc02496d7c55e61dac63286a339956eb76fc33c955201d93a1b5921'),
 '112': ('ad59d8fd760d900e92af03d9e536452183a7c915ed26a5834bde3361e3f89e48','0563ea0148855fc49c08c331b51a0a2724ffb0cb571f175315edbaf15a8e7a32'),
 '130': ('afa416965c22c50468142254d45af3e4ae88dbb3519631f4eb41b6d8701e3a3e','666be0faed2773bbc16d8b358bd12338a0a259198251e9f27971fa7619f116e3'),
}

class MapObjectBuildTest(unittest.TestCase):
 def test_ordinary_four_maps_unchanged(self):
  self.assertEqual(set(MAPS),set(EXPECTED) | {'002', '003', '006', '014', '017', '023', '025', '059', '063', '113', '114'})
  for mid,(world_hash,atlas_hash) in EXPECTED.items():
   with self.subTest(map=mid),contextlib.redirect_stdout(io.StringIO()):build(mid,output_dir=OUT/'current')
   folder=OUT/'current' if mid=='057' else OUT/'current/maps'/mid
   for name,digest in [('world.json',world_hash),('objects-atlas.png',atlas_hash)]:
    self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),digest)

 def test_real_marked_builds_without_registering_maps(self):
  seen=set()
  for mid in ('039','103'):
   spec=dict(label='T286 offline source '+mid,preview=dict(MAPS['130']['preview']))
   with patch.dict(MAPS,{mid:spec}),contextlib.redirect_stdout(io.StringIO()):result=build(mid,output_dir=OUT/'marked')
   for t in result['textures']:
    if t.get('render_kind')=='marked-rgb565-v1':
     seen.add(t['source']);self.assertNotIn('sx',t);self.assertNotIn('sy',t)
     if t['source']=='ob902.an':self.assertEqual((t['w'],t['h'],t['sparse_frame']['pixels']),(0,0,[]))
  self.assertEqual(seen,{'ob881.an','ob900.an','ob901.an','ob902.an'})
  self.assertEqual(set(MAPS),set(EXPECTED) | {'002', '003', '006', '014', '017', '023', '025', '059', '063', '113', '114'})

if __name__=='__main__':unittest.main()
