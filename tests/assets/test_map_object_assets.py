"""T286 complete original payloads, independent T284 hashes, production routing."""
import _paths
import hashlib
import struct
import unittest
from decode import ROOT
from ina import parse_ina
from map_object_assets import decode_map_an, map_texture, MARKED_SOURCES

STREAMS = {
 'ob881': ('def92cc0796b944ca4ee8f1d126b5d159e23cb0e9c31d510af09f8970dd18086', 35771, 609),
 'ob900': ('95f007057ed482dffe74cae986a8fa3a3dbc7bfa977d6029737210dcb8cd9071', 33175, 630),
 'ob901': ('26893e4f30007006b452847352a2a4f2663ae1bf7b2c8c94359260090da7a4db', 34209, 565),
 'ob902': ('e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 0, 0),
}

class OriginalMapObjectAssetsTest(unittest.TestCase):
 def test_four_original_sources_and_complete_streams(self):
  for name, (expected, count, records) in STREAMS.items():
   with self.subTest(name=name):
    raw=(ROOT/'objects'/f'{name}.an').read_bytes()
    self.assertEqual(MARKED_SOURCES[hashlib.sha256(raw).hexdigest()],name)
    frame,=decode_map_an(raw)
    ina=parse_ina(ROOT/'objects'/f'{name}.ina')
    texture=map_texture(frame,name,0,False,dict(fade_enabled=False,action=0,step=0),ina)
    f=texture['sparse_frame']
    stream=b''.join(struct.pack('<HHBH',*p) for p in f['pixels'])
    self.assertEqual(hashlib.sha256(stream).hexdigest(),expected)
    self.assertEqual(f['decoded_xy_keep_rgb555_sha256'],expected)
    self.assertEqual((len(f['pixels']),f['records']),(count,records))
    if not count:self.assertEqual((texture['w'],texture['h'],texture['dx'],texture['dy']),(0,0,-256,-128))

if __name__=='__main__': unittest.main()
