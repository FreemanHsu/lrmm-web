#!/usr/bin/env python3
"""T022 read-only static evidence. Default archive-only; no game/network/write IO.
Archive checks integrity and deterministic consequences, not source authenticity.
--full-source verifies original binary/disassembly/map hashes and every archived byte.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]

BUNDLE = json.loads(r'''
{
  "sources": {
    "client": {
      "path": "/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe",
      "sha256": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a"
    },
    "server": {
      "path": "/private/tmp/lrmm-growth.eTFN7n/ZoneServer",
      "sha256": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb"
    },
    "client_asm": {
      "path": "/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt",
      "sha256": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e"
    },
    "server_asm": {
      "path": "/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm",
      "sha256": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
    },
    "map": {
      "path": "/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map/111.xmp",
      "sha256": "1379048beba7012b73763738d78d15cd41c95b00e3d2dc78f3c6c7401707cc76"
    }
  },
  "segments": [
    {
      "source": "server",
      "label": "NPC Create",
      "address": 135048352,
      "hex": "5589e557565383ec1c8b45088b55108b4d148b5d08c600018b4518885329c0ea03884b2ac0e90388532b884b2c8b4d088943308b450c0fb6512a668943040fb643298d4a018d58ff83c0013dff0000008945f07e07c745f0ff00000081f9ff00000089cf7e05bfff00000089d8c1f81ff7d021c30fb6f33b75f0885dea7f5683ea0189d0c1f81ff7d021c20fb6da8855eb895dec3b7dec7c2f0fb65deb8b45ec8b550883c301c744240c0700000089442408897424048b4230890424e81f4affff0fb6c339f87ed88045ea010fb675ea3b75f07ebf8b4d08c681e00000000083c41c5b5e5f5dc3",
      "sha256": "f54aec2e4addc65aee0426dd02c732e66d8e111078b7452138e752f721d30612",
      "assembly": "080caca0 <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)>:\n80caca0:      \tpush\tebp\n80caca1:      \tmov\tebp, esp\n80caca3:      \tpush\tedi\n80caca4:      \tpush\tesi\n80caca5:      \tpush\tebx\n80caca6:      \tsub\tesp, 0x1c\n80caca9:      \tmov\teax, dword ptr [ebp + 0x8]\n80cacac:      \tmov\tedx, dword ptr [ebp + 0x10]\n80cacaf:      \tmov\tecx, dword ptr [ebp + 0x14]\n80cacb2:      \tmov\tebx, dword ptr [ebp + 0x8]\n80cacb5:      \tmov\tbyte ptr [eax], 0x1\n80cacb8:      \tmov\teax, dword ptr [ebp + 0x18]\n80cacbb:      \tmov\tbyte ptr [ebx + 0x29], dl\n80cacbe:      \tshr\tdl, 0x3\n80cacc1:      \tmov\tbyte ptr [ebx + 0x2a], cl\n80cacc4:      \tshr\tcl, 0x3\n80cacc7:      \tmov\tbyte ptr [ebx + 0x2b], dl\n80cacca:      \tmov\tbyte ptr [ebx + 0x2c], cl\n80caccd:      \tmov\tecx, dword ptr [ebp + 0x8]\n80cacd0:      \tmov\tdword ptr [ebx + 0x30], eax\n80cacd3:      \tmov\teax, dword ptr [ebp + 0xc]\n80cacd6:      \tmovzx\tedx, byte ptr [ecx + 0x2a]\n80cacda:      \tmov\tword ptr [ebx + 0x4], ax\n80cacde:      \tmovzx\teax, byte ptr [ebx + 0x29]\n80cace2:      \tlea\tecx, [edx + 0x1]\n80cace5:      \tlea\tebx, [eax - 0x1]\n80cace8:      \tadd\teax, 0x1\n80caceb:      \tcmp\teax, 0xff\n80cacf0:      \tmov\tdword ptr [ebp - 0x10], eax\n80cacf3:      \tjle\t0x80cacfc <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)+0x5c>\n80cacf5:      \tmov\tdword ptr [ebp - 0x10], 0xff\n80cacfc:      \tcmp\tecx, 0xff\n80cad02:      \tmov\tedi, ecx\n80cad04:      \tjle\t0x80cad0b <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)+0x6b>\n80cad06:      \tmov\tedi, 0xff\n80cad0b:      \tmov\teax, ebx\n80cad0d:      \tsar\teax, 0x1f\n80cad10:      \tnot\teax\n80cad12:      \tand\tebx, eax\n80cad14:      \tmovzx\tesi, bl\n80cad17:      \tcmp\tesi, dword ptr [ebp - 0x10]\n80cad1a:      \tmov\tbyte ptr [ebp - 0x16], bl\n80cad1d:      \tjg\t0x80cad75 <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)+0xd5>\n80cad1f:      \tsub\tedx, 0x1\n80cad22:      \tmov\teax, edx\n80cad24:      \tsar\teax, 0x1f\n80cad27:      \tnot\teax\n80cad29:      \tand\tedx, eax\n80cad2b:      \tmovzx\tebx, dl\n80cad2e:      \tmov\tbyte ptr [ebp - 0x15], dl\n80cad31:      \tmov\tdword ptr [ebp - 0x14], ebx\n80cad34:      \tcmp\tedi, dword ptr [ebp - 0x14]\n80cad37:      \tjl\t0x80cad68 <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)+0xc8>\n80cad39:      \tmovzx\tebx, byte ptr [ebp - 0x15]\n80cad3d:      \tmov\teax, dword ptr [ebp - 0x14]\n80cad40:      \tmov\tedx, dword ptr [ebp + 0x8]\n80cad43:      \tadd\tebx, 0x1\n80cad46:      \tmov\tdword ptr [esp + 0xc], 0x7\n80cad4e:      \tmov\tdword ptr [esp + 0x8], eax\n80cad52:      \tmov\tdword ptr [esp + 0x4], esi\n80cad56:      \tmov\teax, dword ptr [edx + 0x30]\n80cad59:      \tmov\tdword ptr [esp], eax\n80cad5c:      \tcall\t0x80bf780 <XMAP::OnBlock(unsigned char, unsigned char, unsigned char)>\n80cad61:      \tmovzx\teax, bl\n80cad64:      \tcmp\teax, edi\n80cad66:      \tjle\t0x80cad40 <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)+0xa0>\n80cad68:      \tadd\tbyte ptr [ebp - 0x16], 0x1\n80cad6c:      \tmovzx\tesi, byte ptr [ebp - 0x16]\n80cad70:      \tcmp\tesi, dword ptr [ebp - 0x10]\n80cad73:      \tjle\t0x80cad34 <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)+0x94>\n80cad75:      \tmov\tecx, dword ptr [ebp + 0x8]\n80cad78:      \tmov\tbyte ptr [ecx + 0xe0], 0x0\n80cad7f:      \tadd\tesp, 0x1c\n80cad82:      \tpop\tebx\n80cad83:      \tpop\tesi\n80cad84:      \tpop\tedi\n80cad85:      \tpop\tebp\n80cad86:      \tret"
    },
    {
      "source": "server",
      "label": "NPC SetBlock",
      "address": 135037072,
      "hex": "5589e557565383ec1c8b45088038000f84a000000089c10fb640290fb6512a8d58ff83c0013dff0000008d4a018945f00f8f9100000081f9ff00000089cf7f7d89d8c1f81ff7d021c30fb6f33b75f0885dea7f6183ea0189d0c1f81ff7d021c20fb6c28855eb8945ec8db426000000003b7dec7c330fb65deb8b45ec8d7426008b550883c301c744240c0700000089442408897424048b4230890424e84f76ffff0fb6c339f87ed88045ea010fb675ea3b75f07ebb83c41c5b5e5f5dc3bfff000000e979ffffff81f9ff00000089cfc745f0ff0000000f8e64ffffffebdf",
      "sha256": "b9ad58a7cc83eacdd5c97d95d49ade3ef3fda4f91d71ab9dce4670c3ba7f870c",
      "assembly": "080c8090 <XNPC::SetBlock()>:\n80c8090:      \tpush\tebp\n80c8091:      \tmov\tebp, esp\n80c8093:      \tpush\tedi\n80c8094:      \tpush\tesi\n80c8095:      \tpush\tebx\n80c8096:      \tsub\tesp, 0x1c\n80c8099:      \tmov\teax, dword ptr [ebp + 0x8]\n80c809c:      \tcmp\tbyte ptr [eax], 0x0\n80c809f:      \tje\t0x80c8145 <XNPC::SetBlock()+0xb5>\n80c80a5:      \tmov\tecx, eax\n80c80a7:      \tmovzx\teax, byte ptr [eax + 0x29]\n80c80ab:      \tmovzx\tedx, byte ptr [ecx + 0x2a]\n80c80af:      \tlea\tebx, [eax - 0x1]\n80c80b2:      \tadd\teax, 0x1\n80c80b5:      \tcmp\teax, 0xff\n80c80ba:      \tlea\tecx, [edx + 0x1]\n80c80bd:      \tmov\tdword ptr [ebp - 0x10], eax\n80c80c0:      \tjg\t0x80c8157 <XNPC::SetBlock()+0xc7>\n80c80c6:      \tcmp\tecx, 0xff\n80c80cc:      \tmov\tedi, ecx\n80c80ce:      \tjg\t0x80c814d <XNPC::SetBlock()+0xbd>\n80c80d0:      \tmov\teax, ebx\n80c80d2:      \tsar\teax, 0x1f\n80c80d5:      \tnot\teax\n80c80d7:      \tand\tebx, eax\n80c80d9:      \tmovzx\tesi, bl\n80c80dc:      \tcmp\tesi, dword ptr [ebp - 0x10]\n80c80df:      \tmov\tbyte ptr [ebp - 0x16], bl\n80c80e2:      \tjg\t0x80c8145 <XNPC::SetBlock()+0xb5>\n80c80e4:      \tsub\tedx, 0x1\n80c80e7:      \tmov\teax, edx\n80c80e9:      \tsar\teax, 0x1f\n80c80ec:      \tnot\teax\n80c80ee:      \tand\tedx, eax\n80c80f0:      \tmovzx\teax, dl\n80c80f3:      \tmov\tbyte ptr [ebp - 0x15], dl\n80c80f6:      \tmov\tdword ptr [ebp - 0x14], eax\n80c80f9:      \tlea\tesi, [esi + eiz]\n80c8100:      \tcmp\tedi, dword ptr [ebp - 0x14]\n80c8103:      \tjl\t0x80c8138 <XNPC::SetBlock()+0xa8>\n80c8105:      \tmovzx\tebx, byte ptr [ebp - 0x15]\n80c8109:      \tmov\teax, dword ptr [ebp - 0x14]\n80c810c:      \tlea\tesi, [esi + eiz]\n80c8110:      \tmov\tedx, dword ptr [ebp + 0x8]\n80c8113:      \tadd\tebx, 0x1\n80c8116:      \tmov\tdword ptr [esp + 0xc], 0x7\n80c811e:      \tmov\tdword ptr [esp + 0x8], eax\n80c8122:      \tmov\tdword ptr [esp + 0x4], esi\n80c8126:      \tmov\teax, dword ptr [edx + 0x30]\n80c8129:      \tmov\tdword ptr [esp], eax\n80c812c:      \tcall\t0x80bf780 <XMAP::OnBlock(unsigned char, unsigned char, unsigned char)>\n80c8131:      \tmovzx\teax, bl\n80c8134:      \tcmp\teax, edi\n80c8136:      \tjle\t0x80c8110 <XNPC::SetBlock()+0x80>\n80c8138:      \tadd\tbyte ptr [ebp - 0x16], 0x1\n80c813c:      \tmovzx\tesi, byte ptr [ebp - 0x16]\n80c8140:      \tcmp\tesi, dword ptr [ebp - 0x10]\n80c8143:      \tjle\t0x80c8100 <XNPC::SetBlock()+0x70>\n80c8145:      \tadd\tesp, 0x1c\n80c8148:      \tpop\tebx\n80c8149:      \tpop\tesi\n80c814a:      \tpop\tedi\n80c814b:      \tpop\tebp\n80c814c:      \tret\n80c814d:      \tmov\tedi, 0xff\n80c8152:      \tjmp\t0x80c80d0 <XNPC::SetBlock()+0x40>\n80c8157:      \tcmp\tecx, 0xff\n80c815d:      \tmov\tedi, ecx\n80c815f:      \tmov\tdword ptr [ebp - 0x10], 0xff\n80c8166:      \tjle\t0x80c80d0 <XNPC::SetBlock()+0x40>\n80c816c:      \tjmp\t0x80c814d <XNPC::SetBlock()+0xbd>"
    },
    {
      "source": "server",
      "label": "NPC Destroy",
      "address": 135047872,
      "hex": "5589e58b45088d90e4000000c60000c6402800c780e400000000000000c7420400000000c7420800000000c7420c000000005dc3",
      "sha256": "5b0cde2181cf4e4c8df27bd2a4be740ee87adc433452ab623a609b158705c325",
      "assembly": "080caac0 <XNPC::Destroy()>:\n80caac0:      \tpush\tebp\n80caac1:      \tmov\tebp, esp\n80caac3:      \tmov\teax, dword ptr [ebp + 0x8]\n80caac6:      \tlea\tedx, [eax + 0xe4]\n80caacc:      \tmov\tbyte ptr [eax], 0x0\n80caacf:      \tmov\tbyte ptr [eax + 0x28], 0x0\n80caad3:      \tmov\tdword ptr [eax + 0xe4], 0x0\n80caadd:      \tmov\tdword ptr [edx + 0x4], 0x0\n80caae4:      \tmov\tdword ptr [edx + 0x8], 0x0\n80caaeb:      \tmov\tdword ptr [edx + 0xc], 0x0\n80caaf2:      \tpop\tebp\n80caaf3:      \tret"
    },
    {
      "source": "server",
      "label": "NPC Reset",
      "address": 135036560,
      "hex": "5589e58b45088d90e4000000c60000c6402800c780e400000000000000c7420400000000c7420800000000c7420c000000005dc3",
      "sha256": "5b0cde2181cf4e4c8df27bd2a4be740ee87adc433452ab623a609b158705c325",
      "assembly": "080c7e90 <XNPC::Reset()>:\n80c7e90:      \tpush\tebp\n80c7e91:      \tmov\tebp, esp\n80c7e93:      \tmov\teax, dword ptr [ebp + 0x8]\n80c7e96:      \tlea\tedx, [eax + 0xe4]\n80c7e9c:      \tmov\tbyte ptr [eax], 0x0\n80c7e9f:      \tmov\tbyte ptr [eax + 0x28], 0x0\n80c7ea3:      \tmov\tdword ptr [eax + 0xe4], 0x0\n80c7ead:      \tmov\tdword ptr [edx + 0x4], 0x0\n80c7eb4:      \tmov\tdword ptr [edx + 0x8], 0x0\n80c7ebb:      \tmov\tdword ptr [edx + 0xc], 0x0\n80c7ec2:      \tpop\tebp\n80c7ec3:      \tret"
    },
    {
      "source": "server",
      "label": "NPC service state",
      "address": 135036976,
      "hex": "5589e58b55080fb682e000000084c0740d83e80184c08882e000000075098955085de919ffffff5dc3908db6000000005589e58b55080fb682e000000083c0018882e00000002c0174065dc38d7426008955085de9e7feffff",
      "sha256": "80cb61293c5324a8b03fa4fa7cbcfcc72db7e6e337898bcc5f0e2f8a8d505ed7",
      "assembly": "080c8030 <XNPC::OpenNpc()>:\n80c8030:      \tpush\tebp\n80c8031:      \tmov\tebp, esp\n80c8033:      \tmov\tedx, dword ptr [ebp + 0x8]\n80c8036:      \tmovzx\teax, byte ptr [edx + 0xe0]\n80c803d:      \ttest\tal, al\n80c803f:      \tje\t0x80c804e <XNPC::OpenNpc()+0x1e>\n80c8041:      \tsub\teax, 0x1\n80c8044:      \ttest\tal, al\n80c8046:      \tmov\tbyte ptr [edx + 0xe0], al\n80c804c:      \tjne\t0x80c8057 <XNPC::OpenNpc()+0x27>\n80c804e:      \tmov\tdword ptr [ebp + 0x8], edx\n80c8051:      \tpop\tebp\n80c8052:      \tjmp\t0x80c7f70 <XNPC::SendNpcStatePacket()>\n80c8057:      \tpop\tebp\n80c8058:      \tret\n80c8059:      \tnop\n80c805a:      \tlea\tesi, [esi]\n080c8060 <XNPC::ClosingNpc()>:\n80c8060:      \tpush\tebp\n80c8061:      \tmov\tebp, esp\n80c8063:      \tmov\tedx, dword ptr [ebp + 0x8]\n80c8066:      \tmovzx\teax, byte ptr [edx + 0xe0]\n80c806d:      \tadd\teax, 0x1\n80c8070:      \tmov\tbyte ptr [edx + 0xe0], al\n80c8076:      \tsub\tal, 0x1\n80c8078:      \tje\t0x80c8080 <XNPC::ClosingNpc()+0x20>\n80c807a:      \tpop\tebp\n80c807b:      \tret\n80c807c:      \tlea\tesi, [esi + eiz]\n80c8080:      \tmov\tdword ptr [ebp + 0x8], edx\n80c8083:      \tpop\tebp\n80c8084:      \tjmp\t0x80c7f70 <XNPC::SendNpcStatePacket()>"
    },
    {
      "source": "server",
      "label": "MakeMyNpc",
      "address": 135090640,
      "hex": "5589e557565331db83ec7c8b45080fb7550c8945f00510742500668955eeeb1183c30105f400000083fb400f84cb00000080380075ea8b4df069c3f40000008dbc08107425000fb745ee893c2469c0c00b00008db080627508e8622cffff8d4604894424048d4707890424e83879f7ff0fb746168d4c240431d288472d0fb646118847060fb6461988472e0fb745ee894de8668947028d86680b00008945e483fa5872468d47340fb7db890424e81eccf9ff8b55f0895424100fb646158944240c0fb64614895c2404893c2489442408e8fb59ffff8b4df0895d0c894d0883c47c5b5e5f5de966fdffff8b4de48b45e80fb60c11880c1083c201eba383c47c5b5e5f5dc3",
      "sha256": "bab7bf416868b966edd297b26a83c7966ec48b2577485f838e1e184df319d788",
      "assembly": "080d51d0 <X_ZONE::MakeMyNpc(unsigned short)>:\n80d51d0:      \tpush\tebp\n80d51d1:      \tmov\tebp, esp\n80d51d3:      \tpush\tedi\n80d51d4:      \tpush\tesi\n80d51d5:      \tpush\tebx\n80d51d6:      \txor\tebx, ebx\n80d51d8:      \tsub\tesp, 0x7c\n80d51db:      \tmov\teax, dword ptr [ebp + 0x8]\n80d51de:      \tmovzx\tedx, word ptr [ebp + 0xc]\n80d51e2:      \tmov\tdword ptr [ebp - 0x10], eax\n80d51e5:      \tadd\teax, 0x257410\n80d51ea:      \tmov\tword ptr [ebp - 0x12], dx\n80d51ee:      \tjmp\t0x80d5201 <X_ZONE::MakeMyNpc(unsigned short)+0x31>\n80d51f0:      \tadd\tebx, 0x1\n80d51f3:      \tadd\teax, 0xf4\n80d51f8:      \tcmp\tebx, 0x40\n80d51fb:      \tje\t0x80d52cc <X_ZONE::MakeMyNpc(unsigned short)+0xfc>\n80d5201:      \tcmp\tbyte ptr [eax], 0x0\n80d5204:      \tjne\t0x80d51f0 <X_ZONE::MakeMyNpc(unsigned short)+0x20>\n80d5206:      \tmov\tecx, dword ptr [ebp - 0x10]\n80d5209:      \timul\teax, ebx, 0xf4\n80d520f:      \tlea\tedi, [eax + ecx + 0x257410]\n80d5216:      \tmovzx\teax, word ptr [ebp - 0x12]\n80d521a:      \tmov\tdword ptr [esp], edi\n80d521d:      \timul\teax, eax, 0xbc0\n80d5223:      \tlea\tesi, [eax + 0x8756280]\n80d5229:      \tcall\t0x80c7e90 <XNPC::Reset()>\n80d522e:      \tlea\teax, [esi + 0x4]\n80d5231:      \tmov\tdword ptr [esp + 0x4], eax\n80d5235:      \tlea\teax, [edi + 0x7]\n80d5238:      \tmov\tdword ptr [esp], eax\n80d523b:      \tcall\t0x804cb78 <strcpy@plt>\n80d5240:      \tmovzx\teax, word ptr [esi + 0x16]\n80d5244:      \tlea\tecx, [esp + 0x4]\n80d5248:      \txor\tedx, edx\n80d524a:      \tmov\tbyte ptr [edi + 0x2d], al\n80d524d:      \tmovzx\teax, byte ptr [esi + 0x11]\n80d5251:      \tmov\tbyte ptr [edi + 0x6], al\n80d5254:      \tmovzx\teax, byte ptr [esi + 0x19]\n80d5258:      \tmov\tbyte ptr [edi + 0x2e], al\n80d525b:      \tmovzx\teax, word ptr [ebp - 0x12]\n80d525f:      \tmov\tdword ptr [ebp - 0x18], ecx\n80d5262:      \tmov\tword ptr [edi + 0x2], ax\n80d5266:      \tlea\teax, [esi + 0xb68]\n80d526c:      \tmov\tdword ptr [ebp - 0x1c], eax\n80d526f:      \tcmp\tedx, 0x58\n80d5272:      \tjb\t0x80d52ba <X_ZONE::MakeMyNpc(unsigned short)+0xea>\n80d5274:      \tlea\teax, [edi + 0x34]\n80d5277:      \tmovzx\tebx, bx\n80d527a:      \tmov\tdword ptr [esp], eax\n80d527d:      \tcall\t0x8071ea0 <CQuest::SetQuestSchedule(st_QuestSchedule)>\n80d5282:      \tmov\tedx, dword ptr [ebp - 0x10]\n80d5285:      \tmov\tdword ptr [esp + 0x10], edx\n80d5289:      \tmovzx\teax, byte ptr [esi + 0x15]\n80d528d:      \tmov\tdword ptr [esp + 0xc], eax\n80d5291:      \tmovzx\teax, byte ptr [esi + 0x14]\n80d5295:      \tmov\tdword ptr [esp + 0x4], ebx\n80d5299:      \tmov\tdword ptr [esp], edi\n80d529c:      \tmov\tdword ptr [esp + 0x8], eax\n80d52a0:      \tcall\t0x80caca0 <XNPC::Create(unsigned short, unsigned char, unsigned char, X_ZONE*)>\n80d52a5:      \tmov\tecx, dword ptr [ebp - 0x10]\n80d52a8:      \tmov\tdword ptr [ebp + 0xc], ebx\n80d52ab:      \tmov\tdword ptr [ebp + 0x8], ecx\n80d52ae:      \tadd\tesp, 0x7c\n80d52b1:      \tpop\tebx\n80d52b2:      \tpop\tesi\n80d52b3:      \tpop\tedi\n80d52b4:      \tpop\tebp\n80d52b5:      \tjmp\t0x80d5020 <X_ZONE::RegistMyNpc(unsigned short)>\n80d52ba:      \tmov\tecx, dword ptr [ebp - 0x1c]\n80d52bd:      \tmov\teax, dword ptr [ebp - 0x18]\n80d52c0:      \tmovzx\tecx, byte ptr [ecx + edx]\n80d52c4:      \tmov\tbyte ptr [eax + edx], cl\n80d52c7:      \tadd\tedx, 0x1\n80d52ca:      \tjmp\t0x80d526f <X_ZONE::MakeMyNpc(unsigned short)+0x9f>\n80d52cc:      \tadd\tesp, 0x7c\n80d52cf:      \tpop\tebx\n80d52d0:      \tpop\tesi\n80d52d1:      \tpop\tedi\n80d52d2:      \tpop\tebp\n80d52d3:      \tret"
    },
    {
      "source": "server",
      "label": "Zone load NPC loop",
      "address": 135101049,
      "hex": "895c2404893c24e8cb8afeff85c00f85470100000fb68728a22b0084c00f851c01000066c787f86128000000f686a8f67408200f85c900000080bf27b12500000f85af000000a1f405100931f631db898718a22b00eb1183c60181c3c00b000081fed0070000742780bb806275080074e60fb78392627508663b8710b1250075d689742404893c24e8cad6ffffebc8",
      "sha256": "1a0e57e3fe22536adaec035161f1ede2a5b1fffcaf3e6ae0a0d80ed39b8cd374",
      "assembly": "80d7a79:      \tmov\tdword ptr [esp + 0x4], ebx\n80d7a7d:      \tmov\tdword ptr [esp], edi\n80d7a80:      \tcall\t0x80c0550 <XMAP::Load_Map(char*)>\n80d7a85:      \ttest\teax, eax\n80d7a87:      \tjne\t0x80d7bd4 <X_ZONE::Create(unsigned short)+0x264>\n80d7a8d:      \tmovzx\teax, byte ptr [edi + 0x2ba228]\n80d7a94:      \ttest\tal, al\n80d7a96:      \tjne\t0x80d7bb8 <X_ZONE::Create(unsigned short)+0x248>\n80d7a9c:      \tmov\tword ptr [edi + 0x2861f8], 0x0\n80d7aa5:      \ttest\tbyte ptr [esi + 0x874f6a8], 0x20\n80d7aac:      \tjne\t0x80d7b7b <X_ZONE::Create(unsigned short)+0x20b>\n80d7ab2:      \tcmp\tbyte ptr [edi + 0x25b127], 0x0\n80d7ab9:      \tjne\t0x80d7b6e <X_ZONE::Create(unsigned short)+0x1fe>\n80d7abf:      \tmov\teax, dword ptr [0x91005f4]\n80d7ac4:      \txor\tesi, esi\n80d7ac6:      \txor\tebx, ebx\n80d7ac8:      \tmov\tdword ptr [edi + 0x2ba218], eax\n80d7ace:      \tjmp\t0x80d7ae1 <X_ZONE::Create(unsigned short)+0x171>\n80d7ad0:      \tadd\tesi, 0x1\n80d7ad3:      \tadd\tebx, 0xbc0\n80d7ad9:      \tcmp\tesi, 0x7d0\n80d7adf:      \tje\t0x80d7b08 <X_ZONE::Create(unsigned short)+0x198>\n80d7ae1:      \tcmp\tbyte ptr [ebx + 0x8756280], 0x0\n80d7ae8:      \tje\t0x80d7ad0 <X_ZONE::Create(unsigned short)+0x160>\n80d7aea:      \tmovzx\teax, word ptr [ebx + 0x8756292]\n80d7af1:      \tcmp\tax, word ptr [edi + 0x25b110]\n80d7af8:      \tjne\t0x80d7ad0 <X_ZONE::Create(unsigned short)+0x160>\n80d7afa:      \tmov\tdword ptr [esp + 0x4], esi\n80d7afe:      \tmov\tdword ptr [esp], edi\n80d7b01:      \tcall\t0x80d51d0 <X_ZONE::MakeMyNpc(unsigned short)>\n80d7b06:      \tjmp\t0x80d7ad0 <X_ZONE::Create(unsigned short)+0x160>"
    },
    {
      "source": "server",
      "label": "GetBlock",
      "address": 135001904,
      "hex": "5589e58b4d0c8b55108b451481f9ff000000772d85d2782981faff0000007f218d04408d14528d14908d0449c1e00a8d5402100355085d0fb6020a42010fb6c0c35db801000000c3",
      "sha256": "586f951322b2f6e370429c8938502f0570d95444259e785d1d133fb5aae98c9e",
      "assembly": "080bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>:\n80bf730:      \tpush\tebp\n80bf731:      \tmov\tebp, esp\n80bf733:      \tmov\tecx, dword ptr [ebp + 0xc]\n80bf736:      \tmov\tedx, dword ptr [ebp + 0x10]\n80bf739:      \tmov\teax, dword ptr [ebp + 0x14]\n80bf73c:      \tcmp\tecx, 0xff\n80bf742:      \tja\t0x80bf771 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)+0x41>\n80bf744:      \ttest\tedx, edx\n80bf746:      \tjs\t0x80bf771 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)+0x41>\n80bf748:      \tcmp\tedx, 0xff\n80bf74e:      \tjg\t0x80bf771 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)+0x41>\n80bf750:      \tlea\teax, [eax + 2*eax]\n80bf753:      \tlea\tedx, [edx + 2*edx]\n80bf756:      \tlea\tedx, [eax + 4*edx]\n80bf759:      \tlea\teax, [ecx + 2*ecx]\n80bf75c:      \tshl\teax, 0xa\n80bf75f:      \tlea\tedx, [edx + eax + 0x10]\n80bf763:      \tadd\tedx, dword ptr [ebp + 0x8]\n80bf766:      \tpop\tebp\n80bf767:      \tmovzx\teax, byte ptr [edx]\n80bf76a:      \tor\tal, byte ptr [edx + 0x1]\n80bf76d:      \tmovzx\teax, al\n80bf770:      \tret\n80bf771:      \tpop\tebp\n80bf772:      \tmov\teax, 0x1\n80bf777:      \tret"
    },
    {
      "source": "server",
      "label": "OnBlock",
      "address": 135001984,
      "hex": "5589e583ec0c0fb64d14891c240fb65d10897424040fb6750c897c24088b7d08f6c10174118d04768d145bc1e00a8d54901080041701f6c10274118d04768d145bc1e00a8d5490138004170183e10474118d04768d145bc1e00a8d549016800417018b1c248b7424048b7c240889ec5dc3908db4",
      "sha256": "a8ceefab445b17794e9a38b41af49920c787fecf8511263a683c9c139dd73c87",
      "assembly": "080bf780 <XMAP::OnBlock(unsigned char, unsigned char, unsigned char)>:\n80bf780:      \tpush\tebp\n80bf781:      \tmov\tebp, esp\n80bf783:      \tsub\tesp, 0xc\n80bf786:      \tmovzx\tecx, byte ptr [ebp + 0x14]\n80bf78a:      \tmov\tdword ptr [esp], ebx\n80bf78d:      \tmovzx\tebx, byte ptr [ebp + 0x10]\n80bf791:      \tmov\tdword ptr [esp + 0x4], esi\n80bf795:      \tmovzx\tesi, byte ptr [ebp + 0xc]\n80bf799:      \tmov\tdword ptr [esp + 0x8], edi\n80bf79d:      \tmov\tedi, dword ptr [ebp + 0x8]\n80bf7a0:      \ttest\tcl, 0x1\n80bf7a3:      \tje\t0x80bf7b6 <XMAP::OnBlock(unsigned char, unsigned char, unsigned char)+0x36>\n80bf7a5:      \tlea\teax, [esi + 2*esi]\n80bf7a8:      \tlea\tedx, [ebx + 2*ebx]\n80bf7ab:      \tshl\teax, 0xa\n80bf7ae:      \tlea\tedx, [eax + 4*edx + 0x10]\n80bf7b2:      \tadd\tbyte ptr [edi + edx], 0x1\n80bf7b6:      \ttest\tcl, 0x2\n80bf7b9:      \tje\t0x80bf7cc <XMAP::OnBlock(unsigned char, unsigned char, unsigned char)+0x4c>\n80bf7bb:      \tlea\teax, [esi + 2*esi]\n80bf7be:      \tlea\tedx, [ebx + 2*ebx]\n80bf7c1:      \tshl\teax, 0xa\n80bf7c4:      \tlea\tedx, [eax + 4*edx + 0x13]\n80bf7c8:      \tadd\tbyte ptr [edi + edx], 0x1\n80bf7cc:      \tand\tecx, 0x4\n80bf7cf:      \tje\t0x80bf7e2 <XMAP::OnBlock(unsigned char, unsigned char, unsigned char)+0x62>\n80bf7d1:      \tlea\teax, [esi + 2*esi]\n80bf7d4:      \tlea\tedx, [ebx + 2*ebx]\n80bf7d7:      \tshl\teax, 0xa\n80bf7da:      \tlea\tedx, [eax + 4*edx + 0x16]\n80bf7de:      \tadd\tbyte ptr [edi + edx], 0x1\n80bf7e2:      \tmov\tebx, dword ptr [esp]\n80bf7e5:      \tmov\tesi, dword ptr [esp + 0x4]\n80bf7e9:      \tmov\tedi, dword ptr [esp + 0x8]\n80bf7ed:      \tmov\tesp, ebp\n80bf7ef:      \tpop\tebp\n80bf7f0:      \tret\n80bf7f1:      \tnop\n80bf7f2:      \tlea\tesi, [esi + eiz]"
    },
    {
      "source": "server",
      "label": "Hero Move",
      "address": 134881120,
      "hex": "5589e583ec48895df48b5d088975f80fb6750c897dfc0fb67d1089f038431e743280bbd4ae010000743b89f089fa8883dcae0100b801000000c683d5ae0100018893ddae01008b5df48b75f88b7dfc89ec5dc331c089fa38531f74ea80bbd4ae01000075c589f089fa8883daae01000fb6431e8893dbae0100c683e0ae0100008b15f4051009c683d4ae010001c683d5ae0100008993e8ae01008845ec0fb6431f8955f0c70424c00925088845ed89f08845ee89f88845efe873a70200c744240475000000c70424c0092508e89fa702008d45ec89442404c744240808000000c70424c0092508e864b30200c7442404c00925088b83d0ae01000fb74002890424e85a270400a1f405100989fa894424200fb6c289f28944241c0fb6c2894424180fb6431f894424140fb6431e894424100fb683d9ae01008944240c8b83d0ae01000fb74002c744240403000000c70424c009250889442408e822c502008b93d0ae0100c744241802000000c7442414020000000fb74202894424100fb683e4ae01008944240c0fb683e3ae0100c7442404c0092508894424088b826cda0100890424e8a8e20200b801000000e994feffff",
      "sha256": "575da1701ab7a730c22f829420f442d206aea287ed7bd6123c9169a5c4308b4b",
      "assembly": "080a1f60 <XHERO::Move(unsigned char, unsigned char)>:\n80a1f60:      \tpush\tebp\n80a1f61:      \tmov\tebp, esp\n80a1f63:      \tsub\tesp, 0x48\n80a1f66:      \tmov\tdword ptr [ebp - 0xc], ebx\n80a1f69:      \tmov\tebx, dword ptr [ebp + 0x8]\n80a1f6c:      \tmov\tdword ptr [ebp - 0x8], esi\n80a1f6f:      \tmovzx\tesi, byte ptr [ebp + 0xc]\n80a1f73:      \tmov\tdword ptr [ebp - 0x4], edi\n80a1f76:      \tmovzx\tedi, byte ptr [ebp + 0x10]\n80a1f7a:      \tmov\teax, esi\n80a1f7c:      \tcmp\tbyte ptr [ebx + 0x1e], al\n80a1f7f:      \tje\t0x80a1fb3 <XHERO::Move(unsigned char, unsigned char)+0x53>\n80a1f81:      \tcmp\tbyte ptr [ebx + 0x1aed4], 0x0\n80a1f88:      \tje\t0x80a1fc5 <XHERO::Move(unsigned char, unsigned char)+0x65>\n80a1f8a:      \tmov\teax, esi\n80a1f8c:      \tmov\tedx, edi\n80a1f8e:      \tmov\tbyte ptr [ebx + 0x1aedc], al\n80a1f94:      \tmov\teax, 0x1\n80a1f99:      \tmov\tbyte ptr [ebx + 0x1aed5], 0x1\n80a1fa0:      \tmov\tbyte ptr [ebx + 0x1aedd], dl\n80a1fa6:      \tmov\tebx, dword ptr [ebp - 0xc]\n80a1fa9:      \tmov\tesi, dword ptr [ebp - 0x8]\n80a1fac:      \tmov\tedi, dword ptr [ebp - 0x4]\n80a1faf:      \tmov\tesp, ebp\n80a1fb1:      \tpop\tebp\n80a1fb2:      \tret\n80a1fb3:      \txor\teax, eax\n80a1fb5:      \tmov\tedx, edi\n80a1fb7:      \tcmp\tbyte ptr [ebx + 0x1f], dl\n80a1fba:      \tje\t0x80a1fa6 <XHERO::Move(unsigned char, unsigned char)+0x46>\n80a1fbc:      \tcmp\tbyte ptr [ebx + 0x1aed4], 0x0\n80a1fc3:      \tjne\t0x80a1f8a <XHERO::Move(unsigned char, unsigned char)+0x2a>\n80a1fc5:      \tmov\teax, esi\n80a1fc7:      \tmov\tedx, edi\n80a1fc9:      \tmov\tbyte ptr [ebx + 0x1aeda], al\n80a1fcf:      \tmovzx\teax, byte ptr [ebx + 0x1e]\n80a1fd3:      \tmov\tbyte ptr [ebx + 0x1aedb], dl\n80a1fd9:      \tmov\tbyte ptr [ebx + 0x1aee0], 0x0\n80a1fe0:      \tmov\tedx, dword ptr [0x91005f4]\n80a1fe6:      \tmov\tbyte ptr [ebx + 0x1aed4], 0x1\n80a1fed:      \tmov\tbyte ptr [ebx + 0x1aed5], 0x0\n80a1ff4:      \tmov\tdword ptr [ebx + 0x1aee8], edx\n80a1ffa:      \tmov\tbyte ptr [ebp - 0x14], al\n80a1ffd:      \tmovzx\teax, byte ptr [ebx + 0x1f]\n80a2001:      \tmov\tdword ptr [ebp - 0x10], edx\n80a2004:      \tmov\tdword ptr [esp], 0x82509c0\n80a200b:      \tmov\tbyte ptr [ebp - 0x13], al\n80a200e:      \tmov\teax, esi\n80a2010:      \tmov\tbyte ptr [ebp - 0x12], al\n80a2013:      \tmov\teax, edi\n80a2015:      \tmov\tbyte ptr [ebp - 0x11], al\n80a2018:      \tcall\t0x80cc790 <XPACKET::Clean()>\n80a201d:      \tmov\tdword ptr [esp + 0x4], 0x75\n80a2025:      \tmov\tdword ptr [esp], 0x82509c0\n80a202c:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>\n80a2031:      \tlea\teax, [ebp - 0x14]\n80a2034:      \tmov\tdword ptr [esp + 0x4], eax\n80a2038:      \tmov\tdword ptr [esp + 0x8], 0x8\n80a2040:      \tmov\tdword ptr [esp], 0x82509c0\n80a2047:      \tcall\t0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>\n80a204c:      \tmov\tdword ptr [esp + 0x4], 0x82509c0\n80a2054:      \tmov\teax, dword ptr [ebx + 0x1aed0]\n80a205a:      \tmovzx\teax, word ptr [eax + 0x2]\n80a205e:      \tmov\tdword ptr [esp], eax\n80a2061:      \tcall\t0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>\n80a2066:      \tmov\teax, dword ptr [0x91005f4]\n80a206b:      \tmov\tedx, edi\n80a206d:      \tmov\tdword ptr [esp + 0x20], eax\n80a2071:      \tmovzx\teax, dl\n80a2074:      \tmov\tedx, esi\n80a2076:      \tmov\tdword ptr [esp + 0x1c], eax\n80a207a:      \tmovzx\teax, dl\n80a207d:      \tmov\tdword ptr [esp + 0x18], eax\n80a2081:      \tmovzx\teax, byte ptr [ebx + 0x1f]\n80a2085:      \tmov\tdword ptr [esp + 0x14], eax\n80a2089:      \tmovzx\teax, byte ptr [ebx + 0x1e]\n80a208d:      \tmov\tdword ptr [esp + 0x10], eax\n80a2091:      \tmovzx\teax, byte ptr [ebx + 0x1aed9]\n80a2098:      \tmov\tdword ptr [esp + 0xc], eax\n80a209c:      \tmov\teax, dword ptr [ebx + 0x1aed0]\n80a20a2:      \tmovzx\teax, word ptr [eax + 0x2]\n80a20a6:      \tmov\tdword ptr [esp + 0x4], 0x3\n80a20ae:      \tmov\tdword ptr [esp], 0x82509c0\n80a20b5:      \tmov\tdword ptr [esp + 0x8], eax\n80a20b9:      \tcall\t0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>\n80a20be:      \tmov\tedx, dword ptr [ebx + 0x1aed0]\n80a20c4:      \tmov\tdword ptr [esp + 0x18], 0x2\n80a20cc:      \tmov\tdword ptr [esp + 0x14], 0x2\n80a20d4:      \tmovzx\teax, word ptr [edx + 0x2]\n80a20d8:      \tmov\tdword ptr [esp + 0x10], eax\n80a20dc:      \tmovzx\teax, byte ptr [ebx + 0x1aee4]\n80a20e3:      \tmov\tdword ptr [esp + 0xc], eax\n80a20e7:      \tmovzx\teax, byte ptr [ebx + 0x1aee3]\n80a20ee:      \tmov\tdword ptr [esp + 0x4], 0x82509c0\n80a20f6:      \tmov\tdword ptr [esp + 0x8], eax\n80a20fa:      \tmov\teax, dword ptr [edx + 0x1da6c]\n80a2100:      \tmov\tdword ptr [esp], eax\n80a2103:      \tcall\t0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>\n80a2108:      \tmov\teax, 0x1\n80a210d:      \tjmp\t0x80a1fa6 <XHERO::Move(unsigned char, unsigned char)+0x46>"
    },
    {
      "source": "server",
      "label": "Hero Stop",
      "address": 134881568,
      "hex": "5589e55383ec348b5d0880bbd4ae0100000f846e0100000fb783daae0100663b431e0f84100100000fb6531e8b0df4051009898be8ae01008855f40fb6431f8855f6894df88845f58845f7c70424c0092508e819a60200c744240475000000c70424c0092508e845a602008d45f489442404c744240808000000c70424c0092508e80ab20200c7442404c00925088b83d0ae01000fb74002890424e8002604000fb6531f0fb64b1ea1f40510098954241c8954241489442420894c2418894c24100fb683d9ae01008944240c8b83d0ae01000fb74002c744240403000000c70424c009250889442408e8d2c302008b93d0ae0100c744241802000000c7442414020000000fb74202894424100fb683e4ae01008944240c0fb683e3ae0100c7442404c0092508894424088b826cda0100890424e858e102000fb6431fc683e1ae010000c683e2ae010000c683e0ae010000c683d4ae010000c683d5ae010000894424080fb6431e894424048b83d0ae01008b806cda0100890424e8f1d701006683f8647f0b83c4345b5dc3",
      "sha256": "9c5f7a3c0376d73f45d0501b5649aaaafc9bebd7a621f57001f6407a3cee645e",
      "assembly": "080a2120 <XHERO::Stop()>:\n80a2120:      \tpush\tebp\n80a2121:      \tmov\tebp, esp\n80a2123:      \tpush\tebx\n80a2124:      \tsub\tesp, 0x34\n80a2127:      \tmov\tebx, dword ptr [ebp + 0x8]\n80a212a:      \tcmp\tbyte ptr [ebx + 0x1aed4], 0x0\n80a2131:      \tje\t0x80a22a5 <XHERO::Stop()+0x185>\n80a2137:      \tmovzx\teax, word ptr [ebx + 0x1aeda]\n80a213e:      \tcmp\tax, word ptr [ebx + 0x1e]\n80a2142:      \tje\t0x80a2258 <XHERO::Stop()+0x138>\n80a2148:      \tmovzx\tedx, byte ptr [ebx + 0x1e]\n80a214c:      \tmov\tecx, dword ptr [0x91005f4]\n80a2152:      \tmov\tdword ptr [ebx + 0x1aee8], ecx\n80a2158:      \tmov\tbyte ptr [ebp - 0xc], dl\n80a215b:      \tmovzx\teax, byte ptr [ebx + 0x1f]\n80a215f:      \tmov\tbyte ptr [ebp - 0xa], dl\n80a2162:      \tmov\tdword ptr [ebp - 0x8], ecx\n80a2165:      \tmov\tbyte ptr [ebp - 0xb], al\n80a2168:      \tmov\tbyte ptr [ebp - 0x9], al\n80a216b:      \tmov\tdword ptr [esp], 0x82509c0\n80a2172:      \tcall\t0x80cc790 <XPACKET::Clean()>\n80a2177:      \tmov\tdword ptr [esp + 0x4], 0x75\n80a217f:      \tmov\tdword ptr [esp], 0x82509c0\n80a2186:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>\n80a218b:      \tlea\teax, [ebp - 0xc]\n80a218e:      \tmov\tdword ptr [esp + 0x4], eax\n80a2192:      \tmov\tdword ptr [esp + 0x8], 0x8\n80a219a:      \tmov\tdword ptr [esp], 0x82509c0\n80a21a1:      \tcall\t0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>\n80a21a6:      \tmov\tdword ptr [esp + 0x4], 0x82509c0\n80a21ae:      \tmov\teax, dword ptr [ebx + 0x1aed0]\n80a21b4:      \tmovzx\teax, word ptr [eax + 0x2]\n80a21b8:      \tmov\tdword ptr [esp], eax\n80a21bb:      \tcall\t0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>\n80a21c0:      \tmovzx\tedx, byte ptr [ebx + 0x1f]\n80a21c4:      \tmovzx\tecx, byte ptr [ebx + 0x1e]\n80a21c8:      \tmov\teax, dword ptr [0x91005f4]\n80a21cd:      \tmov\tdword ptr [esp + 0x1c], edx\n80a21d1:      \tmov\tdword ptr [esp + 0x14], edx\n80a21d5:      \tmov\tdword ptr [esp + 0x20], eax\n80a21d9:      \tmov\tdword ptr [esp + 0x18], ecx\n80a21dd:      \tmov\tdword ptr [esp + 0x10], ecx\n80a21e1:      \tmovzx\teax, byte ptr [ebx + 0x1aed9]\n80a21e8:      \tmov\tdword ptr [esp + 0xc], eax\n80a21ec:      \tmov\teax, dword ptr [ebx + 0x1aed0]\n80a21f2:      \tmovzx\teax, word ptr [eax + 0x2]\n80a21f6:      \tmov\tdword ptr [esp + 0x4], 0x3\n80a21fe:      \tmov\tdword ptr [esp], 0x82509c0\n80a2205:      \tmov\tdword ptr [esp + 0x8], eax\n80a2209:      \tcall\t0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>\n80a220e:      \tmov\tedx, dword ptr [ebx + 0x1aed0]\n80a2214:      \tmov\tdword ptr [esp + 0x18], 0x2\n80a221c:      \tmov\tdword ptr [esp + 0x14], 0x2\n80a2224:      \tmovzx\teax, word ptr [edx + 0x2]\n80a2228:      \tmov\tdword ptr [esp + 0x10], eax\n80a222c:      \tmovzx\teax, byte ptr [ebx + 0x1aee4]\n80a2233:      \tmov\tdword ptr [esp + 0xc], eax\n80a2237:      \tmovzx\teax, byte ptr [ebx + 0x1aee3]\n80a223e:      \tmov\tdword ptr [esp + 0x4], 0x82509c0\n80a2246:      \tmov\tdword ptr [esp + 0x8], eax\n80a224a:      \tmov\teax, dword ptr [edx + 0x1da6c]\n80a2250:      \tmov\tdword ptr [esp], eax\n80a2253:      \tcall\t0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>\n80a2258:      \tmovzx\teax, byte ptr [ebx + 0x1f]\n80a225c:      \tmov\tbyte ptr [ebx + 0x1aee1], 0x0\n80a2263:      \tmov\tbyte ptr [ebx + 0x1aee2], 0x0\n80a226a:      \tmov\tbyte ptr [ebx + 0x1aee0], 0x0\n80a2271:      \tmov\tbyte ptr [ebx + 0x1aed4], 0x0\n80a2278:      \tmov\tbyte ptr [ebx + 0x1aed5], 0x0\n80a227f:      \tmov\tdword ptr [esp + 0x8], eax\n80a2283:      \tmovzx\teax, byte ptr [ebx + 0x1e]\n80a2287:      \tmov\tdword ptr [esp + 0x4], eax\n80a228b:      \tmov\teax, dword ptr [ebx + 0x1aed0]\n80a2291:      \tmov\teax, dword ptr [eax + 0x1da6c]\n80a2297:      \tmov\tdword ptr [esp], eax\n80a229a:      \tcall\t0x80bfa90 <XMAP::GetAttr(int, int)>\n80a229f:      \tcmp\tax, 0x64\n80a22a3:      \tjg\t0x80a22b0 <XHERO::Stop()+0x190>\n80a22a5:      \tadd\tesp, 0x34\n80a22a8:      \tpop\tebx\n80a22a9:      \tpop\tebp\n80a22aa:      \tret"
    },
    {
      "source": "server",
      "label": "Hero PathFinder",
      "address": 134883280,
      "hex": "5589e557565383ec7c8b450880b8d4ae0100000f849702000080b8e2ae0100000f858a02000089c20fb780daae0100663b421e0f84920200008b4d088b45080fb689daae0100894d900fb6781e0fb6b0dbae01000fb6581f894c2408893c248974240c895c2404e8a4e6feff0fb7c089459483e8017e2089f229da89d0c1f81f31c229c28b459029f889c1c1f91f31c829c801c2015594c745a000000000eb318b559829da89d0c1f81f31c229c28b459c29f089c1c1f91f31c829c88b4da001c28345a00101fa837da0088954cdb0747f8d55ec8d4df089542408894c24048b45a0890424e866e7feff8b55080fb68adaae01000fb6721e0fb65a1f0375f0894d9c0fb682dbae0100035dec8975f0895dec8945988944240c894c2408895c2404893424e8e7e5feff8b55a08954d5ac0fb7f883ff010f8f64ffffff8345a001837da008897cd5b075878db6000000008d55ac31f6c744240807000000c744240400000000891424e803e6feff8b45ac8b4d088881d8ae0100eb79908d7426008d55f08d45ec89542404894424088b44f5ac890424e8b6e6feff8b4d080fb6511e0fb6411f0345ec0355f08945ec8955f0c744240c0000000089442408895424048b81d0ae01008b806cda0100890424e88bcd010084c0750d8b45943b44f5b00f8f910000008d5e0183fb070f8fc600000089de83fe067f878d5e018b44f5b03b44ddb00f8576fffffff644f5ac010f856bffffff8d55f08d45ec89542404894424088b44ddac890424e821e6feff8b4d080fb6511e0fb6411f0345ec0355f08945ec8955f0c744240c0000000089442408895424048b81d0ae01008b806cda0100890424e8f6cc010084c00f8477ffffffe909ffffff8b54f5ac83fa026690745983fa0674548b4508c680e1ae0100208b45f08b4d088881deae01008b45ec8891d8ae01008881dfae01008d74260083c47c5b5e5f5dc38b4508890424e88df6ffff83c47c5b5e5f5dc3891424e87df6ffff83c47c5b5e5f5dc38b4d08c681e1ae010040ebaa",
      "sha256": "41aa4fd9aad50840c53653c98619fcb803ee10c072755d56620b3c67cb9e2834",
      "assembly": "080a27d0 <XHERO::ComPathFinder()>:\n80a27d0:      \tpush\tebp\n80a27d1:      \tmov\tebp, esp\n80a27d3:      \tpush\tedi\n80a27d4:      \tpush\tesi\n80a27d5:      \tpush\tebx\n80a27d6:      \tsub\tesp, 0x7c\n80a27d9:      \tmov\teax, dword ptr [ebp + 0x8]\n80a27dc:      \tcmp\tbyte ptr [eax + 0x1aed4], 0x0\n80a27e3:      \tje\t0x80a2a80 <XHERO::ComPathFinder()+0x2b0>\n80a27e9:      \tcmp\tbyte ptr [eax + 0x1aee2], 0x0\n80a27f0:      \tjne\t0x80a2a80 <XHERO::ComPathFinder()+0x2b0>\n80a27f6:      \tmov\tedx, eax\n80a27f8:      \tmovzx\teax, word ptr [eax + 0x1aeda]\n80a27ff:      \tcmp\tax, word ptr [edx + 0x1e]\n80a2803:      \tje\t0x80a2a9b <XHERO::ComPathFinder()+0x2cb>\n80a2809:      \tmov\tecx, dword ptr [ebp + 0x8]\n80a280c:      \tmov\teax, dword ptr [ebp + 0x8]\n80a280f:      \tmovzx\tecx, byte ptr [ecx + 0x1aeda]\n80a2816:      \tmov\tdword ptr [ebp - 0x70], ecx\n80a2819:      \tmovzx\tedi, byte ptr [eax + 0x1e]\n80a281d:      \tmovzx\tesi, byte ptr [eax + 0x1aedb]\n80a2824:      \tmovzx\tebx, byte ptr [eax + 0x1f]\n80a2828:      \tmov\tdword ptr [esp + 0x8], ecx\n80a282c:      \tmov\tdword ptr [esp], edi\n80a282f:      \tmov\tdword ptr [esp + 0xc], esi\n80a2833:      \tmov\tdword ptr [esp + 0x4], ebx\n80a2837:      \tcall\t0x8090ee0 <xGetTileDistance(int, int, int, int)>\n80a283c:      \tmovzx\teax, ax\n80a283f:      \tmov\tdword ptr [ebp - 0x6c], eax\n80a2842:      \tsub\teax, 0x1\n80a2845:      \tjle\t0x80a2867 <XHERO::ComPathFinder()+0x97>\n80a2847:      \tmov\tedx, esi\n80a2849:      \tsub\tedx, ebx\n80a284b:      \tmov\teax, edx\n80a284d:      \tsar\teax, 0x1f\n80a2850:      \txor\tedx, eax\n80a2852:      \tsub\tedx, eax\n80a2854:      \tmov\teax, dword ptr [ebp - 0x70]\n80a2857:      \tsub\teax, edi\n80a2859:      \tmov\tecx, eax\n80a285b:      \tsar\tecx, 0x1f\n80a285e:      \txor\teax, ecx\n80a2860:      \tsub\teax, ecx\n80a2862:      \tadd\tedx, eax\n80a2864:      \tadd\tdword ptr [ebp - 0x6c], edx\n80a2867:      \tmov\tdword ptr [ebp - 0x60], 0x0\n80a286e:      \tjmp\t0x80a28a1 <XHERO::ComPathFinder()+0xd1>\n80a2870:      \tmov\tedx, dword ptr [ebp - 0x68]\n80a2873:      \tsub\tedx, ebx\n80a2875:      \tmov\teax, edx\n80a2877:      \tsar\teax, 0x1f\n80a287a:      \txor\tedx, eax\n80a287c:      \tsub\tedx, eax\n80a287e:      \tmov\teax, dword ptr [ebp - 0x64]\n80a2881:      \tsub\teax, esi\n80a2883:      \tmov\tecx, eax\n80a2885:      \tsar\tecx, 0x1f\n80a2888:      \txor\teax, ecx\n80a288a:      \tsub\teax, ecx\n80a288c:      \tmov\tecx, dword ptr [ebp - 0x60]\n80a288f:      \tadd\tedx, eax\n80a2891:      \tadd\tdword ptr [ebp - 0x60], 0x1\n80a2895:      \tadd\tedx, edi\n80a2897:      \tcmp\tdword ptr [ebp - 0x60], 0x8\n80a289b:      \tmov\tdword ptr [ebp + 8*ecx - 0x50], edx\n80a289f:      \tje\t0x80a2920 <XHERO::ComPathFinder()+0x150>\n80a28a1:      \tlea\tedx, [ebp - 0x14]\n80a28a4:      \tlea\tecx, [ebp - 0x10]\n80a28a7:      \tmov\tdword ptr [esp + 0x8], edx\n80a28ab:      \tmov\tdword ptr [esp + 0x4], ecx\n80a28af:      \tmov\teax, dword ptr [ebp - 0x60]\n80a28b2:      \tmov\tdword ptr [esp], eax\n80a28b5:      \tcall\t0x8091020 <xReturnXYAtDirection(int, int*, int*)>\n80a28ba:      \tmov\tedx, dword ptr [ebp + 0x8]\n80a28bd:      \tmovzx\tecx, byte ptr [edx + 0x1aeda]\n80a28c4:      \tmovzx\tesi, byte ptr [edx + 0x1e]\n80a28c8:      \tmovzx\tebx, byte ptr [edx + 0x1f]\n80a28cc:      \tadd\tesi, dword ptr [ebp - 0x10]\n80a28cf:      \tmov\tdword ptr [ebp - 0x64], ecx\n80a28d2:      \tmovzx\teax, byte ptr [edx + 0x1aedb]\n80a28d9:      \tadd\tebx, dword ptr [ebp - 0x14]\n80a28dc:      \tmov\tdword ptr [ebp - 0x10], esi\n80a28df:      \tmov\tdword ptr [ebp - 0x14], ebx\n80a28e2:      \tmov\tdword ptr [ebp - 0x68], eax\n80a28e5:      \tmov\tdword ptr [esp + 0xc], eax\n80a28e9:      \tmov\tdword ptr [esp + 0x8], ecx\n80a28ed:      \tmov\tdword ptr [esp + 0x4], ebx\n80a28f1:      \tmov\tdword ptr [esp], esi\n80a28f4:      \tcall\t0x8090ee0 <xGetTileDistance(int, int, int, int)>\n80a28f9:      \tmov\tedx, dword ptr [ebp - 0x60]\n80a28fc:      \tmov\tdword ptr [ebp + 8*edx - 0x54], edx\n80a2900:      \tmovzx\tedi, ax\n80a2903:      \tcmp\tedi, 0x1\n80a2906:      \tjg\t0x80a2870 <XHERO::ComPathFinder()+0xa0>\n80a290c:      \tadd\tdword ptr [ebp - 0x60], 0x1\n80a2910:      \tcmp\tdword ptr [ebp - 0x60], 0x8\n80a2914:      \tmov\tdword ptr [ebp + 8*edx - 0x50], edi\n80a2918:      \tjne\t0x80a28a1 <XHERO::ComPathFinder()+0xd1>\n80a291a:      \tlea\tesi, [esi]\n80a2920:      \tlea\tedx, [ebp - 0x54]\n80a2923:      \txor\tesi, esi\n80a2925:      \tmov\tdword ptr [esp + 0x8], 0x7\n80a292d:      \tmov\tdword ptr [esp + 0x4], 0x0\n80a2935:      \tmov\tdword ptr [esp], edx\n80a2938:      \tcall\t0x8090f40 <xSortData(XSORTDATA*, int, int)>\n80a293d:      \tmov\teax, dword ptr [ebp - 0x54]\n80a2940:      \tmov\tecx, dword ptr [ebp + 0x8]\n80a2943:      \tmov\tbyte ptr [ecx + 0x1aed8], al\n80a2949:      \tjmp\t0x80a29c4 <XHERO::ComPathFinder()+0x1f4>\n80a294b:      \tnop\n80a294c:      \tlea\tesi, [esi + eiz]\n80a2950:      \tlea\tedx, [ebp - 0x10]\n80a2953:      \tlea\teax, [ebp - 0x14]\n80a2956:      \tmov\tdword ptr [esp + 0x4], edx\n80a295a:      \tmov\tdword ptr [esp + 0x8], eax\n80a295e:      \tmov\teax, dword ptr [ebp + 8*esi - 0x54]\n80a2962:      \tmov\tdword ptr [esp], eax\n80a2965:      \tcall\t0x8091020 <xReturnXYAtDirection(int, int*, int*)>\n80a296a:      \tmov\tecx, dword ptr [ebp + 0x8]\n80a296d:      \tmovzx\tedx, byte ptr [ecx + 0x1e]\n80a2971:      \tmovzx\teax, byte ptr [ecx + 0x1f]\n80a2975:      \tadd\teax, dword ptr [ebp - 0x14]\n80a2978:      \tadd\tedx, dword ptr [ebp - 0x10]\n80a297b:      \tmov\tdword ptr [ebp - 0x14], eax\n80a297e:      \tmov\tdword ptr [ebp - 0x10], edx\n80a2981:      \tmov\tdword ptr [esp + 0xc], 0x0\n80a2989:      \tmov\tdword ptr [esp + 0x8], eax\n80a298d:      \tmov\tdword ptr [esp + 0x4], edx\n80a2991:      \tmov\teax, dword ptr [ecx + 0x1aed0]\n80a2997:      \tmov\teax, dword ptr [eax + 0x1da6c]\n80a299d:      \tmov\tdword ptr [esp], eax\n80a29a0:      \tcall\t0x80bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>\n80a29a5:      \ttest\tal, al\n80a29a7:      \tjne\t0x80a29b6 <XHERO::ComPathFinder()+0x1e6>\n80a29a9:      \tmov\teax, dword ptr [ebp - 0x6c]\n80a29ac:      \tcmp\teax, dword ptr [ebp + 8*esi - 0x50]\n80a29b0:      \tjg\t0x80a2a47 <XHERO::ComPathFinder()+0x277>\n80a29b6:      \tlea\tebx, [esi + 0x1]\n80a29b9:      \tcmp\tebx, 0x7\n80a29bc:      \tjg\t0x80a2a88 <XHERO::ComPathFinder()+0x2b8>\n80a29c2:      \tmov\tesi, ebx\n80a29c4:      \tcmp\tesi, 0x6\n80a29c7:      \tjg\t0x80a2950 <XHERO::ComPathFinder()+0x180>\n80a29c9:      \tlea\tebx, [esi + 0x1]\n80a29cc:      \tmov\teax, dword ptr [ebp + 8*esi - 0x50]\n80a29d0:      \tcmp\teax, dword ptr [ebp + 8*ebx - 0x50]\n80a29d4:      \tjne\t0x80a2950 <XHERO::ComPathFinder()+0x180>\n80a29da:      \ttest\tbyte ptr [ebp + 8*esi - 0x54], 0x1\n80a29df:      \tjne\t0x80a2950 <XHERO::ComPathFinder()+0x180>\n80a29e5:      \tlea\tedx, [ebp - 0x10]\n80a29e8:      \tlea\teax, [ebp - 0x14]\n80a29eb:      \tmov\tdword ptr [esp + 0x4], edx\n80a29ef:      \tmov\tdword ptr [esp + 0x8], eax\n80a29f3:      \tmov\teax, dword ptr [ebp + 8*ebx - 0x54]\n80a29f7:      \tmov\tdword ptr [esp], eax\n80a29fa:      \tcall\t0x8091020 <xReturnXYAtDirection(int, int*, int*)>\n80a29ff:      \tmov\tecx, dword ptr [ebp + 0x8]\n80a2a02:      \tmovzx\tedx, byte ptr [ecx + 0x1e]\n80a2a06:      \tmovzx\teax, byte ptr [ecx + 0x1f]\n80a2a0a:      \tadd\teax, dword ptr [ebp - 0x14]\n80a2a0d:      \tadd\tedx, dword ptr [ebp - 0x10]\n80a2a10:      \tmov\tdword ptr [ebp - 0x14], eax\n80a2a13:      \tmov\tdword ptr [ebp - 0x10], edx\n80a2a16:      \tmov\tdword ptr [esp + 0xc], 0x0\n80a2a1e:      \tmov\tdword ptr [esp + 0x8], eax\n80a2a22:      \tmov\tdword ptr [esp + 0x4], edx\n80a2a26:      \tmov\teax, dword ptr [ecx + 0x1aed0]\n80a2a2c:      \tmov\teax, dword ptr [eax + 0x1da6c]\n80a2a32:      \tmov\tdword ptr [esp], eax\n80a2a35:      \tcall\t0x80bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>\n80a2a3a:      \ttest\tal, al\n80a2a3c:      \tje\t0x80a29b9 <XHERO::ComPathFinder()+0x1e9>\n80a2a42:      \tjmp\t0x80a2950 <XHERO::ComPathFinder()+0x180>\n80a2a47:      \tmov\tedx, dword ptr [ebp + 8*esi - 0x54]\n80a2a4b:      \tcmp\tedx, 0x2\n80a2a4e:      \tnop\n80a2a50:      \tje\t0x80a2aab <XHERO::ComPathFinder()+0x2db>\n80a2a52:      \tcmp\tedx, 0x6\n80a2a55:      \tje\t0x80a2aab <XHERO::ComPathFinder()+0x2db>\n80a2a57:      \tmov\teax, dword ptr [ebp + 0x8]\n80a2a5a:      \tmov\tbyte ptr [eax + 0x1aee1], 0x20\n80a2a61:      \tmov\teax, dword ptr [ebp - 0x10]\n80a2a64:      \tmov\tecx, dword ptr [ebp + 0x8]\n80a2a67:      \tmov\tbyte ptr [ecx + 0x1aede], al\n80a2a6d:      \tmov\teax, dword ptr [ebp - 0x14]\n80a2a70:      \tmov\tbyte ptr [ecx + 0x1aed8], dl\n80a2a76:      \tmov\tbyte ptr [ecx + 0x1aedf], al\n80a2a7c:      \tlea\tesi, [esi + eiz]\n80a2a80:      \tadd\tesp, 0x7c\n80a2a83:      \tpop\tebx\n80a2a84:      \tpop\tesi\n80a2a85:      \tpop\tedi\n80a2a86:      \tpop\tebp\n80a2a87:      \tret\n80a2a88:      \tmov\teax, dword ptr [ebp + 0x8]\n80a2a8b:      \tmov\tdword ptr [esp], eax\n80a2a8e:      \tcall\t0x80a2120 <XHERO::Stop()>\n80a2a93:      \tadd\tesp, 0x7c\n80a2a96:      \tpop\tebx\n80a2a97:      \tpop\tesi\n80a2a98:      \tpop\tedi\n80a2a99:      \tpop\tebp\n80a2a9a:      \tret\n80a2a9b:      \tmov\tdword ptr [esp], edx\n80a2a9e:      \tcall\t0x80a2120 <XHERO::Stop()>\n80a2aa3:      \tadd\tesp, 0x7c\n80a2aa6:      \tpop\tebx\n80a2aa7:      \tpop\tesi\n80a2aa8:      \tpop\tedi\n80a2aa9:      \tpop\tebp\n80a2aaa:      \tret\n80a2aab:      \tmov\tecx, dword ptr [ebp + 0x8]\n80a2aae:      \tmov\tbyte ptr [ecx + 0x1aee1], 0x40\n80a2ab5:      \tjmp\t0x80a2a61 <XHERO::ComPathFinder()+0x291>"
    },
    {
      "source": "client",
      "label": "NPC block",
      "address": 4318672,
      "hex": "83ec0853558be98a85b00000008a8db40000008ad084d2578ad97602feca84db7602fecb3cff7302fec080f9ff7302fec10fb6c00fb6fa3bf8894424107f340fb6d38954240c0fb6d9568d9b000000008b7424103bf37f158b4d206a075657e8ec020300463bf37eef8b442414473bf87ede5e5f5d5b83c408c3",
      "sha256": "44f9e81bb9de3f240d85437389bfea0516ceb992fa8fa87cb3672463d84426a4",
      "assembly": "0041e5d0 sub esp, 8\n0041e5d3 push ebx\n0041e5d4 push ebp\n0041e5d5 mov ebp, ecx\n0041e5d7 mov al, byte ptr [ebp + 0xb0]\n0041e5dd mov cl, byte ptr [ebp + 0xb4]\n0041e5e3 mov dl, al\n0041e5e5 test dl, dl\n0041e5e7 push edi\n0041e5e8 mov bl, cl\n0041e5ea jbe 0x41e5ee\n0041e5ec dec dl\n0041e5ee test bl, bl\n0041e5f0 jbe 0x41e5f4\n0041e5f2 dec bl\n0041e5f4 cmp al, 0xff\n0041e5f6 jae 0x41e5fa\n0041e5f8 inc al\n0041e5fa cmp cl, 0xff\n0041e5fd jae 0x41e601\n0041e5ff inc cl\n0041e601 movzx eax, al\n0041e604 movzx edi, dl\n0041e607 cmp edi, eax\n0041e609 mov dword ptr [esp + 0x10], eax\n0041e60d jg 0x41e643\n0041e60f movzx edx, bl\n0041e612 mov dword ptr [esp + 0xc], edx\n0041e616 movzx ebx, cl\n0041e619 push esi\n0041e61a lea ebx, [ebx]\n0041e620 mov esi, dword ptr [esp + 0x10]\n0041e624 cmp esi, ebx\n0041e626 jg 0x41e63d\n0041e628 mov ecx, dword ptr [ebp + 0x20]\n0041e62b push 7\n0041e62d push esi\n0041e62e push edi\n0041e62f call 0x44e920\n0041e634 inc esi\n0041e635 cmp esi, ebx\n0041e637 jle 0x41e628\n0041e639 mov eax, dword ptr [esp + 0x14]\n0041e63d inc edi\n0041e63e cmp edi, eax\n0041e640 jle 0x41e620\n0041e642 pop esi\n0041e643 pop edi\n0041e644 pop ebp\n0041e645 pop ebx\n0041e646 add esp, 8\n0041e649 ret"
    },
    {
      "source": "client",
      "label": "Map increment",
      "address": 4515312,
      "hex": "0fb644240ca8018a542408538a5c240856741c0fb6c3c1e0080fb6f203c68d0440fe84813d8000008d84813c8000000fb6442414a802741c0fb6c3c1e0080fb6f203c68d0440fe8481408000008d84813f8000000fb6442414a80474180fb6c3c1e0080fb6d203c28d04408d848142800000fe40015e5bc20c00",
      "sha256": "4042cbc31bf4b4954e0c69d5a1482c5cdccedb850abcb8d5a3e6e9ec263d7f5f",
      "assembly": "0044e5f0 movzx eax, byte ptr [esp + 0xc]\n0044e5f5 test al, 1\n0044e5f7 mov dl, byte ptr [esp + 8]\n0044e5fb push ebx\n0044e5fc mov bl, byte ptr [esp + 8]\n0044e600 push esi\n0044e601 je 0x44e61f\n0044e603 movzx eax, bl\n0044e606 shl eax, 8\n0044e609 movzx esi, dl\n0044e60c add eax, esi\n0044e60e lea eax, [eax + eax*2]\n0044e611 inc byte ptr [ecx + eax*4 + 0x803d]\n0044e618 lea eax, [ecx + eax*4 + 0x803c]\n0044e61f movzx eax, byte ptr [esp + 0x14]\n0044e624 test al, 2\n0044e626 je 0x44e644\n0044e628 movzx eax, bl\n0044e62b shl eax, 8\n0044e62e movzx esi, dl\n0044e631 add eax, esi\n0044e633 lea eax, [eax + eax*2]\n0044e636 inc byte ptr [ecx + eax*4 + 0x8040]\n0044e63d lea eax, [ecx + eax*4 + 0x803f]\n0044e644 movzx eax, byte ptr [esp + 0x14]\n0044e649 test al, 4\n0044e64b je 0x44e665\n0044e64d movzx eax, bl\n0044e650 shl eax, 8\n0044e653 movzx edx, dl\n0044e656 add eax, edx\n0044e658 lea eax, [eax + eax*2]\n0044e65b lea eax, [ecx + eax*4 + 0x8042]\n0044e662 inc byte ptr [eax + 1]\n0044e665 pop esi\n0044e666 pop ebx\n0044e667 ret 0xc"
    },
    {
      "source": "client",
      "label": "Map increment thunk",
      "address": 4516128,
      "hex": "e9cbfcffff",
      "sha256": "9e8d372603206354c7972e6e70aa9283e61687e21a8377ebd5dccfff49102788",
      "assembly": "0044e920 jmp 0x44e5f0"
    },
    {
      "source": "client",
      "label": "Map GetBlock",
      "address": 4516048,
      "hex": "8b44240485c07c3c3d000100007d358b54240885d27c2d81fa000100007d25c1e00803c28b54240c8d04828d0c418d8c083c80000033c08a410233d28a51010bc2c20c00b001c20c00",
      "sha256": "dea019755a29759770abe2b7b12ee8438c376c90b9d390bb87e7d02f5cc4ef21",
      "assembly": "0044e8d0 mov eax, dword ptr [esp + 4]\n0044e8d4 test eax, eax\n0044e8d6 jl 0x44e914\n0044e8d8 cmp eax, 0x100\n0044e8dd jge 0x44e914\n0044e8df mov edx, dword ptr [esp + 8]\n0044e8e3 test edx, edx\n0044e8e5 jl 0x44e914\n0044e8e7 cmp edx, 0x100\n0044e8ed jge 0x44e914\n0044e8ef shl eax, 8\n0044e8f2 add eax, edx\n0044e8f4 mov edx, dword ptr [esp + 0xc]\n0044e8f8 lea eax, [edx + eax*4]\n0044e8fb lea ecx, [ecx + eax*2]\n0044e8fe lea ecx, [eax + ecx + 0x803c]\n0044e905 xor eax, eax\n0044e907 mov al, byte ptr [ecx + 2]\n0044e90a xor edx, edx\n0044e90c mov dl, byte ptr [ecx + 1]\n0044e90f or eax, edx\n0044e911 ret 0xc\n0044e914 mov al, 1\n0044e916 ret 0xc"
    },
    {
      "source": "client",
      "label": "NPC receive branch",
      "address": 4267341,
      "hex": "3c050f851b0100006820010000e84d3d0e0083c4048944243485c0c78424f404000003000000740b8bc8e8e4ce00008bd8eb0233db0fb77c24280fb74c24248bc769c0c80400000fb790e07063008944242c8d0495c08753005068a8c68b006a05516a068bcbc7842408050000ffffffffe87df103008b136a008bcbff52288b4c241a8b5424198b036a0151528bcbff50048bcbe8eac700008bcee8d3f80300884424108b442410508bcbe863c800008b4424308b13508bcbff523469ffc80400008b74242c8d8424e00000002bc78db6a47063002da47063008a0e880c064684c975f68b7424286681fe7901750c668b4c242466890d08739f018d9424e0000000528d8b04010000e8a5edffff8b44242453506689b3e0000000e8e3b6010083c408",
      "sha256": "0fe6ef203246bc0f647adafd4227fd37beaaffb228d0e383a223f912078fd9b7",
      "assembly": "00411d4d cmp al, 5\n00411d4f jne 0x411e70\n00411d55 push 0x120\n00411d5a call 0x4f5aac\n00411d5f add esp, 4\n00411d62 mov dword ptr [esp + 0x34], eax\n00411d66 test eax, eax\n00411d68 mov dword ptr [esp + 0x4f4], 3\n00411d73 je 0x411d80\n00411d75 mov ecx, eax\n00411d77 call 0x41ec60\n00411d7c mov ebx, eax\n00411d7e jmp 0x411d82\n00411d80 xor ebx, ebx\n00411d82 movzx edi, word ptr [esp + 0x28]\n00411d87 movzx ecx, word ptr [esp + 0x24]\n00411d8c mov eax, edi\n00411d8e imul eax, eax, 0x4c8\n00411d94 movzx edx, word ptr [eax + 0x6370e0]\n00411d9b mov dword ptr [esp + 0x2c], eax\n00411d9f lea eax, [edx*4 + 0x5387c0]\n00411da6 push eax\n00411da7 push 0x8bc6a8\n00411dac push 5\n00411dae push ecx\n00411daf push 6\n00411db1 mov ecx, ebx\n00411db3 mov dword ptr [esp + 0x508], 0xffffffff\n00411dbe call 0x450f40\n00411dc3 mov edx, dword ptr [ebx]\n00411dc5 push 0\n00411dc7 mov ecx, ebx\n00411dc9 call dword ptr [edx + 0x28]\n00411dcc mov ecx, dword ptr [esp + 0x1a]\n00411dd0 mov edx, dword ptr [esp + 0x19]\n00411dd4 mov eax, dword ptr [ebx]\n00411dd6 push 1\n00411dd8 push ecx\n00411dd9 push edx\n00411dda mov ecx, ebx\n00411ddc call dword ptr [eax + 4]\n00411ddf mov ecx, ebx\n00411de1 call 0x41e5d0\n00411de6 mov ecx, esi\n00411de8 call 0x4516c0\n00411ded mov byte ptr [esp + 0x10], al\n00411df1 mov eax, dword ptr [esp + 0x10]\n00411df5 push eax\n00411df6 mov ecx, ebx\n00411df8 call 0x41e660\n00411dfd mov eax, dword ptr [esp + 0x30]\n00411e01 mov edx, dword ptr [ebx]\n00411e03 push eax\n00411e04 mov ecx, ebx\n00411e06 call dword ptr [edx + 0x34]\n00411e09 imul edi, edi, 0x4c8\n00411e0f mov esi, dword ptr [esp + 0x2c]\n00411e13 lea eax, [esp + 0xe0]\n00411e1a sub eax, edi\n00411e1c lea esi, [esi + 0x6370a4]\n00411e22 sub eax, 0x6370a4\n00411e27 mov cl, byte ptr [esi]\n00411e29 mov byte ptr [esi + eax], cl\n00411e2c inc esi\n00411e2d test cl, cl\n00411e2f jne 0x411e27\n00411e31 mov esi, dword ptr [esp + 0x28]\n00411e35 cmp si, 0x179\n00411e3a jne 0x411e48\n00411e3c mov cx, word ptr [esp + 0x24]\n00411e41 mov word ptr [0x19f7308], cx\n00411e48 lea edx, [esp + 0xe0]\n00411e4f push edx\n00411e50 lea ecx, [ebx + 0x104]\n00411e56 call 0x410c00\n00411e5b mov eax, dword ptr [esp + 0x24]\n00411e5f push ebx\n00411e60 push eax\n00411e61 mov word ptr [ebx + 0xe0], si\n00411e68 call 0x42d550\n00411e6d add esp, 8"
    },
    {
      "source": "client",
      "label": "NPC constructor",
      "address": 4320352,
      "hex": "6aff68486b510064a10000000050648925000000005153568bf189742408e80d1e030033db8d8eec000000895c2414c70620bc5100e866a302008b4c240c899e18010000c7861c0100000f000000889e08010000889e8800000066895e46885e58c64648068bc65e5b64890d0000000083c410c3",
      "sha256": "857535d5c3c52cbc7bb3c53f77213acec8fb549384814541fb3dad492306b1aa",
      "assembly": "0041ec60 push -1\n0041ec62 push 0x516b48\n0041ec67 mov eax, dword ptr fs:[0]\n0041ec6d push eax\n0041ec6e mov dword ptr fs:[0], esp\n0041ec75 push ecx\n0041ec76 push ebx\n0041ec77 push esi\n0041ec78 mov esi, ecx\n0041ec7a mov dword ptr [esp + 8], esi\n0041ec7e call 0x450a90\n0041ec83 xor ebx, ebx\n0041ec85 lea ecx, [esi + 0xec]\n0041ec8b mov dword ptr [esp + 0x14], ebx\n0041ec8f mov dword ptr [esi], 0x51bc20\n0041ec95 call 0x449000\n0041ec9a mov ecx, dword ptr [esp + 0xc]\n0041ec9e mov dword ptr [esi + 0x118], ebx\n0041eca4 mov dword ptr [esi + 0x11c], 0xf\n0041ecae mov byte ptr [esi + 0x108], bl\n0041ecb4 mov byte ptr [esi + 0x88], bl\n0041ecba mov word ptr [esi + 0x46], bx\n0041ecbe mov byte ptr [esi + 0x58], bl\n0041ecc1 mov byte ptr [esi + 0x48], 6\n0041ecc5 mov eax, esi\n0041ecc7 pop esi\n0041ecc8 pop ebx\n0041ecc9 mov dword ptr fs:[0], ecx\n0041ecd0 add esp, 0x10\n0041ecd3 ret"
    },
    {
      "source": "client",
      "label": "NPC position setter",
      "address": 4523024,
      "hex": "83ec08530fb65c241056570fb67c241c578bf18b4e20538d44241450e81fe0ffff8b08894e308b50048d4c240c895634e82b1500008b46308b4e348986a40000008bc78986bc0000008a44242084c08bd3c6868d00000001c6868c00000000898ea8000000899eb000000089beb40000008996b800000074448bcb898ec00000008b96b40000008996c40000008b86b00000008986c80000008b8eb4000000898ecc0000008b96b00000008996d00000008b86b40000008986d40000005f5e5b83c408c20c00",
      "sha256": "ac4ab194a89ef443a76b5ee353ebfdbeb1ca49698095e4883df5d05a1bc5551e",
      "assembly": "00450410 sub esp, 8\n00450413 push ebx\n00450414 movzx ebx, byte ptr [esp + 0x10]\n00450419 push esi\n0045041a push edi\n0045041b movzx edi, byte ptr [esp + 0x1c]\n00450420 push edi\n00450421 mov esi, ecx\n00450423 mov ecx, dword ptr [esi + 0x20]\n00450426 push ebx\n00450427 lea eax, [esp + 0x14]\n0045042b push eax\n0045042c call 0x44e450\n00450431 mov ecx, dword ptr [eax]\n00450433 mov dword ptr [esi + 0x30], ecx\n00450436 mov edx, dword ptr [eax + 4]\n00450439 lea ecx, [esp + 0xc]\n0045043d mov dword ptr [esi + 0x34], edx\n00450440 call 0x451970\n00450445 mov eax, dword ptr [esi + 0x30]\n00450448 mov ecx, dword ptr [esi + 0x34]\n0045044b mov dword ptr [esi + 0xa4], eax\n00450451 mov eax, edi\n00450453 mov dword ptr [esi + 0xbc], eax\n00450459 mov al, byte ptr [esp + 0x20]\n0045045d test al, al\n0045045f mov edx, ebx\n00450461 mov byte ptr [esi + 0x8d], 1\n00450468 mov byte ptr [esi + 0x8c], 0\n0045046f mov dword ptr [esi + 0xa8], ecx\n00450475 mov dword ptr [esi + 0xb0], ebx\n0045047b mov dword ptr [esi + 0xb4], edi\n00450481 mov dword ptr [esi + 0xb8], edx\n00450487 je 0x4504cd\n00450489 mov ecx, ebx\n0045048b mov dword ptr [esi + 0xc0], ecx\n00450491 mov edx, dword ptr [esi + 0xb4]\n00450497 mov dword ptr [esi + 0xc4], edx\n0045049d mov eax, dword ptr [esi + 0xb0]\n004504a3 mov dword ptr [esi + 0xc8], eax\n004504a9 mov ecx, dword ptr [esi + 0xb4]\n004504af mov dword ptr [esi + 0xcc], ecx\n004504b5 mov edx, dword ptr [esi + 0xb0]\n004504bb mov dword ptr [esi + 0xd0], edx\n004504c1 mov eax, dword ptr [esi + 0xb4]\n004504c7 mov dword ptr [esi + 0xd4], eax\n004504cd pop edi\n004504ce pop esi\n004504cf pop ebx\n004504d0 add esp, 8\n004504d3 ret 0xc"
    },
    {
      "source": "client",
      "label": "NPC destructor",
      "address": 4320544,
      "hex": "6aff68686b510064a100000000506489250000000051568bf189742404c70620bc510083be1c01000010c744241000000000720f8b860801000050e82d8b0d0083c404c7861c0100000f000000c78618010000000000008d8eec000000c6860801000000e857b902008bcec7442410ffffffffe8181603008b4c24085e64890d0000000083c410c3",
      "sha256": "9809e4f974b7a3459a6e66bc729344932b2d990e1e90014bfcc6a1ff12344ed9",
      "assembly": "0041ed20 push -1\n0041ed22 push 0x516b68\n0041ed27 mov eax, dword ptr fs:[0]\n0041ed2d push eax\n0041ed2e mov dword ptr fs:[0], esp\n0041ed35 push ecx\n0041ed36 push esi\n0041ed37 mov esi, ecx\n0041ed39 mov dword ptr [esp + 4], esi\n0041ed3d mov dword ptr [esi], 0x51bc20\n0041ed43 cmp dword ptr [esi + 0x11c], 0x10\n0041ed4a mov dword ptr [esp + 0x10], 0\n0041ed52 jb 0x41ed63\n0041ed54 mov eax, dword ptr [esi + 0x108]\n0041ed5a push eax\n0041ed5b call 0x4f788d\n0041ed60 add esp, 4\n0041ed63 mov dword ptr [esi + 0x11c], 0xf\n0041ed6d mov dword ptr [esi + 0x118], 0\n0041ed77 lea ecx, [esi + 0xec]\n0041ed7d mov byte ptr [esi + 0x108], 0\n0041ed84 call 0x44a6e0\n0041ed89 mov ecx, esi\n0041ed8b mov dword ptr [esp + 0x10], 0xffffffff\n0041ed93 call 0x4503b0\n0041ed98 mov ecx, dword ptr [esp + 8]\n0041ed9c pop esi\n0041ed9d mov dword ptr fs:[0], ecx\n0041eda4 add esp, 0x10\n0041eda7 ret"
    },
    {
      "source": "client",
      "label": "NPC vtable",
      "address": 5356576,
      "hex": "70ee41001004450010e5410020e54100",
      "sha256": "5f7139c60cb1d42ff10b9a35633df0b29e357a50acfaacd82c082583f3b38c7a",
      "assembly": ""
    },
    {
      "source": "client",
      "label": "Dispatch",
      "address": 4277840,
      "hex": "e86bd00300a2ac5d53000fb6c03dfe0000000f87890700000fb68824504100ff248d3c4e4100",
      "sha256": "ad27537f883337a9b1182e39061c6042bdf580c3a4c42ac86b2c380dc22d3cab",
      "assembly": "00414650 call 0x4516c0\n00414655 mov byte ptr [0x535dac], al\n0041465a movzx eax, al\n0041465d cmp eax, 0xfe\n00414662 ja 0x414df1\n00414668 movzx ecx, byte ptr [eax + 0x415024]\n0041466f jmp dword ptr [ecx*4 + 0x414e3c]"
    },
    {
      "source": "client",
      "label": "Normal receive call",
      "address": 4278690,
      "hex": "68b05d5300e874cdffff",
      "sha256": "26452161bcff04f07f5bbd9d069c3fb4936493df56e06778297c3bc30a297095",
      "assembly": "004149a2 push 0x535db0\n004149a7 call 0x411720"
    },
    {
      "source": "client",
      "label": "opcode 6a case",
      "address": 4280462,
      "hex": "2f",
      "sha256": "8a5edab282632443219e051e4ade2d1d5bbc671c781051bf1437897cbdfea0f1",
      "assembly": "table data"
    },
    {
      "source": "client",
      "label": "opcode 6a target",
      "address": 4280056,
      "hex": "a2494100",
      "sha256": "06f1f2fc37632f2d347e5f344bcbc55430ba14564848858cce18be0ac04edbc9",
      "assembly": "table data"
    },
    {
      "source": "client",
      "label": "opcode 6b case",
      "address": 4280463,
      "hex": "30",
      "sha256": "5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9",
      "assembly": "table data"
    },
    {
      "source": "client",
      "label": "opcode 6b target",
      "address": 4280060,
      "hex": "b1494100",
      "sha256": "101c81ed93af2ba38fe2c4bf6981732ec8a2003f9fa89f060362a6e3fe37e70d",
      "assembly": "table data"
    },
    {
      "source": "client",
      "label": "opcode 6c case",
      "address": 4280464,
      "hex": "31",
      "sha256": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
      "assembly": "table data"
    },
    {
      "source": "client",
      "label": "opcode 6c target",
      "address": 4280064,
      "hex": "c0494100",
      "sha256": "11e49ec8227ae787a754ac69b48be53cc9754b4f0f163c2e907223b57eab4a4d",
      "assembly": "table data"
    },
    {
      "source": "server",
      "label": "UnRegistMyNpc",
      "address": 135082704,
      "hex": "5589e557565383ec2c0fb75d0c8b550869c3f40000008d8410307425000fb6780b0fb6700c895c2404c1e3036681cb02a069d78015000081e7ff00000069c6ac00000081e6ff0000008d8410f0b125008b55088d440208890424e881abffff66895df2c70424804a2508e85194ffffc74424046d000000c70424804a2508e87d94ffff8d45f289442404c744240802000000c70424804a2508e842a0ffff8d47fe83c70289c3c1fb1ff7d321c383ff1f8d56fe8d4e02895de07e05bf1f00000089d0c1f81ff7d021d083f91f8945d8894ddc7e07c745dc1f0000008b55dc3955d87f53397de07f428b75e06945d8ac00000003450869d6801500008d9c02f0b125008d430883c601c7442408ffffffff81c380150000c7442404804a2508890424e83acfffff39f77dd88345d8018b5ddc395dd87ead83c42c5b5e5f5dc3",
      "sha256": "a56bbe07a595eb4a1d15f3755e3f73be42f89a607743e9ce336a712d1b0634f0",
      "assembly": "080d32d0 <X_ZONE::UnRegistMyNpc(unsigned short)>:\n80d32d0:      \tpush\tebp\n80d32d1:      \tmov\tebp, esp\n80d32d3:      \tpush\tedi\n80d32d4:      \tpush\tesi\n80d32d5:      \tpush\tebx\n80d32d6:      \tsub\tesp, 0x2c\n80d32d9:      \tmovzx\tebx, word ptr [ebp + 0xc]\n80d32dd:      \tmov\tedx, dword ptr [ebp + 0x8]\n80d32e0:      \timul\teax, ebx, 0xf4\n80d32e6:      \tlea\teax, [eax + edx + 0x257430]\n80d32ed:      \tmovzx\tedi, byte ptr [eax + 0xb]\n80d32f1:      \tmovzx\tesi, byte ptr [eax + 0xc]\n80d32f5:      \tmov\tdword ptr [esp + 0x4], ebx\n80d32f9:      \tshl\tebx, 0x3\n80d32fc:      \tor\tbx, 0xa002\n80d3301:      \timul\tedx, edi, 0x1580\n80d3307:      \tand\tedi, 0xff\n80d330d:      \timul\teax, esi, 0xac\n80d3313:      \tand\tesi, 0xff\n80d3319:      \tlea\teax, [eax + edx + 0x25b1f0]\n80d3320:      \tmov\tedx, dword ptr [ebp + 0x8]\n80d3323:      \tlea\teax, [edx + eax + 0x8]\n80d3327:      \tmov\tdword ptr [esp], eax\n80d332a:      \tcall\t0x80cdeb0 <X_SUBZONE::RemoveMyNpc(unsigned short)>\n80d332f:      \tmov\tword ptr [ebp - 0xe], bx\n80d3333:      \tmov\tdword ptr [esp], 0x8254a80\n80d333a:      \tcall\t0x80cc790 <XPACKET::Clean()>\n80d333f:      \tmov\tdword ptr [esp + 0x4], 0x6d\n80d3347:      \tmov\tdword ptr [esp], 0x8254a80\n80d334e:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>\n80d3353:      \tlea\teax, [ebp - 0xe]\n80d3356:      \tmov\tdword ptr [esp + 0x4], eax\n80d335a:      \tmov\tdword ptr [esp + 0x8], 0x2\n80d3362:      \tmov\tdword ptr [esp], 0x8254a80\n80d3369:      \tcall\t0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>\n80d336e:      \tlea\teax, [edi - 0x2]\n80d3371:      \tadd\tedi, 0x2\n80d3374:      \tmov\tebx, eax\n80d3376:      \tsar\tebx, 0x1f\n80d3379:      \tnot\tebx\n80d337b:      \tand\tebx, eax\n80d337d:      \tcmp\tedi, 0x1f\n80d3380:      \tlea\tedx, [esi - 0x2]\n80d3383:      \tlea\tecx, [esi + 0x2]\n80d3386:      \tmov\tdword ptr [ebp - 0x20], ebx\n80d3389:      \tjle\t0x80d3390 <X_ZONE::UnRegistMyNpc(unsigned short)+0xc0>\n80d338b:      \tmov\tedi, 0x1f\n80d3390:      \tmov\teax, edx\n80d3392:      \tsar\teax, 0x1f\n80d3395:      \tnot\teax\n80d3397:      \tand\teax, edx\n80d3399:      \tcmp\tecx, 0x1f\n80d339c:      \tmov\tdword ptr [ebp - 0x28], eax\n80d339f:      \tmov\tdword ptr [ebp - 0x24], ecx\n80d33a2:      \tjle\t0x80d33ab <X_ZONE::UnRegistMyNpc(unsigned short)+0xdb>\n80d33a4:      \tmov\tdword ptr [ebp - 0x24], 0x1f\n80d33ab:      \tmov\tedx, dword ptr [ebp - 0x24]\n80d33ae:      \tcmp\tdword ptr [ebp - 0x28], edx\n80d33b1:      \tjg\t0x80d3406 <X_ZONE::UnRegistMyNpc(unsigned short)+0x136>\n80d33b3:      \tcmp\tdword ptr [ebp - 0x20], edi\n80d33b6:      \tjg\t0x80d33fa <X_ZONE::UnRegistMyNpc(unsigned short)+0x12a>\n80d33b8:      \tmov\tesi, dword ptr [ebp - 0x20]\n80d33bb:      \timul\teax, dword ptr [ebp - 0x28], 0xac\n80d33c2:      \tadd\teax, dword ptr [ebp + 0x8]\n80d33c5:      \timul\tedx, esi, 0x1580\n80d33cb:      \tlea\tebx, [edx + eax + 0x25b1f0]\n80d33d2:      \tlea\teax, [ebx + 0x8]\n80d33d5:      \tadd\tesi, 0x1\n80d33d8:      \tmov\tdword ptr [esp + 0x8], 0xffffffff\n80d33e0:      \tadd\tebx, 0x1580\n80d33e6:      \tmov\tdword ptr [esp + 0x4], 0x8254a80\n80d33ee:      \tmov\tdword ptr [esp], eax\n80d33f1:      \tcall\t0x80d0330 <X_SUBZONE::SendToMyClient(XPACKET*, int)>\n80d33f6:      \tcmp\tedi, esi\n80d33f8:      \tjge\t0x80d33d2 <X_ZONE::UnRegistMyNpc(unsigned short)+0x102>\n80d33fa:      \tadd\tdword ptr [ebp - 0x28], 0x1\n80d33fe:      \tmov\tebx, dword ptr [ebp - 0x24]\n80d3401:      \tcmp\tdword ptr [ebp - 0x28], ebx\n80d3404:      \tjle\t0x80d33b3 <X_ZONE::UnRegistMyNpc(unsigned short)+0xe3>\n80d3406:      \tadd\tesp, 0x2c\n80d3409:      \tpop\tebx\n80d340a:      \tpop\tesi\n80d340b:      \tpop\tedi\n80d340c:      \tpop\tebp\n80d340d:      \tret"
    },
    {
      "source": "client",
      "label": "NPC removal",
      "address": 4370976,
      "hex": "518d442408508d4c240451b92853d200e8fb1ffeff8b003b052c53d200742a568b7010508d54240852b92853d200e8ede2ffff56e897cdffff83c40485f674088b066a018bceff105e59c3",
      "sha256": "a9fdebdb52529be532433041d9ff76531a4f1ca7e0794750f70b6df61155c155",
      "assembly": "0042b220 push ecx\n0042b221 lea eax, [esp + 8]\n0042b225 push eax\n0042b226 lea ecx, [esp + 4]\n0042b22a push ecx\n0042b22b mov ecx, 0xd25328\n0042b230 call 0x40d230\n0042b235 mov eax, dword ptr [eax]\n0042b237 cmp eax, dword ptr [0xd2532c]\n0042b23d je 0x42b269\n0042b23f push esi\n0042b240 mov esi, dword ptr [eax + 0x10]\n0042b243 push eax\n0042b244 lea edx, [esp + 8]\n0042b248 push edx\n0042b249 mov ecx, 0xd25328\n0042b24e call 0x429540\n0042b253 push esi\n0042b254 call 0x427ff0\n0042b259 add esp, 4\n0042b25c test esi, esi\n0042b25e je 0x42b268\n0042b260 mov eax, dword ptr [esi]\n0042b262 push 1\n0042b264 mov ecx, esi\n0042b266 call dword ptr [eax]\n0042b268 pop esi\n0042b269 pop ecx\n0042b26a ret"
    },
    {
      "source": "client",
      "label": "NPC deleting destructor",
      "address": 4320880,
      "hex": "568bf1e8a8fefffff644240801740956e8088a0d0083c4048bc65ec20400",
      "sha256": "8ae911472fab06dc4a7736a5b2e1e2e879e43651b7f3ba9821cde139de4eb592",
      "assembly": "0041ee70 push esi\n0041ee71 mov esi, ecx\n0041ee73 call 0x41ed20\n0041ee78 test byte ptr [esp + 8], 1\n0041ee7d je 0x41ee88\n0041ee7f push esi\n0041ee80 call 0x4f788d\n0041ee85 add esp, 4\n0041ee88 mov eax, esi\n0041ee8a pop esi\n0041ee8b ret 4"
    },
    {
      "source": "client",
      "label": "NPC base destructor",
      "address": 4522928,
      "hex": "6aff68987f510064a100000000506489250000000051568bf189742404c70660d151008d8e8c000000c744241000000000e83affffff8bcec7442410ffffffffe8eb1000008b4c24085e64890d0000000083c410c3",
      "sha256": "16856772f705e9d79fa4a9e095e11f68bc591e132892adae8d9ffd432b13b561",
      "assembly": "004503b0 push -1\n004503b2 push 0x517f98\n004503b7 mov eax, dword ptr fs:[0]\n004503bd push eax\n004503be mov dword ptr fs:[0], esp\n004503c5 push ecx\n004503c6 push esi\n004503c7 mov esi, ecx\n004503c9 mov dword ptr [esp + 4], esi\n004503cd mov dword ptr [esi], 0x51d160\n004503d3 lea ecx, [esi + 0x8c]\n004503d9 mov dword ptr [esp + 0x10], 0\n004503e1 call 0x450320\n004503e6 mov ecx, esi\n004503e8 mov dword ptr [esp + 0x10], 0xffffffff\n004503f0 call 0x4514e0\n004503f5 mov ecx, dword ptr [esp + 8]\n004503f9 pop esi\n004503fa mov dword ptr fs:[0], ecx\n00450401 add esp, 0x10\n00450404 ret"
    },
    {
      "source": "client",
      "label": "NPC base fields destructor",
      "address": 4522784,
      "hex": "6aff68777f510064a100000000506489250000000051568bf18974240468701945006a036a088d463450c744242004000000e85f880a008d4e2cc644241003e80c1600008d4e24c644241002e8ff1500008d4e18c644241001e8f21500008d4e10c644241000e8e51500008d4e08c7442410ffffffffe8d51500008b4c24085e64890d0000000083c410c3",
      "sha256": "d9e621f1f2d025ecc262de8e993846f063906bf919fe27ed965786b1a09a6df5",
      "assembly": "00450320 push -1\n00450322 push 0x517f77\n00450327 mov eax, dword ptr fs:[0]\n0045032d push eax\n0045032e mov dword ptr fs:[0], esp\n00450335 push ecx\n00450336 push esi\n00450337 mov esi, ecx\n00450339 mov dword ptr [esp + 4], esi\n0045033d push 0x451970\n00450342 push 3\n00450344 push 8\n00450346 lea eax, [esi + 0x34]\n00450349 push eax\n0045034a mov dword ptr [esp + 0x20], 4\n00450352 call 0x4f8bb6\n00450357 lea ecx, [esi + 0x2c]\n0045035a mov byte ptr [esp + 0x10], 3\n0045035f call 0x451970\n00450364 lea ecx, [esi + 0x24]\n00450367 mov byte ptr [esp + 0x10], 2\n0045036c call 0x451970\n00450371 lea ecx, [esi + 0x18]\n00450374 mov byte ptr [esp + 0x10], 1\n00450379 call 0x451970\n0045037e lea ecx, [esi + 0x10]\n00450381 mov byte ptr [esp + 0x10], 0\n00450386 call 0x451970\n0045038b lea ecx, [esi + 8]\n0045038e mov dword ptr [esp + 0x10], 0xffffffff\n00450396 call 0x451970\n0045039b mov ecx, dword ptr [esp + 8]\n0045039f pop esi\n004503a0 mov dword ptr fs:[0], ecx\n004503a7 add esp, 0x10\n004503aa ret"
    },
    {
      "source": "client",
      "label": "NPC visual base destructor",
      "address": 4527328,
      "hex": "6aff68db80510064a100000000506489250000000051568bf189742404c706b4c55100c744241000000000e840f9ffff8d4e30c7442410ffffffffe8500400008b4c24085e64890d0000000083c410c3",
      "sha256": "bb6f06dbb4c297fa8178f0b68bffadecb5d822f2be828aadb1d0c796d707771a",
      "assembly": "004514e0 push -1\n004514e2 push 0x5180db\n004514e7 mov eax, dword ptr fs:[0]\n004514ed push eax\n004514ee mov dword ptr fs:[0], esp\n004514f5 push ecx\n004514f6 push esi\n004514f7 mov esi, ecx\n004514f9 mov dword ptr [esp + 4], esi\n004514fd mov dword ptr [esi], 0x51c5b4\n00451503 mov dword ptr [esp + 0x10], 0\n0045150b call 0x450e50\n00451510 lea ecx, [esi + 0x30]\n00451513 mov dword ptr [esp + 0x10], 0xffffffff\n0045151b call 0x451970\n00451520 mov ecx, dword ptr [esp + 8]\n00451524 pop esi\n00451525 mov dword ptr fs:[0], ecx\n0045152c add esp, 0x10\n0045152f ret"
    },
    {
      "source": "client",
      "label": "6B NPC branch",
      "address": 4265443,
      "hex": "80fb050f850c0100006820010000e8b6440e0083c4048944243485c0c784248800000003000000740b8bc8e84dd600008bf0eb0233f60fb75424240fb7dd8bc369c0c8040000894424380fb780e07063008d0c85c08753005168a8c68b006a05526a068bcec784249c000000ffffffffe8e8f803008b44241d8b168986d80000008a4c2421888edc0000006a008bceff52288bcfe844000400884424288b442428508bcee8d4cf00008b44241a8b4c24198b166a0150518bceff52048b44242c8b16508bceff523469dbc80400008b4c24388d4424642bc36689aee00000008d89a47063002da47063008d49008a118814014184d275f68d4c2464518d8e04010000e816f5ffff8b5424245652e85bbe010083c408",
      "sha256": "3c966936c452915d8427b6dd9beddbe4d9b2aa4c3b20608970aba28d6c1f274b",
      "assembly": "004115e3 cmp bl, 5\n004115e6 jne 0x4116f8\n004115ec push 0x120\n004115f1 call 0x4f5aac\n004115f6 add esp, 4\n004115f9 mov dword ptr [esp + 0x34], eax\n004115fd test eax, eax\n004115ff mov dword ptr [esp + 0x88], 3\n0041160a je 0x411617\n0041160c mov ecx, eax\n0041160e call 0x41ec60\n00411613 mov esi, eax\n00411615 jmp 0x411619\n00411617 xor esi, esi\n00411619 movzx edx, word ptr [esp + 0x24]\n0041161e movzx ebx, bp\n00411621 mov eax, ebx\n00411623 imul eax, eax, 0x4c8\n00411629 mov dword ptr [esp + 0x38], eax\n0041162d movzx eax, word ptr [eax + 0x6370e0]\n00411634 lea ecx, [eax*4 + 0x5387c0]\n0041163b push ecx\n0041163c push 0x8bc6a8\n00411641 push 5\n00411643 push edx\n00411644 push 6\n00411646 mov ecx, esi\n00411648 mov dword ptr [esp + 0x9c], 0xffffffff\n00411653 call 0x450f40\n00411658 mov eax, dword ptr [esp + 0x1d]\n0041165c mov edx, dword ptr [esi]\n0041165e mov dword ptr [esi + 0xd8], eax\n00411664 mov cl, byte ptr [esp + 0x21]\n00411668 mov byte ptr [esi + 0xdc], cl\n0041166e push 0\n00411670 mov ecx, esi\n00411672 call dword ptr [edx + 0x28]\n00411675 mov ecx, edi\n00411677 call 0x4516c0\n0041167c mov byte ptr [esp + 0x28], al\n00411680 mov eax, dword ptr [esp + 0x28]\n00411684 push eax\n00411685 mov ecx, esi\n00411687 call 0x41e660\n0041168c mov eax, dword ptr [esp + 0x1a]\n00411690 mov ecx, dword ptr [esp + 0x19]\n00411694 mov edx, dword ptr [esi]\n00411696 push 1\n00411698 push eax\n00411699 push ecx\n0041169a mov ecx, esi\n0041169c call dword ptr [edx + 4]\n0041169f mov eax, dword ptr [esp + 0x2c]\n004116a3 mov edx, dword ptr [esi]\n004116a5 push eax\n004116a6 mov ecx, esi\n004116a8 call dword ptr [edx + 0x34]\n004116ab imul ebx, ebx, 0x4c8\n004116b1 mov ecx, dword ptr [esp + 0x38]\n004116b5 lea eax, [esp + 0x64]\n004116b9 sub eax, ebx\n004116bb mov word ptr [esi + 0xe0], bp\n004116c2 lea ecx, [ecx + 0x6370a4]\n004116c8 sub eax, 0x6370a4\n004116cd lea ecx, [ecx]\n004116d0 mov dl, byte ptr [ecx]\n004116d2 mov byte ptr [ecx + eax], dl\n004116d5 inc ecx\n004116d6 test dl, dl\n004116d8 jne 0x4116d0\n004116da lea ecx, [esp + 0x64]\n004116de push ecx\n004116df lea ecx, [esi + 0x104]\n004116e5 call 0x410c00\n004116ea mov edx, dword ptr [esp + 0x24]\n004116ee push esi\n004116ef push edx\n004116f0 call 0x42d550\n004116f5 add esp, 8"
    },
    {
      "source": "client",
      "label": "Map cell load reset",
      "address": 4520946,
      "hex": "8bf1556a018d44241e6a0150e8cb900a00556a018d4c24546a0251e8bc900a000fb6442436c646ff00c6460200c60600c6460100c6460300c6460400c646050083c420a801c6460600c64607007402fe06a8027403fe4603a8047403fe4606668b44243c663d65008b4c2434668941037c02fe01",
      "sha256": "9ba659336328804d593f5c2f547fe45d430bc11694ac4c71b73a71ff6734ba2e",
      "assembly": "0044fbf2 mov esi, ecx\n0044fbf4 push ebp\n0044fbf5 push 1\n0044fbf7 lea eax, [esp + 0x1e]\n0044fbfb push 1\n0044fbfd push eax\n0044fbfe call 0x4f8cce\n0044fc03 push ebp\n0044fc04 push 1\n0044fc06 lea ecx, [esp + 0x54]\n0044fc0a push 2\n0044fc0c push ecx\n0044fc0d call 0x4f8cce\n0044fc12 movzx eax, byte ptr [esp + 0x36]\n0044fc17 mov byte ptr [esi - 1], 0\n0044fc1b mov byte ptr [esi + 2], 0\n0044fc1f mov byte ptr [esi], 0\n0044fc22 mov byte ptr [esi + 1], 0\n0044fc26 mov byte ptr [esi + 3], 0\n0044fc2a mov byte ptr [esi + 4], 0\n0044fc2e mov byte ptr [esi + 5], 0\n0044fc32 add esp, 0x20\n0044fc35 test al, 1\n0044fc37 mov byte ptr [esi + 6], 0\n0044fc3b mov byte ptr [esi + 7], 0\n0044fc3f je 0x44fc43\n0044fc41 inc byte ptr [esi]\n0044fc43 test al, 2\n0044fc45 je 0x44fc4a\n0044fc47 inc byte ptr [esi + 3]\n0044fc4a test al, 4\n0044fc4c je 0x44fc51\n0044fc4e inc byte ptr [esi + 6]\n0044fc51 mov ax, word ptr [esp + 0x3c]\n0044fc56 cmp ax, 0x65\n0044fc5a mov ecx, dword ptr [esp + 0x34]\n0044fc5e mov word ptr [ecx + 3], ax\n0044fc62 jl 0x44fc66\n0044fc64 inc byte ptr [ecx]"
    }
  ],
  "parameters": {
    "npc": [
      133,
      89
    ],
    "start": [
      133,
      87
    ],
    "target": [
      132,
      88
    ],
    "map_header": "000000000000000000000100000001000007000000",
    "map_cells": [
      {
        "x": 131,
        "y": 86,
        "offset": 168131,
        "hex": "0000000000"
      },
      {
        "x": 131,
        "y": 87,
        "offset": 168136,
        "hex": "000000c500"
      },
      {
        "x": 131,
        "y": 88,
        "offset": 168141,
        "hex": "0000000000"
      },
      {
        "x": 131,
        "y": 89,
        "offset": 168146,
        "hex": "000000c900"
      },
      {
        "x": 131,
        "y": 90,
        "offset": 168151,
        "hex": "0000000000"
      },
      {
        "x": 131,
        "y": 91,
        "offset": 168156,
        "hex": "000000d200"
      },
      {
        "x": 132,
        "y": 86,
        "offset": 169411,
        "hex": "0000000000"
      },
      {
        "x": 132,
        "y": 87,
        "offset": 169416,
        "hex": "0000000000"
      },
      {
        "x": 132,
        "y": 88,
        "offset": 169421,
        "hex": "0000000000"
      },
      {
        "x": 132,
        "y": 89,
        "offset": 169426,
        "hex": "0000000000"
      },
      {
        "x": 132,
        "y": 90,
        "offset": 169431,
        "hex": "0000000000"
      },
      {
        "x": 132,
        "y": 91,
        "offset": 169436,
        "hex": "0000000000"
      },
      {
        "x": 133,
        "y": 86,
        "offset": 170691,
        "hex": "0700000000"
      },
      {
        "x": 133,
        "y": 87,
        "offset": 170696,
        "hex": "000000c100"
      },
      {
        "x": 133,
        "y": 88,
        "offset": 170701,
        "hex": "0000000000"
      },
      {
        "x": 133,
        "y": 89,
        "offset": 170706,
        "hex": "000000b300"
      },
      {
        "x": 133,
        "y": 90,
        "offset": 170711,
        "hex": "0000000000"
      },
      {
        "x": 133,
        "y": 91,
        "offset": 170716,
        "hex": "000000d500"
      },
      {
        "x": 134,
        "y": 86,
        "offset": 171971,
        "hex": "0700000000"
      },
      {
        "x": 134,
        "y": 87,
        "offset": 171976,
        "hex": "0000000000"
      },
      {
        "x": 134,
        "y": 88,
        "offset": 171981,
        "hex": "0000000000"
      },
      {
        "x": 134,
        "y": 89,
        "offset": 171986,
        "hex": "0000000000"
      },
      {
        "x": 134,
        "y": 90,
        "offset": 171991,
        "hex": "0000000000"
      },
      {
        "x": 134,
        "y": 91,
        "offset": 171996,
        "hex": "0000000000"
      },
      {
        "x": 135,
        "y": 86,
        "offset": 173251,
        "hex": "0700000000"
      },
      {
        "x": 135,
        "y": 87,
        "offset": 173256,
        "hex": "000000cb00"
      },
      {
        "x": 135,
        "y": 88,
        "offset": 173261,
        "hex": "0000000000"
      },
      {
        "x": 135,
        "y": 89,
        "offset": 173266,
        "hex": "000000b700"
      },
      {
        "x": 135,
        "y": 90,
        "offset": 173271,
        "hex": "0000000000"
      },
      {
        "x": 135,
        "y": 91,
        "offset": 173276,
        "hex": "000000d500"
      }
    ]
  },
  "events": [
    {
      "id": 180,
      "type": "entity",
      "bridge_ms": 1992490034.006041,
      "epoch": 2,
      "entity": {
        "kind": 5,
        "id": 6,
        "direction": 0,
        "resource": 281,
        "budget": 1,
        "status": 0,
        "cell": [
          133,
          89
        ],
        "level": 1,
        "key": "5:6",
        "received_ms": 1992490033.567875
      }
    },
    {
      "id": 3871,
      "type": "request",
      "bridge_ms": 1992611023.680083,
      "epoch": 2,
      "targets": [
        [
          132,
          88
        ],
        [
          133,
          87
        ],
        [
          132,
          88
        ],
        [
          133,
          87
        ]
      ],
      "source": "standalone"
    },
    {
      "id": 3873,
      "type": "wire_update",
      "bridge_ms": 1992611047.666333,
      "epoch": 2,
      "slot": 0,
      "cell": [
        133,
        87
      ],
      "target": [
        132,
        88
      ],
      "deadline": 156483096,
      "budget": 5,
      "received_ms": 1992611047.634291,
      "delay_ms": 0,
      "request_id": 3871,
      "rtt_ms": 23.95420789718628
    },
    {
      "id": 3875,
      "type": "wire_update",
      "bridge_ms": 1992611065.401625,
      "epoch": 2,
      "slot": 2,
      "cell": [
        133,
        87
      ],
      "target": [
        132,
        88
      ],
      "deadline": 156483096,
      "budget": 5,
      "received_ms": 1992611065.372625,
      "delay_ms": 0,
      "request_id": 3871,
      "rtt_ms": 41.69254207611084
    },
    {
      "id": 3876,
      "type": "wire_update",
      "bridge_ms": 1992611065.737666,
      "epoch": 2,
      "slot": 0,
      "cell": [
        133,
        87
      ],
      "target": [
        133,
        87
      ],
      "deadline": 156483096,
      "budget": 5,
      "received_ms": 1992611065.726333,
      "delay_ms": 0
    },
    {
      "id": 3877,
      "type": "wire_update",
      "bridge_ms": 1992611065.846541,
      "epoch": 2,
      "slot": 2,
      "cell": [
        133,
        87
      ],
      "target": [
        133,
        87
      ],
      "deadline": 156483096,
      "budget": 5,
      "received_ms": 1992611065.83925,
      "delay_ms": 0
    }
  ],
  "fixtures": {
    "docs/evidence/t019-npc-approach-failure.json": "53767ff961d3e6b1fc78327ca7a1420f29be881579cd5bd989891cb80e942d31",
    "docs/evidence/t019-npc-approach-corrections.json": "9e58c10ebb80592d63db6b2f21368ed32433063c1b8a046e267fcad642c65aeb",
    "docs/evidence/t014-npc-configuration.json": "cb36909d648b7596d61b259d655ec66757ee1360fb9d3133cd1b0be46511e1c2",
    "docs/evidence/current-server-fingerprint.json": "034f9099352bf8b325974439a35fcae8beb82b9549890b15acba10c90b747f4e"
  }
}
''')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def virtual_read(data, address, size):
    if data[:4] == b"\x7fELF":
        offset = struct.unpack_from("<I", data, 28)[0]
        stride, count = struct.unpack_from("<HH", data, 42)
        for i in range(count):
            kind, raw, va, _, length, *_ = struct.unpack_from("<8I", data, offset+i*stride)
            if kind == 1 and va <= address and address+size <= va+length:
                return data[raw+address-va:raw+address-va+size]
    elif data[:2] == b"MZ":
        pe = struct.unpack_from("<I", data, 0x3c)[0]
        count = struct.unpack_from("<H", data, pe+6)[0]
        optional = struct.unpack_from("<H", data, pe+20)[0]
        base = struct.unpack_from("<I", data, pe+52)[0]
        for i in range(count):
            section = pe+24+optional+40*i
            _, rva, length, raw = struct.unpack_from("<4I", data, section+8)
            va = base+rva
            if va <= address and address+size <= va+length:
                return data[raw+address-va:raw+address-va+size]
    raise ValueError("Unmapped address")

def footprint(x, y):
    return {(a,b) for a in range(max(0,x-1),min(255,x+1)+1)
                  for b in range(max(0,y-1),min(255,y+1)+1)}

def score(a, b):
    x,y = abs(a[0]-b[0]),abs(a[1]-b[1])
    d = max(x,y)
    return d+x+y if d>1 else d

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--full-source", action="store_true")
    ap.add_argument("--excerpts", action="store_true")
    for key in BUNDLE["sources"]:
        ap.add_argument("--"+key.replace("_","-"), type=Path)
    args = ap.parse_args()
    require(args.full_source or not any(getattr(args,k) for k in BUNDLE["sources"]),
            "Source paths require --full-source; default is archive-only")
    for s in BUNDLE["segments"]:
        b = bytes.fromhex(s["hex"])
        require(hashlib.sha256(b).hexdigest()==s["sha256"], "Archive segment changed")
    for path, digest in BUNDLE["fixtures"].items():
        require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest, "Fixture changed: "+path)
    p = BUNDLE["parameters"]
    cells = {(c["x"],c["y"]):struct.unpack("<BHH",bytes.fromhex(c["hex"])) for c in p["map_cells"]}
    start,target,npc = tuple(p["start"]),tuple(p["target"]),tuple(p["npc"])
    require(cells[target][0]&1==0, "Target static flag must be walkable")
    blocked = footprint(*npc)
    require(target in blocked and start not in blocked and len(blocked)==9, "NPC footprint mismatch")
    candidates = [(start[0]+dx,start[1]+dy) for dx in (-1,0,1) for dy in (-1,0,1) if dx or dy]
    improving = [c for c in candidates if score(c,target)<score(start,target)]
    require(improving==[target], "Adjacent goal must be sole strictly improving candidate")
    require(not [c for c in improving if c not in blocked and not cells[c][0]&1], "Must stall after NPC overlay")
    require(len(footprint(0,0))==4, "Lower-bound clipping mismatch")
    # Upper bound 255 uses byte loop variables in the executable; wrap behavior
    # is not represented by this interior-coordinate mathematical footprint.
    events = {e["id"]:e for e in BUNDLE["events"]}
    require(events[180]["entity"]["resource"]==281 and events[180]["entity"]["cell"]==list(npc), "NPC observation mismatch")
    require(events[3873]["target"]==list(target) and events[3876]["target"]==list(start), "Correction order mismatch")
    if args.full_source:
        data = {}
        for key, spec in BUNDLE["sources"].items():
            path = getattr(args,key) or Path(spec["path"])
            data[key] = path.read_bytes()
            require(hashlib.sha256(data[key]).hexdigest()==spec["sha256"], "Unreviewed source: "+key)
        for s in BUNDLE["segments"]:
            b=bytes.fromhex(s["hex"])
            require(virtual_read(data[s["source"]],s["address"],len(b))==b,"Source segment mismatch")
        require(data["map"][:21].hex()==p["map_header"], "Map header mismatch")
        for c in p["map_cells"]:
            require(data["map"][c["offset"]:c["offset"]+5].hex()==c["hex"], "Map cell mismatch")
        print("FULL-SOURCE: five source hashes, PE/ELF byte ranges and map cells verified")
    else:
        print("ARCHIVE-ONLY: archived segment digests and four repository fixture hashes verified; original sources NOT authenticated")
    print("Static reproduction: target132,88 flag0; NPC281 footprint132..134 x 88..90; sole improving target blocked -> Stop")
    print("Boundary/observed-event checks passed. No packets sent, no server/runtime state inspected.")
    if args.excerpts:
        for s in BUNDLE["segments"]:
            print(f"\n{s['source']} {s['label']} @{s['address']:#010x} SHA256 {s['sha256']}\n{s['assembly']}")

if __name__ == "__main__":
    main()
