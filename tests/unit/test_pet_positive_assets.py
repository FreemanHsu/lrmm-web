"""T1023 fixed assets, source rejection, exact sparse pixels and isolated publication."""
import _paths
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import struct
import tempfile
import unittest
from unittest.mock import patch
import build_pet_positive_assets as b
from fireball_effect import decode_marked_an, blend_rgb565
from ina import FormatError

CLIENT = Path(os.environ.get('LRMM_T1023_CLIENT_ROOT', '/nonexistent-t1023-originals'))


class ArchiveTests(unittest.TestCase):
    def test_archive_windows_timing_and_fixed_scope(self):
        probe = runpy.run_path(str(b.ROOT / 'docs/evidence/t1023-pet18-presentation/probe.py'))
        result = probe['check'](b.evidence())
        self.assertEqual((result['pe_windows'], result['effect_completion_tick'], result['effect_cleanup_tick'], result['caster_ticks'], result['caster_sound_tick']), (38,58,59,34,14))
        self.assertEqual(set(b.evidence()['source_sha256']), set(b.INPUTS))
        with self.assertRaisesRegex(FormatError, 'Unsupported'):
            b.build_pack(CLIENT, profile='18:4')

    def test_each_source_pin_rejects_before_decode(self):
        ref = b.evidence()
        fake = {name: name.encode() for name in b.INPUTS}
        ref['source_sha256'] = {n: b.sha(v) for n, v in fake.items()}
        for changed in b.INPUTS:
            def read(path):
                key = path.relative_to('/synthetic-client').as_posix()
                return fake[key] + (b'changed' if key == changed else b'')
            with self.subTest(source=changed), patch.object(b, 'evidence', return_value=ref), patch.object(Path, 'read_bytes', read), patch.object(b, 'inspect_sources') as inspect:
                with self.assertRaisesRegex(FormatError, 'SHA256 differs'):
                    b.build_pack('/synthetic-client')
                inspect.assert_not_called()
        with patch.object(b, 'EVIDENCE_SHA256', '0' * 64), self.assertRaisesRegex(FormatError, 'evidence SHA256'):
            b.evidence()

    def test_output_scope_and_failure_do_not_publish(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(b, 'ROOT', Path(directory).resolve()):
            root = Path(directory).resolve()
            (root / 'var').mkdir()
            for bad in [root/'web/pet-positive', root/'var/other', root/'var/t1023-nested/pack']:
                with self.assertRaisesRegex(FormatError, 'var/t1023'):
                    b.build_pet_positive_assets('/source', bad)
            existing = root/'var/t1023-existing'; existing.mkdir()
            (existing/'keep').write_bytes(b'unchanged')
            with self.assertRaisesRegex(FormatError, 'fresh'):
                b.build_pet_positive_assets('/source', existing)
            link = root/'var/t1023-link'; link.symlink_to(existing)
            with self.assertRaisesRegex(FormatError, 'symlink'):
                b.build_pet_positive_assets('/source', link)
            with self.assertRaisesRegex(FormatError, 'overlaps'):
                b.build_pet_positive_assets(root/'var', root/'var/t1023-source')
            with patch.object(b, 'build_pack', side_effect=FormatError('incomplete original')):
                with self.assertRaisesRegex(FormatError, 'incomplete'):
                    b.build_pet_positive_assets('/source', root/'var/t1023-failed')
            self.assertFalse((root/'var/t1023-failed').exists())
            self.assertEqual((existing/'keep').read_bytes(), b'unchanged')

    def test_exact_direction_refs_and_native_blending(self):
        m = b.evidence()['metadata']
        bases = [18]*4+[19]*4+[20]*5+[21]*4
        for direction, bank in enumerate([0,1,2,3,4,3,2,1]):
            self.assertEqual(m['caster']['resolved'][direction], [[base+26*bank,direction>=5] for base in bases])
        self.assertEqual(m['effect']['keep_counts']['30'], 26902)
        # keep30 writes the destination plus source contribution; not generic alpha skip.
        self.assertEqual(blend_rgb565(1,30,0), 1)
        for color, keep, dest in [(0x7fff,0,0), (0x7fff,30,0xffff), (0x421,17,0x7923)]:
            r=((color>>10)&31)+((dest>>11)&31)*keep//30
            g=((color>>5)&31)+((dest>>6)&31)*keep//30
            blue=(color&31)+(dest&31)*keep//30
            self.assertEqual(blend_rgb565(color,keep,dest), (((r<<5)|g)<<6|blue)&65535)


@unittest.skipUnless(CLIENT.is_dir(), 'explicit LRMM_T1023_CLIENT_ROOT required for original resources')
class OriginalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = {n: ((CLIENT/n).stat().st_mtime_ns, b.sha((CLIENT/n).read_bytes())) for n in b.INPUTS}
        cls.pack, cls.files = b.build_pack(CLIENT)
        cls.ref = b.evidence()

    @classmethod
    def tearDownClass(cls):
        after = {n: ((CLIENT/n).stat().st_mtime_ns, b.sha((CLIENT/n).read_bytes())) for n in b.INPUTS}
        assert after == cls.before

    def test_every_sparse_pixel_against_independent_record_walk(self):
        raw = (CLIENT/'data/sprite/ef190.an').read_bytes()
        pos=4
        for index, frame in enumerate(self.pack['effects']['ef190']['frames']):
            marker,x,y,w,h,size=struct.unpack_from('<HhhHHI',raw,pos)
            self.assertEqual(marker,0x7531)
            self.assertEqual([frame[k] for k in ('x','y','width','height')],[x,y,w,h])
            end=pos+14+size; q=pos+14; records=struct.unpack_from('<H',raw,q)[0];q+=2
            px=py=0; pixels=[]
            for _ in range(records):
                high,skip,run=struct.unpack_from('<HHH',raw,q);q+=6
                self.assertEqual(high,0);px+=skip
                if run==65535:
                    self.assertEqual(struct.unpack_from('<H',raw,q)[0],w);q+=2
                    self.assertEqual(px,w);px=0;py+=1
                else:
                    for _ in range(run):
                        keep,color=struct.unpack_from('<BH',raw,q);q+=3
                        pixels.append([px,py,keep,color]);px+=1
            self.assertEqual((q,py,px),(end,h,0))
            self.assertEqual(frame['pixels'],pixels)
            digest=b.sha(b''.join(struct.pack('<HHBH',*p) for p in pixels))
            self.assertEqual(digest,self.ref['metadata']['effect']['frames'][index]['decoded_xy_keep_rgb555_sha256'])
            pos=end
        self.assertEqual(pos,len(raw))

    def test_parser_limits_mutations_and_complete_ina(self):
        raw = (CLIENT/'data/sprite/ef190.an').read_bytes()
        with patch.object(b,'decode_marked_an',wraps=decode_marked_an) as decoder:
            b.decode_effect(raw)
        self.assertEqual(decoder.call_count,30)
        self.assertTrue(all(c.kwargs==dict(max_frames=1,max_pixels=181373) for c in decoder.call_args_list))
        changes=[]
        for offset,value,fmt in [(0,29,'<I'),(4,0,'<H'),(14,0xffffffff,'<I'),(20,1,'<H')]:
            bad=bytearray(raw);struct.pack_into(fmt,bad,offset,value);changes.append(bytes(bad))
        for bad in [raw[:-1],raw+b'\0',*changes]:
            with self.assertRaises(FormatError):b.decode_effect(bad)
        with self.assertRaisesRegex(FormatError,'frame cap'):
            decode_marked_an(raw,max_frames=30,max_pixels=181373)
        sources={n:(CLIENT/n).read_bytes() for n in b.INPUTS}
        sources['data/sprite/ef190.ina']=sources['data/sprite/ef190.ina'][:-1]
        with self.assertRaisesRegex(FormatError,'truncated'):b.inspect_sources(sources)

    def test_only_success_family_audio_and_target_idle_metadata(self):
        p=self.pack;e=p['effects']['ef190']
        self.assertEqual((p['skill'],p['level'],p['pet_level']), (18,3,35))
        self.assertEqual(set(p['effects']),{'ef190'})
        self.assertEqual(set(p['actors']),{'278'})
        self.assertEqual(p['target'],dict(kind=3,type=0,posture_action=0,preserve_direction=True))
        self.assertEqual(e['steps'],[dict(frame=i,flags=32,visible=True) for i in range(30)])
        self.assertEqual((e['creation_sound'],e['completion_step'],e['successor_trigger']), (96,29,None))
        for n,frames in [(96,27917),(169,9861)]:
            s=p['sounds'][str(n)]
            self.assertEqual((s['sample_rate'],s['channels'],s['sample_width'],s['sample_frames']),(22050,2,2,frames))
            self.assertEqual(self.files[s['file']],(CLIENT/f'data/effect/{n:04}.wav').read_bytes())
        self.assertFalse({'hp','mp','duration_ms','effects_complete'} & set(p))

    def test_fresh_build_determinism_manifest_and_js(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(b,'ROOT',Path(directory).resolve()):
            root=Path(directory).resolve()
            one=root/'var/t1023-one';two=root/'var/t1023-two'
            b.build_pet_positive_assets(CLIENT,one);b.build_pet_positive_assets(CLIENT,two)
            self.assertEqual(set(p.name for p in one.iterdir()),set(b.FILES))
            for n in b.FILES:self.assertEqual((one/n).read_bytes(),(two/n).read_bytes())
            manifest=json.loads((one/'manifest.json').read_text())
            for n,h in manifest['output_sha256'].items():self.assertEqual(b.sha((one/n).read_bytes()),h)
            js=(one/'pet-positive-assets.js').read_text()
            payload=js.split('const pack=',1)[1].split(';root.PET_POSITIVE_ASSETS',1)[0]
            self.assertEqual(json.loads(payload),self.pack)


if __name__ == '__main__':
    unittest.main()
