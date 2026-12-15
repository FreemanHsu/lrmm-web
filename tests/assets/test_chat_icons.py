"""Offline comparison of the 1707 emote dispatch, selector and local cache."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import struct
import unittest

import _paths
from PIL import Image
import build_chat_emotes as icons
from research_inventory import CLIENT_ASM, HASHES, virtual_read


@unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'Original client required')
class ChatIcons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = Path(os.environ['LRMM_CLIENT_ROOT'])
        cls.pairs = icons.sources(cls.client)
        cls.cache = icons.export(cls.client)

    def test_dispatch_and_bank(self):
        client = (self.client/'MixMaster.exe').read_bytes()
        self.assertEqual(sha256(client).hexdigest(), HASHES['client'])
        asm = CLIENT_ASM.read_bytes()
        self.assertEqual(sha256(asm).hexdigest(), HASHES['client_asm'])
        lines = {int(row[:8],16): row[9:].strip() for row in asm.decode('ascii','replace').splitlines()
                 if re.match(r'^[0-9a-fA-F]{8} ', row)}
        self.assertEqual(virtual_read(client, 0x45b72c + 15*4, 4), struct.pack('<I',0x45af0e))
        self.assertEqual(virtual_read(client, 0x51d2d8, 10), b'ze%03d.ina')
        for pc, op in {
            0x4249df:'xor edi, edi', 0x4249e1:'mov esi, 0x53be60', 0x4249ef:'push 0xf',
            0x4249f1:'push edi', 0x4249f8:'call 0x45ade0', 0x424a07:'inc edi',
            0x424a08:'cmp esi, 0x53be9c', 0x45af0f:'push 0x51d2d8',
            0x4685a5:'cmp bl, 0xf', 0x4685b5:'mov eax, dword ptr [ebx*4 + 0x53be60]',
            0x48fcd2:'cmp bl, 0xf', 0x48fcf0:'push 0x7d', 0x48fd0d:'inc eax',
            0x48fd0f:'push 0xb', 0x48fd11:'call 0x42f190', 0x48fd2e:'call 0x4141e0',
            0x40e35e:'call 0x46b510', 0x40e365:'jne 0x40e3cc', 0x46b518:'mov edi, 1',
            0x46b562:'cmp edi, 0xf', 0x46b570:'mov eax, edi',
            0x46fd1b:'call 0x46b510', 0x46fd33:'dec esi',
            0x46fd48:'mov ecx, dword ptr [esi*4 + 0x53be60]',
            0x46fd60:'mov eax, dword ptr [edx + 0x2c]', 0x46fd80:'call 0x45b870',
            0x40e31e:'call dword ptr [0x51b220]', 0x40e327:'mov dword ptr [ecx + 0x154], eax',
            0x40e34d:'mov byte ptr [edx + 0x152], 1', 0x418723:'sub eax, dword ptr [esi + 0x154]',
            0x418729:'cmp eax, 0x1388', 0x41872e:'jbe 0x418737',
            0x418730:'mov byte ptr [esi + 0x152], 0', 0x41a2c3:'cmp eax, 0x1388',
            0x47c8bb:'call 0x478da0', 0x478ea1:'mov eax, 0x53be60', 0x478eb2:'inc esi',
            0x478ec3:'dec edx', 0x478eca:'mov dword ptr [edx + 0x2c], ebx',
            0x478ed0:'cmp eax, 0x53be9c'
        }.items():
            self.assertEqual(lines[pc], op, hex(pc))

    def test_every_step_and_tile(self):
        image = Image.open(io.BytesIO(self.cache['icons.png']))
        self.assertEqual(image.size, (560,840))
        css = self.cache['icons.css'].decode('ascii')
        self.assertEqual(css.count('@keyframes'), 9)
        for i, (name, an, ina) in enumerate(self.pairs):
            self.assertEqual(name, f'ze{i:03}')
            count, = struct.unpack_from('<I', an)
            steps, = struct.unpack_from('<I', ina, 488)
            self.assertEqual(len(ina), 496+steps*74)
            indices = [struct.unpack_from('<h', ina, 507+74*t)[0] for t in range(steps)]
            self.assertEqual(icons.sequence(name, ina, count), indices)
            # ze002 has nine tiles but the source sequence skips tile seven.
            self.assertEqual(set(range(count))-set(indices), {7} if i == 2 else set())
            self.assertIn(f'[data-chat-icon="{i}"]::before{{background-position:0px {-56*i}px}}', css)
            if i < 9:
                self.assertIn(f'animation:chat-ze{i:02} {steps*25}ms step-end 1', css)
                rules = css.split(f'@keyframes chat-ze{i:02}{{\n')[1].split('\n@media')[0]
                keys = [(float(p), int(x), int(y)) for p, x, y in re.findall(
                    r'([0-9.]+)%\{background-position:(-?\d+)px (-?\d+)px\}', rules)]
                for tick, index in enumerate(indices):
                    _, x, y = max(k for k in keys if k[0] < (tick+.5)*100/steps)
                    self.assertEqual((x,y), (-56*index,-56*i))
            for j, frame in enumerate(icons.frames(an)):
                left, top, pixels = frame
                for x, y, keep, v in pixels:
                    r, g, b = ((v>>s & 31) + d*keep//30 for s,d in [(10,3),(5,6),(0,7)])
                    value = ((r<<11)|(g<<6)|b)&65535
                    pos = (56*j+26+left+x, 56*i+48+top+y)
                    self.assertEqual(image.getpixel(pos), ((value>>11)*255//31,
                        ((value>>5)&63)*255//63, (value&31)*255//31))

    def test_cache_and_script_limits(self):
        manifest = json.loads((_paths.ROOT/'assets-manifest.json').read_text())['files']
        for filename, data in self.cache.items():
            self.assertEqual(manifest['chat-emotes/'+filename],
                             dict(bytes=len(data),sha256=sha256(data).hexdigest()))
        for name, an, ina in self.pairs:
            with self.assertRaises(ValueError):
                icons.sequence(name, ina, 0)
            with self.assertRaises(ValueError):
                list(icons.frames(an[:-1]))
