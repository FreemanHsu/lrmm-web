"""Finite real-resource candidate checks; all outputs isolated under var/t1460.
Run through check.py with an explicit original client path; no browser/network.
"""
import base64,hashlib,io,json,shutil,tempfile,unittest,os,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"gateway")]
import build_world_map_assets as m
CLIENT=Path(os.environ.get('LRMM_CLIENT_ROOT','/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
EXPECTED_RGBA='98cb2c5ce75d83213d338411947c0f17ed707bdb6b003f75f0bff0691f491668'
EXPECTED_MAP='da63c6295a0b0d7057538c28aea88c7f62c19d9f441ef1ab594437f3d68dec6e'
class WorldMapAssetsTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if not CLIENT.is_dir():raise unittest.SkipTest('Set LRMM_CLIENT_ROOT to original assets')
  (m.ROOT/'var/t1460').mkdir(parents=True,exist_ok=True)
  cls.pack=m.build_pack(CLIENT)
 def test_real_original_pixels_and_single_frame(self):
  p=self.pack;self.assertEqual((p['width'],p['height']),(800,600));self.assertNotIn('png',p['background'])
  png=base64.b64decode(p['image_data_url'].split(',',1)[1],validate=True)
  im=Image.open(io.BytesIO(png));self.assertEqual(im.size,(800,600));self.assertEqual(im.mode,'RGBA')
  self.assertEqual(hashlib.sha256(im.tobytes()).hexdigest(),EXPECTED_RGBA)
  self.assertEqual(p['background']['rgba_sha256'],EXPECTED_RGBA)
  self.assertEqual(p['cursor'],dict(original_available=False,referenced_action=1,referenced_frame=1,available_frame_count=1,web_adapted_marker_required=True))
 def test_all_original_coordinates_names_and_no_fake_origin(self):
  maps=self.pack['maps'];self.assertEqual(hashlib.sha256(json.dumps(maps,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),EXPECTED_MAP)
  self.assertEqual(len(maps),212);self.assertEqual(sum(v['x']!=0 for v in maps.values()),36)
  self.assertEqual(maps['057'],dict(x=461,y=565,name='马吉利塔'));self.assertEqual(maps['130']['x'],0)
  self.assertEqual(self.pack['marker_rule'],'x_nonzero');self.assertEqual(self.pack['marker_semantics'],'current_map_region_not_player_cell')
 def test_pure_table_rejects_wrong_shape_duplicate_and_bounds(self):
  raw=(Path(CLIENT)/'data/script/map.sct').read_bytes();text=m.crypt(raw,123,m.TABLE[500]).decode('gb18030');lines=text.splitlines()
  for bad in ('\n'.join(lines[:-1]),'\n'.join(lines[:-1]+[lines[0]]),text.replace('\t461\t565\t','\t800\t565\t'),text.replace('\t461\t565\t','\tTrue\t565\t'),text.replace('\t461\t565\t','\t461.0\t565\t')):
   with self.assertRaises(ValueError):m.map_table(bad)
 def test_changed_or_missing_source_publishes_nothing(self):
  with tempfile.TemporaryDirectory(prefix='source-check-',dir=m.ROOT/'var/t1460')as folder:
   source=Path(folder)/'client';source.mkdir()
   for name in m.PINS:
    p=source/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path(CLIENT)/name,p)
   target=Path(folder)/'out';p=source/'data/script/h007.sct';original=p.read_bytes();p.write_bytes(original+b'\0')
   with self.assertRaisesRegex(ValueError,'Source SHA'):m.build(source,target)
   self.assertFalse(target.exists());p.unlink()
   with self.assertRaisesRegex(ValueError,'Regular original'):m.build(source,target)
   self.assertFalse(target.exists())
 def test_output_scope_overlap_symlink_existing(self):
  with tempfile.TemporaryDirectory(prefix='path-check-',dir=m.ROOT/'var/t1460')as folder:
   base=Path(folder);existing=base/'already';existing.mkdir();(existing/'sentinel').write_text('keep')
   for path in (m.ROOT/'web',m.ROOT/'var/t1457/no-write',m.ROOT/'var/t1460',existing,Path(CLIENT)/'no-write'):
    with self.assertRaises(ValueError):m.checked_output(CLIENT,path)
   link=base/'link';link.symlink_to(existing,target_is_directory=True)
   with self.assertRaises(ValueError):m.checked_output(CLIENT,link/'child')
   self.assertEqual((existing/'sentinel').read_text(),'keep')
 def test_deterministic_build_files_and_no_rebuild_overwrite(self):
  with tempfile.TemporaryDirectory(prefix='build-check-',dir=m.ROOT/'var/t1460')as folder:
   a=Path(folder)/'a';b=Path(folder)/'b';m.build(CLIENT,a);m.build(CLIENT,b)
   for name in ('world-map-assets.js','world-map.png','manifest.json'):self.assertEqual((a/name).read_bytes(),(b/name).read_bytes())
   manifest=json.loads((a/'manifest.json').read_text());self.assertFalse(manifest['original_cursor_exported'])
   for name,digest in manifest['output_sha256'].items():self.assertEqual(hashlib.sha256((a/name).read_bytes()).hexdigest(),digest)
   with self.assertRaises(ValueError):m.build(CLIENT,a)

if __name__=="__main__":unittest.main(verbosity=2)
