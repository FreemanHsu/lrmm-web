"""T706: original bytes, body dispatch, sparse writes and unchanged ordinary export."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from an_container import parse_an_container
from build_npc_assets import MARKED_VERIFIED, build_npc_assets, digest
from build_npc_marked_assets import build_npc_marked_assets, build_actors, javascript, PROFILE
from effect import decode_effect_an
from research_inventory import virtual_read
from research_npc_marked_art import inspect

ROOT=Path(__file__).resolve().parents[2]
CLIENT=Path(os.environ.get('LRMM_CLIENT_ROOT','/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
ARCHIVE=json.loads((ROOT/'docs/evidence/t706-npc-marked-art.json').read_text())


def original_pixels(raw, frame):
    """Independent original record walk, without effect decoder's frame/pixel data."""
    pos=frame['payload_offset']
    count,=struct.unpack_from('<H',raw,pos);pos+=2
    x=y=0
    for _ in range(count):
        high,skip,run=struct.unpack_from('<HHH',raw,pos);pos+=6
        assert high==0
        x+=skip
        if run==0xffff:
            width,=struct.unpack_from('<H',raw,pos);pos+=2
            assert x==width==frame['dimensions'][0]
            x=0;y+=1
        else:
            for _ in range(run):
                keep,color=struct.unpack_from('<BH',raw,pos);pos+=3
                yield x,y,keep,color
                x+=1
    assert pos==frame['next_offset'] and y==frame['dimensions'][1] and x==0


class NpcMarkedAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT/'var/t706-marked-npc/tests'
        base.mkdir(parents=True,exist_ok=True)
        cls.temp=tempfile.TemporaryDirectory(dir=base)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.out=Path(cls.temp.name)
        cls.actors=build_npc_marked_assets(CLIENT,cls.out/'marked')

    def test_full_original_code_windows_source_summary_and_register_oracle(self):
        self.assertEqual(inspect(CLIENT,ASM),ARCHIVE)
        exe=(CLIENT/'MixMaster.exe').read_bytes()
        for w in ARCHIVE['native']['windows']:
            self.assertEqual(virtual_read(exe,w['start'],w['end']-w['start']),bytes.fromhex(w['hex']))
        self.assertEqual(ARCHIVE['native']['vtable'][3:6],['0x41e520','0x41e8a0','0x451340'])

    def test_every_frame_independent_original_pixels_anchor_and_timing(self):
        self.assertEqual(set(self.actors),{'npc:1348','npc:1420'})
        for key,a in self.actors.items():
            self.assertEqual(a['profile'],PROFILE)
            self.assertNotIn('atlas',a)
            raw=(CLIENT/f"data/sprite/{a['source']}.an").read_bytes()
            container=parse_an_container(raw)
            self.assertFalse(container['mixed_kinds'])
            self.assertEqual(container['frame_count'],30)
            for f,t in zip(container['frames'],a['textures']):
                expected=list(original_pixels(raw,f))
                self.assertEqual(t['pixels'],[list(p) for p in expected])
                self.assertEqual([t['dx'],t['dy']],f['anchor'])
                self.assertEqual([t['w'],t['h']],f['dimensions'])
                self.assertEqual(t['anchor'],[-v for v in f['anchor']])
                self.assertEqual(t['decoded_xy_keep_rgb555_sha256'],digest(b''.join(struct.pack('<HHBH',*p) for p in expected)))
            self.assertEqual(a['placement_offset'],[0,0])
            clip=a['clips']['0:0']
            self.assertEqual(clip['steps'],[dict(texture=i,ms=50,ina_step=i) for i in range(30)])
            self.assertEqual((clip['duration'],clip['loop_delay_ms']),(1500,0))
            self.assertEqual(sum(len(t['pixels']) for t in a['textures']),531947)
            # Original 41e520 counter: two 25ms ticks per increment, 29→0
            # immediately when SCT flag0 ignores the stored 3000ms deadline.
            frame=counter=0
            for tick in range(121):
                self.assertEqual(frame,(tick//2)%30)
                counter+=1
                if counter>=2:frame=(frame+1)%30;counter=0

    def test_old_twenty_nine_all_serialized_files_unchanged(self):
        current=self.out/'ordinary'
        # Freeze the historical selection so all 32 serialized SHA checks remain exact.
        previous=json.loads((ROOT/'docs/evidence/t721-map111-npc-art.json').read_text())['old_actors']
        actors=build_npc_assets(CLIENT,current,[int(k.split(':')[1]) for k in previous])
        self.assertEqual(len(actors),29)
        expected=json.loads((ROOT/'docs/evidence/t706-ordinary-baseline.json').read_text())
        actual={str(p.relative_to(current)):digest(p.read_bytes()) for p in current.rglob('*') if p.is_file()}
        self.assertEqual(actual,expected['files'])
        self.assertEqual(len(actual),32)
        for r in MARKED_VERIFIED:
            with self.assertRaisesRegex(ValueError,'Unreviewed'):
                build_npc_assets(CLIENT,self.out/'reject-ordinary',[r])
        self.assertFalse((self.out/'reject-ordinary').exists())

    def test_js_serialization_and_full_original_renderer(self):
        self.assertEqual((self.out/'marked/npc-marked-assets.js').read_text(),javascript(self.actors))
        self.assertEqual(json.loads((self.out/'marked/npc-marked-assets.json').read_text()),self.actors)
        result=subprocess.run(['node','tests/js/test_npc_marked_renderer.js',
            str(self.out/'marked/npc-marked-assets.js')],cwd=ROOT,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_source_changes_and_missing_sources_publish_nothing(self):
        read=Path.read_bytes
        sources={'MixMaster.exe'}|{n for r in MARKED_VERIFIED.values() for n in r['files']}
        for name in sources:
            for missing in (False,True):
                def altered(path):
                    if path==CLIENT/name:
                        if missing:raise FileNotFoundError(name)
                        return read(path)+b'changed'
                    return read(path)
                target=self.out/'unpublished'
                with self.subTest(source=name,missing=missing),patch.object(Path,'read_bytes',altered):
                    with self.assertRaises(FileNotFoundError if missing else ValueError):
                        build_npc_marked_assets(CLIENT,target)
                self.assertFalse(target.exists())

    def test_reused_decoder_keeps_strict_boundaries(self):
        raw=(CLIENT/'data/sprite/np618.an').read_bytes()
        for offset,fmt,value in [(4,'<H',0),(20,'<H',1),(26,'<B',30),(26,'<B',31),
                                 (27,'<H',0x7fff),(10,'<H',0),(18,'<H',0)]:
            bad=bytearray(raw);struct.pack_into(fmt,bad,offset,value)
            with self.subTest(offset=offset,value=value),self.assertRaises(ValueError):
                decode_effect_an(bytes(bad))
        for bad in (raw[:-1],raw+b'\0',raw[:18]):
            with self.assertRaises(ValueError):decode_effect_an(bad)

    def test_output_restrictions_no_original_or_foreign_or_symlink_writes(self):
        for out in (CLIENT,ROOT/'tests',ROOT.parent/'foreign-web'):
            with self.assertRaises(ValueError):build_npc_marked_assets(CLIENT,out)
        link=self.out/'escape';link.symlink_to('/private/tmp',target_is_directory=True)
        with self.assertRaises(ValueError):build_npc_marked_assets(CLIENT,link/'t706')
        target=self.out/'linked-output';target.mkdir()
        (target/'npc-marked-assets.js').symlink_to(CLIENT/'data/sprite/np618.an')
        with self.assertRaises(ValueError):build_npc_marked_assets(CLIENT,target)


if __name__=='__main__':unittest.main()
