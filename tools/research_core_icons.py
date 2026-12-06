#!/usr/bin/env python3
"""T034 finite archive/source verification. No network, processes or game IO.

Default is archive-only: embedded machine-code, SCT rows and INA/AN index
evidence remain available without the original files or /tmp. Full-source mode
requires explicit original paths. Optional reference PNGs go only to var/t034.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from protocol import crypt, TABLE
from ina import parse_ina_bytes
from research_inventory import virtual_read

IDS = (543, 419, 420, 1318, 2034, 2035)
CLIENT_BLOCKS = {
    'ground_packet_fields_and_resource': (0x408937, 0x408993),
    'ground_action_and_race': (0x41b0da, 0x41b0fb),
    'ground_color_and_draw': (0x41b1ec, 0x41b282),
    'load_portrait': (0x424795, 0x4247c1),
    'load_core': (0x4247f9, 0x424811),
    'sct_sprite_icon_race': (0x425a45, 0x425a76),
    'sct_effect_column8': (0x425ac2, 0x425ae2),
    'resource_filename_switch': (0x45b0e8, 0x45b0fb),
    'ina_frame_selector': (0x45b790, 0x45b855),
    'record_storage1': (0x41d3a8, 0x41d3c0),
    'record_sex_variant_aux': (0x41d483, 0x41d4d1),
    'pocket_grid': (0x470722, 0x47085c),
    'portrait_color_and_draw': (0x470006, 0x4700e8),
    'sex_badge_independent': (0x47015d, 0x47019a),
    'tint_unpack': (0x456ce6, 0x456d0d),
    'tint_rgb555_loop': (0x456f70, 0x456ffa),
}
SERVER_BLOCKS = {
    'SetSex': (0x8092773, 0x8092791),
    'packet_sex_variant': (0x8095261, 0x809526f),
    'packet_aux91': (0x8095314, 0x809531b),
    'ground_variant_source': (0x80d5660, 0x80d566c),
}
DATA_BLOCKS = {
    'loader_table': (0x45b72c, 23 * 4),
    'icon_formats': (0x51d284, 24),
}

# Captured from the fingerprinted originals; not synthesized game packets.
ARCHIVE = json.loads(r'''
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea",
    "monster.sct": "accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820",
    "it001.ina": "623033560ad7a356a51d9e5e3777bd6c7837cebe6705e72391f9f5216b91a42e",
    "it001.an": "715749c85b123770b2dfe8c704948cd0a694d974703e17c1d8143b6b1c52787d",
    "fi001.ina": "3aebaf8884bb95197eb94838c34873170dcccc7aa65193ac3e21d016f1e7439e",
    "fi001.an": "9302dbf75b97fffd69be6741c87969d6d0d7ab98ffc520860c3fbd939f5f2bb9"
  },
  "code": {
    "ground_packet_fields_and_resource": {
      "source": "client",
      "va": 4229431,
      "hex": "84db889e800000008b4c2412898e84000000668b542416668996880000008a44241888868a0000008a4c2419c7442428ffffffff888e8b0000007502b3020fb6c38d14851c0f55005268a8c68b00500fb7c7506a078bcee8ad850400",
      "asm": [
        "00408937 test bl, bl",
        "00408939 mov byte ptr [esi + 0x80], bl",
        "0040893f mov ecx, dword ptr [esp + 0x12]",
        "00408943 mov dword ptr [esi + 0x84], ecx",
        "00408949 mov dx, word ptr [esp + 0x16]",
        "0040894e mov word ptr [esi + 0x88], dx",
        "00408955 mov al, byte ptr [esp + 0x18]",
        "00408959 mov byte ptr [esi + 0x8a], al",
        "0040895f mov cl, byte ptr [esp + 0x19]",
        "00408963 mov dword ptr [esp + 0x28], 0xffffffff",
        "0040896b mov byte ptr [esi + 0x8b], cl",
        "00408971 jne 0x408975",
        "00408973 mov bl, 2",
        "00408975 movzx eax, bl",
        "00408978 lea edx, [eax*4 + 0x550f1c]",
        "0040897f push edx",
        "00408980 push 0x8bc6a8",
        "00408985 push eax",
        "00408986 movzx eax, di",
        "00408989 push eax",
        "0040898a push 7",
        "0040898c mov ecx, esi",
        "0040898e call 0x450f40"
      ]
    },
    "ground_action_and_race": {
      "source": "client",
      "va": 4305114,
      "hex": "6bc034660fb6809e268a006689413e33c0663991880000000f94c04066894140c3",
      "asm": [
        "0041b0da imul eax, eax, 0x34",
        "0041b0dd movzx ax, byte ptr [eax + 0x8a269e]",
        "0041b0e5 mov word ptr [ecx + 0x3e], ax",
        "0041b0e9 xor eax, eax",
        "0041b0eb cmp word ptr [ecx + 0x88], dx",
        "0041b0f2 sete al",
        "0041b0f5 inc eax",
        "0041b0f6 mov word ptr [ecx + 0x40], ax",
        "0041b0fa ret"
      ]
    },
    "ground_color_and_draw": {
      "source": "client",
      "va": 4305388,
      "hex": "8b8e840000006bc9346683b9aa268a000074576683be88000000008b5e2074046a1feb0ee896d60d0099b9ffff0000f7f9520fbf563e0fbf46460fbf4e405250516a008bcfe85a0504008b4b0c8b5634508b46302bd1522b4308508bcfe882ba03005f5bb0015ec204000fbf4e3e0fbf56468b4620510fbf4e40528b5634512b500c8b4e30522b4808518bcfe8f30504005f5bb0015e",
      "asm": [
        "0041b1ec mov ecx, dword ptr [esi + 0x84]",
        "0041b1f2 imul ecx, ecx, 0x34",
        "0041b1f5 cmp word ptr [ecx + 0x8a26aa], 0",
        "0041b1fd je 0x41b256",
        "0041b1ff cmp word ptr [esi + 0x88], 0",
        "0041b207 mov ebx, dword ptr [esi + 0x20]",
        "0041b20a je 0x41b210",
        "0041b20c push 0x1f",
        "0041b20e jmp 0x41b21e",
        "0041b210 call 0x4f88ab",
        "0041b215 cdq",
        "0041b216 mov ecx, 0xffff",
        "0041b21b idiv ecx",
        "0041b21d push edx",
        "0041b21e movsx edx, word ptr [esi + 0x3e]",
        "0041b222 movsx eax, word ptr [esi + 0x46]",
        "0041b226 movsx ecx, word ptr [esi + 0x40]",
        "0041b22a push edx",
        "0041b22b push eax",
        "0041b22c push ecx",
        "0041b22d push 0",
        "0041b22f mov ecx, edi",
        "0041b231 call 0x45b790",
        "0041b236 mov ecx, dword ptr [ebx + 0xc]",
        "0041b239 mov edx, dword ptr [esi + 0x34]",
        "0041b23c push eax",
        "0041b23d mov eax, dword ptr [esi + 0x30]",
        "0041b240 sub edx, ecx",
        "0041b242 push edx",
        "0041b243 sub eax, dword ptr [ebx + 8]",
        "0041b246 push eax",
        "0041b247 mov ecx, edi",
        "0041b249 call 0x456cd0",
        "0041b24e pop edi",
        "0041b24f pop ebx",
        "0041b250 mov al, 1",
        "0041b252 pop esi",
        "0041b253 ret 4",
        "0041b256 movsx ecx, word ptr [esi + 0x3e]",
        "0041b25a movsx edx, word ptr [esi + 0x46]",
        "0041b25e mov eax, dword ptr [esi + 0x20]",
        "0041b261 push ecx",
        "0041b262 movsx ecx, word ptr [esi + 0x40]",
        "0041b266 push edx",
        "0041b267 mov edx, dword ptr [esi + 0x34]",
        "0041b26a push ecx",
        "0041b26b sub edx, dword ptr [eax + 0xc]",
        "0041b26e mov ecx, dword ptr [esi + 0x30]",
        "0041b271 push edx",
        "0041b272 sub ecx, dword ptr [eax + 8]",
        "0041b275 push ecx",
        "0041b276 mov ecx, edi",
        "0041b278 call 0x45b870",
        "0041b27d pop edi",
        "0041b27e pop ebx",
        "0041b27f mov al, 1",
        "0041b281 pop esi"
      ]
    },
    "load_portrait": {
      "source": "client",
      "va": 4343701,
      "hex": "6a065353b968669f01e83d6603008b150c0f55006a066a0153b968669f01894228e8256603008b0d100f5500",
      "asm": [
        "00424795 push 6",
        "00424797 push ebx",
        "00424798 push ebx",
        "00424799 mov ecx, 0x19f6668",
        "0042479e call 0x45ade0",
        "004247a3 mov edx, dword ptr [0x550f0c]",
        "004247a9 push 6",
        "004247ab push 1",
        "004247ad push ebx",
        "004247ae mov ecx, 0x19f6668",
        "004247b3 mov dword ptr [edx + 0x28], eax",
        "004247b6 call 0x45ade0",
        "004247bb mov ecx, dword ptr [0x550f10]"
      ]
    },
    "load_core": {
      "source": "client",
      "va": 4343801,
      "hex": "6a056a0153b968669f01894228e8d56503008b0d200f5500",
      "asm": [
        "004247f9 push 5",
        "004247fb push 1",
        "004247fd push ebx",
        "004247fe mov ecx, 0x19f6668",
        "00424803 mov dword ptr [edx + 0x28], eax",
        "00424806 call 0x45ade0",
        "0042480b mov ecx, dword ptr [0x550f20]"
      ]
    },
    "sct_sprite_icon_race": {
      "source": "client",
      "va": 4348485,
      "hex": "6689869a268a00e880350d0050e8fc340d008d54242c526a006689869c268a00e867350d0050e8e3340d0088869e268a00",
      "asm": [
        "00425a45 mov word ptr [esi + 0x8a269a], ax",
        "00425a4c call 0x4f8fd1",
        "00425a51 push eax",
        "00425a52 call 0x4f8f53",
        "00425a57 lea edx, [esp + 0x2c]",
        "00425a5b push edx",
        "00425a5c push 0",
        "00425a5e mov word ptr [esi + 0x8a269c], ax",
        "00425a65 call 0x4f8fd1",
        "00425a6a push eax",
        "00425a6b call 0x4f8f53",
        "00425a70 mov byte ptr [esi + 0x8a269e], al"
      ]
    },
    "sct_effect_column8": {
      "source": "client",
      "va": 4348610,
      "hex": "8d442418506a00e803350d0050e87f340d008d4c2424516a00668986aa268a00",
      "asm": [
        "00425ac2 lea eax, [esp + 0x18]",
        "00425ac6 push eax",
        "00425ac7 push 0",
        "00425ac9 call 0x4f8fd1",
        "00425ace push eax",
        "00425acf call 0x4f8f53",
        "00425ad4 lea ecx, [esp + 0x24]",
        "00425ad8 push ecx",
        "00425ad9 push 0",
        "00425adb mov word ptr [esi + 0x8a26aa], ax"
      ]
    },
    "resource_filename_switch": {
      "source": "client",
      "va": 4567272,
      "hex": "566890d25100eb3c566884d25100e9af000000",
      "asm": [
        "0045b0e8 push esi",
        "0045b0e9 push 0x51d290",
        "0045b0ee jmp 0x45b12c",
        "0045b0f0 push esi",
        "0045b0f1 push 0x51d284",
        "0045b0f6 jmp 0x45b1aa"
      ]
    },
    "ina_frame_selector": {
      "source": "client",
      "va": 4568976,
      "hex": "578bf985ff0f84c30000008b44240c8b84878000000085c08944240c0f84ac0000008b888800000053558b6c241c69ed4a01000003e9560f84880000008b5c241c8b4c241453518bcde872d9ffff8bf08b44b74085c08944242074698a480184c974628b8f100200008b4424188b44980403c103c38d14b68d6cd50099f7f90fbe450103d103c299f7f98b44b76085c074133bd07c0f8bf08bc28d4eff99f7f92bf24e8bd68b4424208b483c8b40380fafca0fbf55025e5d03ca8b50248b048a5b5fc21000",
      "asm": [
        "0045b790 push edi",
        "0045b791 mov edi, ecx",
        "0045b793 test edi, edi",
        "0045b795 je 0x45b85e",
        "0045b79b mov eax, dword ptr [esp + 0xc]",
        "0045b79f mov eax, dword ptr [edi + eax*4 + 0x80]",
        "0045b7a6 test eax, eax",
        "0045b7a8 mov dword ptr [esp + 0xc], eax",
        "0045b7ac je 0x45b85e",
        "0045b7b2 mov ecx, dword ptr [eax + 0x88]",
        "0045b7b8 push ebx",
        "0045b7b9 push ebp",
        "0045b7ba mov ebp, dword ptr [esp + 0x1c]",
        "0045b7be imul ebp, ebp, 0x14a",
        "0045b7c4 add ebp, ecx",
        "0045b7c6 push esi",
        "0045b7c7 je 0x45b855",
        "0045b7cd mov ebx, dword ptr [esp + 0x1c]",
        "0045b7d1 mov ecx, dword ptr [esp + 0x14]",
        "0045b7d5 push ebx",
        "0045b7d6 push ecx",
        "0045b7d7 mov ecx, ebp",
        "0045b7d9 call 0x459150",
        "0045b7de mov esi, eax",
        "0045b7e0 mov eax, dword ptr [edi + esi*4 + 0x40]",
        "0045b7e4 test eax, eax",
        "0045b7e6 mov dword ptr [esp + 0x20], eax",
        "0045b7ea je 0x45b855",
        "0045b7ec mov cl, byte ptr [eax + 1]",
        "0045b7ef test cl, cl",
        "0045b7f1 je 0x45b855",
        "0045b7f3 mov ecx, dword ptr [edi + 0x210]",
        "0045b7f9 mov eax, dword ptr [esp + 0x18]",
        "0045b7fd mov eax, dword ptr [eax + ebx*4 + 4]",
        "0045b801 add eax, ecx",
        "0045b803 add eax, ebx",
        "0045b805 lea edx, [esi + esi*4]",
        "0045b808 lea ebp, [ebp + edx*8]",
        "0045b80c cdq",
        "0045b80d idiv ecx",
        "0045b80f movsx eax, byte ptr [ebp + 1]",
        "0045b813 add edx, ecx",
        "0045b815 add eax, edx",
        "0045b817 cdq",
        "0045b818 idiv ecx",
        "0045b81a mov eax, dword ptr [edi + esi*4 + 0x60]",
        "0045b81e test eax, eax",
        "0045b820 je 0x45b835",
        "0045b822 cmp edx, eax",
        "0045b824 jl 0x45b835",
        "0045b826 mov esi, eax",
        "0045b828 mov eax, edx",
        "0045b82a lea ecx, [esi - 1]",
        "0045b82d cdq",
        "0045b82e idiv ecx",
        "0045b830 sub esi, edx",
        "0045b832 dec esi",
        "0045b833 mov edx, esi",
        "0045b835 mov eax, dword ptr [esp + 0x20]",
        "0045b839 mov ecx, dword ptr [eax + 0x3c]",
        "0045b83c mov eax, dword ptr [eax + 0x38]",
        "0045b83f imul ecx, edx",
        "0045b842 movsx edx, word ptr [ebp + 2]",
        "0045b846 pop esi",
        "0045b847 pop ebp",
        "0045b848 add ecx, edx",
        "0045b84a mov edx, dword ptr [eax + 0x24]",
        "0045b84d mov eax, dword ptr [edx + ecx*4]",
        "0045b850 pop ebx",
        "0045b851 pop edi",
        "0045b852 ret 0x10"
      ]
    },
    "record_storage1": {
      "source": "client",
      "va": 4314024,
      "hex": "3c0175140fb64c241169c9f80100008dac19505c0000eb32",
      "asm": [
        "0041d3a8 cmp al, 1",
        "0041d3aa jne 0x41d3c0",
        "0041d3ac movzx ecx, byte ptr [esp + 0x11]",
        "0041d3b1 imul ecx, ecx, 0x1f8",
        "0041d3b7 lea ebp, [ecx + ebx + 0x5c50]",
        "0041d3be jmp 0x41d3f2"
      ]
    },
    "record_sex_variant_aux": {
      "source": "client",
      "va": 4314243,
      "hex": "8a4c242d8a54242e888524010000668b44242f888d40010000668b4c2431889508010000668b542433668985420100008a44246b66898d440100008b4c246c6a0066899546010000888525010000",
      "asm": [
        "0041d483 mov cl, byte ptr [esp + 0x2d]",
        "0041d487 mov dl, byte ptr [esp + 0x2e]",
        "0041d48b mov byte ptr [ebp + 0x124], al",
        "0041d491 mov ax, word ptr [esp + 0x2f]",
        "0041d496 mov byte ptr [ebp + 0x140], cl",
        "0041d49c mov cx, word ptr [esp + 0x31]",
        "0041d4a1 mov byte ptr [ebp + 0x108], dl",
        "0041d4a7 mov dx, word ptr [esp + 0x33]",
        "0041d4ac mov word ptr [ebp + 0x142], ax",
        "0041d4b3 mov al, byte ptr [esp + 0x6b]",
        "0041d4b7 mov word ptr [ebp + 0x144], cx",
        "0041d4be mov ecx, dword ptr [esp + 0x6c]",
        "0041d4c2 push 0",
        "0041d4c4 mov word ptr [ebp + 0x146], dx",
        "0041d4cb mov byte ptr [ebp + 0x125], al"
      ]
    },
    "pocket_grid": {
      "source": "client",
      "va": 4654882,
      "hex": "8a442414024424133c140f83a70100000fb6c08944242069c0f80100008a88dc73890084c9894424280f840b0100000fb790a2748900a1200f55006bd2348b0db0329f018a9a9e268a008b7028688f000000e82702fdff8b90000100008b880801000003ca8b900c0100008d7c29018b88040100008b44241c03d185f68d6c02010f84b30000008b4424288a88c874890084c975690fb788a27489006bc9346683b9aa268a00008a88e5748900742384c9760b0fb6d368c073000052eb65e8c680080099b9ffff0000f7f9520fb6d352eb5184c9760b0fb6c368c073000050eb420fb6cb516a006a006a008bcee87caffeff5055578bcee83269feffeb3c0fb790a27489006bd2346683baaa268a000074080fb6c36a1f50eb090fb6cb68007c0000516a006a008bce6a00e83eaffeff50558bce57e87464feff",
      "asm": [
        "00470722 mov al, byte ptr [esp + 0x14]",
        "00470726 add al, byte ptr [esp + 0x13]",
        "0047072a cmp al, 0x14",
        "0047072c jae 0x4708d9",
        "00470732 movzx eax, al",
        "00470735 mov dword ptr [esp + 0x20], eax",
        "00470739 imul eax, eax, 0x1f8",
        "0047073f mov cl, byte ptr [eax + 0x8973dc]",
        "00470745 test cl, cl",
        "00470747 mov dword ptr [esp + 0x28], eax",
        "0047074b je 0x47085c",
        "00470751 movzx edx, word ptr [eax + 0x8974a2]",
        "00470758 mov eax, dword ptr [0x550f20]",
        "0047075d imul edx, edx, 0x34",
        "00470760 mov ecx, dword ptr [0x19f32b0]",
        "00470766 mov bl, byte ptr [edx + 0x8a269e]",
        "0047076c mov esi, dword ptr [eax + 0x28]",
        "0047076f push 0x8f",
        "00470774 call 0x4409a0",
        "00470779 mov edx, dword ptr [eax + 0x100]",
        "0047077f mov ecx, dword ptr [eax + 0x108]",
        "00470785 add ecx, edx",
        "00470787 mov edx, dword ptr [eax + 0x10c]",
        "0047078d lea edi, [ecx + ebp + 1]",
        "00470791 mov ecx, dword ptr [eax + 0x104]",
        "00470797 mov eax, dword ptr [esp + 0x1c]",
        "0047079b add edx, ecx",
        "0047079d test esi, esi",
        "0047079f lea ebp, [edx + eax + 1]",
        "004707a3 je 0x47085c",
        "004707a9 mov eax, dword ptr [esp + 0x28]",
        "004707ad mov cl, byte ptr [eax + 0x8974c8]",
        "004707b3 test cl, cl",
        "004707b5 jne 0x470820",
        "004707b7 movzx ecx, word ptr [eax + 0x8974a2]",
        "004707be imul ecx, ecx, 0x34",
        "004707c1 cmp word ptr [ecx + 0x8a26aa], 0",
        "004707c9 mov cl, byte ptr [eax + 0x8974e5]",
        "004707cf je 0x4707f4",
        "004707d1 test cl, cl",
        "004707d3 jbe 0x4707e0",
        "004707d5 movzx edx, bl",
        "004707d8 push 0x73c0",
        "004707dd push edx",
        "004707de jmp 0x470845",
        "004707e0 call 0x4f88ab",
        "004707e5 cdq",
        "004707e6 mov ecx, 0xffff",
        "004707eb idiv ecx",
        "004707ed push edx",
        "004707ee movzx edx, bl",
        "004707f1 push edx",
        "004707f2 jmp 0x470845",
        "004707f4 test cl, cl",
        "004707f6 jbe 0x470803",
        "004707f8 movzx eax, bl",
        "004707fb push 0x73c0",
        "00470800 push eax",
        "00470801 jmp 0x470845",
        "00470803 movzx ecx, bl",
        "00470806 push ecx",
        "00470807 push 0",
        "00470809 push 0",
        "0047080b push 0",
        "0047080d mov ecx, esi",
        "0047080f call 0x45b790",
        "00470814 push eax",
        "00470815 push ebp",
        "00470816 push edi",
        "00470817 mov ecx, esi",
        "00470819 call 0x457150",
        "0047081e jmp 0x47085c",
        "00470820 movzx edx, word ptr [eax + 0x8974a2]",
        "00470827 imul edx, edx, 0x34",
        "0047082a cmp word ptr [edx + 0x8a26aa], 0",
        "00470832 je 0x47083c",
        "00470834 movzx eax, bl",
        "00470837 push 0x1f",
        "00470839 push eax",
        "0047083a jmp 0x470845",
        "0047083c movzx ecx, bl",
        "0047083f push 0x7c00",
        "00470844 push ecx",
        "00470845 push 0",
        "00470847 push 0",
        "00470849 mov ecx, esi",
        "0047084b push 0",
        "0047084d call 0x45b790",
        "00470852 push eax",
        "00470853 push ebp",
        "00470854 mov ecx, esi",
        "00470856 push edi",
        "00470857 call 0x456cd0"
      ]
    },
    "portrait_color_and_draw": {
      "source": "client",
      "va": 4653062,
      "hex": "a1100f55008b70288a850801000003fa03d93c017566668b85e20000000fb7c80fb7d06bc9346bd2346683b9aa268a00000fb7829c268a008bce74206a1f506a006a006a00e840b7feff50538d4f01518bcee8736cfeffe98600000068007c0000506a006a006a00e81db7feff50538d4f01518bcee8506cfeffeb6633c0668b85e20000000fb7d06bd2346683baaa268a0000894424247421e80788080099b9ffff0000f7f98bce520fb75424286bd2340fb7829c268a00eb840fb7d06bd2340fb7829c268a00506a006a006a008bcee8b5b6feff50538d4f01518bcee86870feff",
      "asm": [
        "00470006 mov eax, dword ptr [0x550f10]",
        "0047000b mov esi, dword ptr [eax + 0x28]",
        "0047000e mov al, byte ptr [ebp + 0x108]",
        "00470014 add edi, edx",
        "00470016 add ebx, ecx",
        "00470018 cmp al, 1",
        "0047001a jne 0x470082",
        "0047001c mov ax, word ptr [ebp + 0xe2]",
        "00470023 movzx ecx, ax",
        "00470026 movzx edx, ax",
        "00470029 imul ecx, ecx, 0x34",
        "0047002c imul edx, edx, 0x34",
        "0047002f cmp word ptr [ecx + 0x8a26aa], 0",
        "00470037 movzx eax, word ptr [edx + 0x8a269c]",
        "0047003e mov ecx, esi",
        "00470040 je 0x470062",
        "00470042 push 0x1f",
        "00470044 push eax",
        "00470045 push 0",
        "00470047 push 0",
        "00470049 push 0",
        "0047004b call 0x45b790",
        "00470050 push eax",
        "00470051 push ebx",
        "00470052 lea ecx, [edi + 1]",
        "00470055 push ecx",
        "00470056 mov ecx, esi",
        "00470058 call 0x456cd0",
        "0047005d jmp 0x4700e8",
        "00470062 push 0x7c00",
        "00470067 push eax",
        "00470068 push 0",
        "0047006a push 0",
        "0047006c push 0",
        "0047006e call 0x45b790",
        "00470073 push eax",
        "00470074 push ebx",
        "00470075 lea ecx, [edi + 1]",
        "00470078 push ecx",
        "00470079 mov ecx, esi",
        "0047007b call 0x456cd0",
        "00470080 jmp 0x4700e8",
        "00470082 xor eax, eax",
        "00470084 mov ax, word ptr [ebp + 0xe2]",
        "0047008b movzx edx, ax",
        "0047008e imul edx, edx, 0x34",
        "00470091 cmp word ptr [edx + 0x8a26aa], 0",
        "00470099 mov dword ptr [esp + 0x24], eax",
        "0047009d je 0x4700c0",
        "0047009f call 0x4f88ab",
        "004700a4 cdq",
        "004700a5 mov ecx, 0xffff",
        "004700aa idiv ecx",
        "004700ac mov ecx, esi",
        "004700ae push edx",
        "004700af movzx edx, word ptr [esp + 0x28]",
        "004700b4 imul edx, edx, 0x34",
        "004700b7 movzx eax, word ptr [edx + 0x8a269c]",
        "004700be jmp 0x470044",
        "004700c0 movzx edx, ax",
        "004700c3 imul edx, edx, 0x34",
        "004700c6 movzx eax, word ptr [edx + 0x8a269c]",
        "004700cd push eax",
        "004700ce push 0",
        "004700d0 push 0",
        "004700d2 push 0",
        "004700d4 mov ecx, esi",
        "004700d6 call 0x45b790",
        "004700db push eax",
        "004700dc push ebx",
        "004700dd lea ecx, [edi + 1]",
        "004700e0 push ecx",
        "004700e1 mov ecx, esi",
        "004700e3 call 0x457150"
      ]
    },
    "sex_badge_independent": {
      "source": "client",
      "va": 4653405,
      "hex": "0fb695400100008b0db0329f0183c27052e82d08fdffc68019010000010fb685400100008b0db0329f0183f00183c07050e80d08fdffc6801901000000",
      "asm": [
        "0047015d movzx edx, byte ptr [ebp + 0x140]",
        "00470164 mov ecx, dword ptr [0x19f32b0]",
        "0047016a add edx, 0x70",
        "0047016d push edx",
        "0047016e call 0x4409a0",
        "00470173 mov byte ptr [eax + 0x119], 1",
        "0047017a movzx eax, byte ptr [ebp + 0x140]",
        "00470181 mov ecx, dword ptr [0x19f32b0]",
        "00470187 xor eax, 1",
        "0047018a add eax, 0x70",
        "0047018d push eax",
        "0047018e call 0x4409a0",
        "00470193 mov byte ptr [eax + 0x119], 0"
      ]
    },
    "tint_unpack": {
      "source": "client",
      "va": 4549862,
      "hex": "8b4424408bd0668bd8c1ea0566c1eb0a80e21f241f85ed897c2424885c2440885424138844243c",
      "asm": [
        "00456ce6 mov eax, dword ptr [esp + 0x40]",
        "00456cea mov edx, eax",
        "00456cec mov bx, ax",
        "00456cef shr edx, 5",
        "00456cf2 shr bx, 0xa",
        "00456cf6 and dl, 0x1f",
        "00456cf9 and al, 0x1f",
        "00456cfb test ebp, ebp",
        "00456cfd mov dword ptr [esp + 0x24], edi",
        "00456d01 mov byte ptr [esp + 0x40], bl",
        "00456d05 mov byte ptr [esp + 0x13], dl",
        "00456d09 mov byte ptr [esp + 0x3c], al"
      ]
    },
    "tint_rgb555_loop": {
      "source": "client",
      "va": 4550512,
      "hex": "8b4424148a008b542418241f660fb6f8b84308218483c1020fafd70fb7daf7eb03d3c1fa048bc2c1e81f03c28b54241c0fafd7660fb6d80fb7d28954242cb843082184f7ea0354242cc1fa048bc2c1e81f03c2660fb6d08b4424200fafc70fb7f8c1e3050bdab843082184f7ef03d7c1fa048bc2c1e81f03c2660fb6d08b442438c1e3050bda668959fe",
      "asm": [
        "00456f70 mov eax, dword ptr [esp + 0x14]",
        "00456f74 mov al, byte ptr [eax]",
        "00456f76 mov edx, dword ptr [esp + 0x18]",
        "00456f7a and al, 0x1f",
        "00456f7c movzx di, al",
        "00456f80 mov eax, 0x84210843",
        "00456f85 add ecx, 2",
        "00456f88 imul edx, edi",
        "00456f8b movzx ebx, dx",
        "00456f8e imul ebx",
        "00456f90 add edx, ebx",
        "00456f92 sar edx, 4",
        "00456f95 mov eax, edx",
        "00456f97 shr eax, 0x1f",
        "00456f9a add eax, edx",
        "00456f9c mov edx, dword ptr [esp + 0x1c]",
        "00456fa0 imul edx, edi",
        "00456fa3 movzx bx, al",
        "00456fa7 movzx edx, dx",
        "00456faa mov dword ptr [esp + 0x2c], edx",
        "00456fae mov eax, 0x84210843",
        "00456fb3 imul edx",
        "00456fb5 add edx, dword ptr [esp + 0x2c]",
        "00456fb9 sar edx, 4",
        "00456fbc mov eax, edx",
        "00456fbe shr eax, 0x1f",
        "00456fc1 add eax, edx",
        "00456fc3 movzx dx, al",
        "00456fc7 mov eax, dword ptr [esp + 0x20]",
        "00456fcb imul eax, edi",
        "00456fce movzx edi, ax",
        "00456fd1 shl ebx, 5",
        "00456fd4 or ebx, edx",
        "00456fd6 mov eax, 0x84210843",
        "00456fdb imul edi",
        "00456fdd add edx, edi",
        "00456fdf sar edx, 4",
        "00456fe2 mov eax, edx",
        "00456fe4 shr eax, 0x1f",
        "00456fe7 add eax, edx",
        "00456fe9 movzx dx, al",
        "00456fed mov eax, dword ptr [esp + 0x38]",
        "00456ff1 shl ebx, 5",
        "00456ff4 or ebx, edx",
        "00456ff6 mov word ptr [ecx - 2], bx"
      ]
    },
    "SetSex": {
      "source": "server",
      "va": 134817651,
      "hex": "c6462901c70424640000000fb6dbe87ad5feff83c00139d87704c6462900",
      "asm": [
        "8092773:      \tmov\tbyte ptr [esi + 0x29], 0x1",
        "8092777:      \tmov\tdword ptr [esp], 0x64",
        "809277e:      \tmovzx\tebx, bl",
        "8092781:      \tcall\t0x807fd00 <GetRandom(unsigned int)>",
        "8092786:      \tadd\teax, 0x1",
        "8092789:      \tcmp\teax, ebx",
        "809278b:      \tja\t0x8092791 <XHENCH_INFO::SetSex(unsigned char)+0x31>",
        "809278d:      \tmov\tbyte ptr [esi + 0x29], 0x0"
      ]
    },
    "packet_sex_variant": {
      "source": "server",
      "va": 134828641,
      "hex": "0fb6462988431d0fb6462a88431e",
      "asm": [
        "8095261:      \tmovzx\teax, byte ptr [esi + 0x29]",
        "8095265:      \tmov\tbyte ptr [ebx + 0x1d], al",
        "8095268:      \tmovzx\teax, byte ptr [esi + 0x2a]",
        "809526c:      \tmov\tbyte ptr [ebx + 0x1e], al"
      ]
    },
    "packet_aux91": {
      "source": "server",
      "va": 134828820,
      "hex": "0fb6465288435b",
      "asm": [
        "8095314:      \tmovzx\teax, byte ptr [esi + 0x52]",
        "8095318:      \tmov\tbyte ptr [ebx + 0x5b], al"
      ]
    },
    "ground_variant_source": {
      "source": "server",
      "va": 135091808,
      "hex": "0fb64f560fb7573a0fb65f02",
      "asm": [
        "80d5660:      \tmovzx\tecx, byte ptr [edi + 0x56]",
        "80d5664:      \tmovzx\tedx, word ptr [edi + 0x3a]",
        "80d5668:      \tmovzx\tebx, byte ptr [edi + 0x2]"
      ]
    }
  },
  "data": {
    "loader_table": {
      "va": 4568876,
      "hex": "b0ae4500bbae4500c6ae450050b1450081b04500e8b04500f0b04500fbb04500d1ae4500f8ae450024af450004b0450026b1450019af450003af45000eaf4500a4b14500c8b14500efb14500a5ae450050b14500a1af45006cb24500"
    },
    "icon_formats": {
      "va": 5362308,
      "hex": "6669253033642e696e6100006974253033642e696e610000"
    }
  },
  "monster_rows": {
    "419": [
      "419",
      "雪地狮",
      "537",
      "279",
      "2",
      "106",
      "8",
      "267000",
      "0",
      "0",
      "2",
      "0",
      "5030"
    ],
    "420": [
      "420",
      "诡异木偶",
      "539",
      "284",
      "6",
      "110",
      "8",
      "291000",
      "0",
      "0",
      "2",
      "0",
      "5034"
    ],
    "543": [
      "543",
      "卡鲁昆",
      "124",
      "124",
      "0",
      "10",
      "2",
      "550",
      "0",
      "0",
      "2",
      "0",
      "0"
    ],
    "1318": [
      "1318",
      "樱子",
      "766",
      "357",
      "1",
      "200",
      "8",
      "100",
      "0",
      "0",
      "2",
      "0",
      "5030"
    ],
    "2034": [
      "2034",
      "异次元波伊",
      "735",
      "298",
      "6",
      "200",
      "8",
      "100",
      "817",
      "0",
      "2",
      "0",
      "5010"
    ],
    "2035": [
      "2035",
      "异次元简",
      "731",
      "296",
      "7",
      "200",
      "8",
      "100",
      "817",
      "0",
      "2",
      "0",
      "5025"
    ]
  },
  "it001": {
    "header_hex": "01000010010000000000000069743030310031202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722032202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722033202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722034202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722035202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722036202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722037202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722038202820696d61676520bef8c0bd202900000000000000000000000000000000000000000000000000000000180000000000000000000000000000000000000000000000000000000000000003000000010000000000000000000000000000000000000000000000000000000000000000000000",
    "frame_count": 24,
    "strides": [
      24,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "banks": [
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "references": [
      {
        "action": 0,
        "step": 0,
        "frame": 0,
        "ina_offset": 496,
        "ina_record_hex": "ffffffffffffffffffff000000000000002000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff0000000000",
        "an": {
          "offset": 4,
          "header_hex": "040004001e001e00ae080000",
          "x": 4,
          "y": 4,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "20ccb958bcf3c775a2b40c7d099cccd279e19c45c524a5b305a1d4d178d06648",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 1,
        "frame": 1,
        "ina_offset": 570,
        "ina_record_hex": "ffffffffffffffffffff000100000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 2238,
          "header_hex": "040006001e001e00ae080000",
          "x": 4,
          "y": 6,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "eef6b3372a8d8593a1157e4f4ad1e68ba88d719b4c1b269e7f7e434b1427044a",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 2,
        "frame": 2,
        "ina_offset": 644,
        "ina_record_hex": "ffffffffffffffffffff000200000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 4472,
          "header_hex": "040004001e001e00ae080000",
          "x": 4,
          "y": 4,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "b6b670bda37c7e48f6eaa8afaa8cf81c93a20534b453705e9e8a05f544398aef",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 3,
        "frame": 3,
        "ina_offset": 718,
        "ina_record_hex": "ffffffffffffffffffff000300000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 6706,
          "header_hex": "060003001e001e00ae080000",
          "x": 6,
          "y": 3,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "d16ec4a77db34498ce10fd40b52d0f43d3b3976bfb5c44be9de324614dcdb975",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 4,
        "frame": 4,
        "ina_offset": 792,
        "ina_record_hex": "ffffffffffffffffffff000400000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 8940,
          "header_hex": "060005001e001e00ae080000",
          "x": 6,
          "y": 5,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "388b0be496a4014c5d33294e08e4920e58d6c79b9a790e67cd37f9be382d64c8",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 5,
        "frame": 5,
        "ina_offset": 866,
        "ina_record_hex": "ffffffffffffffffffff000500000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 11174,
          "header_hex": "060005001e001e00ae080000",
          "x": 6,
          "y": 5,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "824dbcfba696834046ebd2130088e9c0a642d1fc56864a6503c701faa3820810",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 6,
        "frame": 6,
        "ina_offset": 940,
        "ina_record_hex": "ffffffffffffffffffff000600000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 13408,
          "header_hex": "040005001e001e00ae080000",
          "x": 4,
          "y": 5,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "3e4f38bd5aa716e64066e784ba7f876c07aa5a60796ddb37ccd2bfc9eaf5f590",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 7,
        "frame": 7,
        "ina_offset": 1014,
        "ina_record_hex": "ffffffffffffffffffff000700000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 15642,
          "header_hex": "050005001e001e00ae080000",
          "x": 5,
          "y": 5,
          "w": 30,
          "h": 30
        },
        "payload_sha256": "7c3866b975363b5d414eb0e6cdcf371dd8330d96b50a07eab78bbc7cb34929a7",
        "opaque_pixels": 900,
        "rgb555_grayscale": false
      },
      {
        "action": 1,
        "step": 0,
        "frame": 8,
        "ina_offset": 1100,
        "ina_record_hex": "ffffffffffffffffffff000800000000002000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff0000000000",
        "an": {
          "offset": 17876,
          "header_hex": "0400040020001f00ae060000",
          "x": 4,
          "y": 4,
          "w": 32,
          "h": 31
        },
        "payload_sha256": "a55b71017e6c014ee65ea003cce60f2c77f5d2852b88e5edaa6dde51c0211e42",
        "opaque_pixels": 616,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 1,
        "frame": 9,
        "ina_offset": 1174,
        "ina_record_hex": "ffffffffffffffffffff000900000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 19598,
          "header_hex": "050008001f001900cc050000",
          "x": 5,
          "y": 8,
          "w": 31,
          "h": 25
        },
        "payload_sha256": "6b47d3969cd0dc7aec039bed5d3b53811b0756a6b1d412fff02ddec3feffc0bb",
        "opaque_pixels": 554,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 2,
        "frame": 10,
        "ina_offset": 1248,
        "ina_record_hex": "ffffffffffffffffffff000a00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 21094,
          "header_hex": "060006001f001e0082060000",
          "x": 6,
          "y": 6,
          "w": 31,
          "h": 30
        },
        "payload_sha256": "0563f0293948e5edd0c39b9a2b48a4bc8b56ee8a21bc07ed97a561f5d300d790",
        "opaque_pixels": 610,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 3,
        "frame": 11,
        "ina_offset": 1322,
        "ina_record_hex": "ffffffffffffffffffff000b00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 22772,
          "header_hex": "080005001e001d00da050000",
          "x": 8,
          "y": 5,
          "w": 30,
          "h": 29
        },
        "payload_sha256": "87b28f2df6a398482f00ab6fa286e076028f6733308c69d0784e40e815250644",
        "opaque_pixels": 536,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 4,
        "frame": 12,
        "ina_offset": 1396,
        "ina_record_hex": "ffffffffffffffffffff000c00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 24282,
          "header_hex": "0300080023001a00fa050000",
          "x": 3,
          "y": 8,
          "w": 35,
          "h": 26
        },
        "payload_sha256": "8b8132e88bab1ada56a17f127f8c285e3c2ec4998f6167514c882f0e06e7748d",
        "opaque_pixels": 576,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 5,
        "frame": 13,
        "ina_offset": 1470,
        "ina_record_hex": "ffffffffffffffffffff000d00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 25824,
          "header_hex": "070004001e001f00c6060000",
          "x": 7,
          "y": 4,
          "w": 30,
          "h": 31
        },
        "payload_sha256": "f4e2c941ffd3aa8b14b6dc6c8703f1aafb1e61b402ba7a9e0e092156ed0883b2",
        "opaque_pixels": 649,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 6,
        "frame": 14,
        "ina_offset": 1544,
        "ina_record_hex": "ffffffffffffffffffff000e00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 27570,
          "header_hex": "080007001b0019003e050000",
          "x": 8,
          "y": 7,
          "w": 27,
          "h": 25
        },
        "payload_sha256": "6f528c41cc3d2b91654e8eb2981b3c395fc6ac7f77221b0984c7da8c08996c8a",
        "opaque_pixels": 495,
        "rgb555_grayscale": true
      },
      {
        "action": 1,
        "step": 7,
        "frame": 15,
        "ina_offset": 1618,
        "ina_record_hex": "ffffffffffffffffffff000f00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 28924,
          "header_hex": "070006001d001c003a060000",
          "x": 7,
          "y": 6,
          "w": 29,
          "h": 28
        },
        "payload_sha256": "53416557b19e0e8c090c66d625a29d09f5d6d72d12426903d80e2277a1b58736",
        "opaque_pixels": 597,
        "rgb555_grayscale": true
      },
      {
        "action": 2,
        "step": 0,
        "frame": 16,
        "ina_offset": 1704,
        "ina_record_hex": "ffffffffffffffffffff001000000000002000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff000000000000ffff0000000000",
        "an": {
          "offset": 30530,
          "header_hex": "040004001f001f0084060000",
          "x": 4,
          "y": 4,
          "w": 31,
          "h": 31
        },
        "payload_sha256": "05d07432db835742da20e227b7297ff76d60b52089eb45d007e3b10a59f4c4a6",
        "opaque_pixels": 598,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 1,
        "frame": 17,
        "ina_offset": 1778,
        "ina_record_hex": "ffffffffffffffffffff001100000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 32210,
          "header_hex": "0400060020001c0084060000",
          "x": 4,
          "y": 6,
          "w": 32,
          "h": 28
        },
        "payload_sha256": "e34699bd70e2b3aaac20a47387c397b5b714a58a4d0cd9d75f277f065b24af1d",
        "opaque_pixels": 625,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 2,
        "frame": 18,
        "ina_offset": 1852,
        "ina_record_hex": "ffffffffffffffffffff001200000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 33890,
          "header_hex": "040004001f001f0078060000",
          "x": 4,
          "y": 4,
          "w": 31,
          "h": 31
        },
        "payload_sha256": "a1910326584e1b9e6746f94c4e9255ed798cd6406a355f9f631b876ad60ea261",
        "opaque_pixels": 589,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 3,
        "frame": 19,
        "ina_offset": 1926,
        "ina_record_hex": "ffffffffffffffffffff001300000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 35558,
          "header_hex": "060003001e002000b6060000",
          "x": 6,
          "y": 3,
          "w": 30,
          "h": 32
        },
        "payload_sha256": "9bdc118f0b188a621a53d079930ab76417ec5ccd2c4deb70de1e1db374e9abf6",
        "opaque_pixels": 631,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 4,
        "frame": 20,
        "ina_offset": 2000,
        "ina_record_hex": "ffffffffffffffffffff001400000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 37288,
          "header_hex": "0500050020001e002c060000",
          "x": 5,
          "y": 5,
          "w": 32,
          "h": 30
        },
        "payload_sha256": "24772b192f08c1c5f075ec09b3fd318ba072781e0afcd89000bfc027c6ed055d",
        "opaque_pixels": 576,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 5,
        "frame": 21,
        "ina_offset": 2074,
        "ina_record_hex": "ffffffffffffffffffff001500000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 38880,
          "header_hex": "080005001c001f003e060000",
          "x": 8,
          "y": 5,
          "w": 28,
          "h": 31
        },
        "payload_sha256": "0c59b802a190fe4e47002d695aec568fbcaaf64f2b4c277d64f9599678997d78",
        "opaque_pixels": 581,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 6,
        "frame": 22,
        "ina_offset": 2148,
        "ina_record_hex": "ffffffffffffffffffff001600000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 40490,
          "header_hex": "070008001a0019004a050000",
          "x": 7,
          "y": 8,
          "w": 26,
          "h": 25
        },
        "payload_sha256": "2b2a604abcef3627ed0110bfc018596bfe1c375a0c9ffec909215f859d9a09d8",
        "opaque_pixels": 501,
        "rgb555_grayscale": false
      },
      {
        "action": 2,
        "step": 7,
        "frame": 23,
        "ina_offset": 2222,
        "ina_record_hex": "ffffffffffffffffffff001700000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 41856,
          "header_hex": "070006001b001c0000060000",
          "x": 7,
          "y": 6,
          "w": 27,
          "h": 28
        },
        "payload_sha256": "d0951fc58276a5e04ffffdf751627a4a26fd7a50309051050b946d3c1e3b1314",
        "opaque_pixels": 568,
        "rgb555_grayscale": false
      }
    ]
  },
  "fi001": {
    "header_hex": "01000010010000000000000066693030310031202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722032202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722033202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722034202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722035202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722036202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722037202820696d61676520bef8c0bd2029000000000000000000000000000000000000000000000000000000004c617965722038202820696d61676520bef8c0bd202900000000000000000000000000000000000000000000000000000000370200000000000000000000000000000000000000000000000000000000000001000000010000000000000000000000000000000000000000000000000000000000000000000000",
    "frame_count": 567,
    "strides": [
      567,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "banks": [
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "references": [
      {
        "action": 0,
        "step": 124,
        "frame": 124,
        "ina_offset": 9672,
        "ina_record_hex": "ffffffffffffffffffff007c00000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 384056,
          "header_hex": "ecffecff28002800120c0000",
          "x": -20,
          "y": -20,
          "w": 40,
          "h": 40
        },
        "payload_sha256": "31def3476f71a420c29c3cc1caeaed1d919c91673dc9205f8c4e58e734bcf205",
        "opaque_pixels": 1264,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 279,
        "frame": 279,
        "ina_offset": 21142,
        "ina_record_hex": "ffffffffffffffffffff001701000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 845440,
          "header_hex": "ecffecff28002800fc090000",
          "x": -20,
          "y": -20,
          "w": 40,
          "h": 40
        },
        "payload_sha256": "e888be6cfd02068c2305dd3d60f6de865e3557ddd5c7db402b5d66dc6dfffc93",
        "opaque_pixels": 979,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 284,
        "frame": 284,
        "ina_offset": 21512,
        "ina_record_hex": "ffffffffffffffffffff001c01000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 859010,
          "header_hex": "ecffecff280028000a0a0000",
          "x": -20,
          "y": -20,
          "w": 40,
          "h": 40
        },
        "payload_sha256": "c7b771ae2ad95ddbb1e08b9673e0c189dad10c37eb4c320140c70a6001a00672",
        "opaque_pixels": 959,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 357,
        "frame": 357,
        "ina_offset": 26914,
        "ina_record_hex": "ffffffffffffffffffff006501000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 1052906,
          "header_hex": "ecffecff28002800460c0000",
          "x": -20,
          "y": -20,
          "w": 40,
          "h": 40
        },
        "payload_sha256": "4836657ca762086b4656e3b01b80320958fa19991a99f8328b07e17fbb1af597",
        "opaque_pixels": 1173,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 298,
        "frame": 298,
        "ina_offset": 22548,
        "ina_record_hex": "ffffffffffffffffffff002a01000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 894940,
          "header_hex": "ecffecff280028002e0b0000",
          "x": -20,
          "y": -20,
          "w": 40,
          "h": 40
        },
        "payload_sha256": "589e272d166b214b89483377b6d4f15157edd86a65ecb0ac33b94140e2e5927f",
        "opaque_pixels": 1117,
        "rgb555_grayscale": false
      },
      {
        "action": 0,
        "step": 296,
        "frame": 296,
        "ina_offset": 22400,
        "ina_record_hex": "ffffffffffffffffffff002801000000002001ffff000000000002ffff000000000003ffff000000000004ffff000000000005ffff000000000006ffff000000000007ffff0000000000",
        "an": {
          "offset": 889592,
          "header_hex": "ecffecff28002800200a0000",
          "x": -20,
          "y": -20,
          "w": 40,
          "h": 40
        },
        "payload_sha256": "8b79b65552a7cea11727cc953c8fd24b795e637ff0513ca77bee738613cafda2",
        "opaque_pixels": 994,
        "rgb555_grayscale": false
      }
    ]
  }
}
''')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def an_frames(data):
    count, = struct.unpack_from('<I', data)
    require(count < 10000, 'Unbounded AN frame count')
    pos, frames = 4, []
    for _ in range(count):
        start = pos
        if data[pos:pos + 2] == b'\x30\x75':
            frames.append(None)
            pos += 2
            continue
        x, y, w, h, size = struct.unpack_from('<hhHHI', data, pos)
        require(w > 0 and h > 0 and w * h <= 1000000, 'Invalid frame extent')
        pos += 12
        require(pos + size <= len(data), 'Truncated AN payload')
        frames.append({'offset': start, 'header_hex': data[start:pos].hex(),
                       'x': x, 'y': y, 'w': w, 'h': h,
                       'payload': data[pos:pos + size]})
        pos += size
    require(pos == len(data), 'Unexpected AN tail')
    return frames


def pixels(frame):
    """Finite ordinary RGB555 AN decoder, independent of config-writing decode.py."""
    data, w, h = frame['payload'], frame['w'], frame['h']
    pos, x, y, result = 2, 0, 0, []
    while pos < len(data):
        op, = struct.unpack_from('<H', data, pos)
        pos += 2
        if op == 0:
            skip, = struct.unpack_from('<H', data, pos)
            pos += 2
            x += skip
        elif op == 65535:
            width, = struct.unpack_from('<H', data, pos)
            pos += 2
            require(x == width == w, 'AN scanline width mismatch')
            x, y = 0, y + 1
        else:
            require(y < h and x + op <= w, 'AN pixel outside extent')
            for value in struct.unpack_from('<' + 'H' * op, data, pos):
                result.append((x, y, value))
                x += 1
            pos += 2 * op
    require(pos == len(data) and y == h, 'AN scanline count mismatch')
    return result


def selected_metadata(ina_data, an_data, indices):
    ina = parse_ina_bytes(ina_data)
    require(ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0], 'Unexpected layers')
    require(ina['directions'] == 1, 'Unexpected direction count')
    frames = an_frames(an_data)
    result = {'header_hex': ina_data[:484].hex(), 'frame_count': len(frames),
              'strides': ina['strides'], 'banks': ina['banks'], 'references': []}
    for action_id, step in indices:
        action = next(a for a in ina['actions'] if a['id'] == action_id)
        rec = action['steps'][step]
        layer = rec['layers'][0]
        require(action['direction_offsets'] == [0] and layer['rotation'] == 0,
                'Unexpected orientation')
        idx = layer['frame']
        require(0 <= idx < len(frames) and frames[idx] is not None, 'Missing icon frame')
        f = frames[idx]
        px = pixels(f)
        result['references'].append({
            'action': action_id, 'step': step, 'frame': idx,
            'ina_offset': rec['offset'], 'ina_record_hex': ina_data[rec['offset']:rec['offset'] + 74].hex(),
            'an': {k: v for k, v in f.items() if k != 'payload'},
            'payload_sha256': digest(f['payload']), 'opaque_pixels': len(px),
            'rgb555_grayscale': all((v >> 10 & 31) == (v >> 5 & 31) == (v & 31) for _, _, v in px),
        })
    return result


def capture(client_root, client_asm, server, server_asm):
    """Read only the named, finite source set. Used by full-source comparison."""
    paths = {'client': client_root / 'MixMaster.exe', 'client_asm': client_asm,
             'server': server, 'server_asm': server_asm,
             'monster.sct': client_root / 'data/script/monster.sct'}
    for name in ('it001', 'fi001'):
        for ext in ('ina', 'an'):
            paths[name + '.' + ext] = client_root / 'data/sprite' / (name + '.' + ext)
    data = {name: path.read_bytes() for name, path in paths.items()}
    result = {'source_sha256': {name: digest(value) for name, value in data.items()}, 'code': {}, 'data': {}}
    for source, blocks in [('client', CLIENT_BLOCKS), ('server', SERVER_BLOCKS)]:
        asm_lines = data[source + '_asm'].decode().splitlines()
        for name, (start, end) in blocks.items():
            selected = []
            for line in asm_lines:
                token = line.strip().split(' ', 1)[0].rstrip(':')
                try:
                    va = int(token, 16)
                except ValueError:
                    continue
                if start <= va < end:
                    selected.append(line.strip())
            result['code'][name] = {'source': source, 'va': start,
                                    'hex': virtual_read(data[source], start, end - start).hex(),
                                    'asm': selected}
    for name, (va, size) in DATA_BLOCKS.items():
        result['data'][name] = {'va': va, 'hex': virtual_read(data['client'], va, size).hex()}
    rows = [r.split('\t') for r in crypt(data['monster.sct'], 123, TABLE[500]).decode('gb18030').splitlines()]
    result['monster_rows'] = {r[0]: r for r in rows if r[0].isdigit() and int(r[0]) in IDS}
    result['it001'] = selected_metadata(data['it001.ina'], data['it001.an'],
                                        [(a, race) for a in range(3) for race in range(8)])
    result['fi001'] = selected_metadata(data['fi001.ina'], data['fi001.an'],
                                        [(0, int(result['monster_rows'][str(r)][3])) for r in IDS])
    return result


def tint_rgb555(value, tint):
    # 0x456f70..0x456ff6: source low 5 bits are intensity; each target
    # channel is floor(intensity * target_channel / 31), NOT CSS overlay.
    intensity = value & 31
    r, g, b = tint >> 10, tint >> 5 & 31, tint & 31
    return ((intensity * r // 31) << 10 | (intensity * g // 31) << 5 |
            intensity * b // 31) & 0xffff


def mapping(resource, variant, aux91=0):
    require(resource in IDS and variant in (0, 1), 'Outside verified resource/variant scope')
    row = ARCHIVE['monster_rows'][str(resource)]
    race, icon, special = int(row[4]), int(row[3]), int(row[8]) != 0
    ground_action = 2 if variant == 0 else 1
    ground_tint = ('rand()%65535' if variant == 0 else '0x001f') if special else None
    pocket_tint = ('0x001f' if special else '0x7c00') if variant else (
        '0x73c0' if aux91 else ('rand()%65535' if special else None))
    portrait_tint = ('0x001f' if special else '0x7c00') if variant else (
        'rand()%65535' if special else None)
    return {'resource': resource, 'name': row[1], 'race_col4': race, 'effect_col8': int(row[8]),
            'variant': variant, 'ground': {'source': 'it001', 'action': ground_action,
                'step': race, 'frame': ground_action * 8 + race, 'tint': ground_tint},
            'pocket_grid': {'source': 'it001', 'action': 0, 'step': race, 'frame': race, 'tint': pocket_tint},
            'portrait': {'source': 'fi001', 'action': 0, 'step': icon, 'frame': icon, 'tint': portrait_tint}}


def verify_archive():
    require(ARCHIVE is not None, 'Archive missing')
    table = struct.unpack('<23I', bytes.fromhex(ARCHIVE['data']['loader_table']['hex']))
    require(table[5:7] == (0x45b0e8, 0x45b0f0), 'Resource loader contract changed')
    require(bytes.fromhex(ARCHIVE['data']['icon_formats']['hex']) == b'fi%03d.ina\0\0it%03d.ina\0\0', 'Resource formats changed')
    require(ARCHIVE['code']['ground_action_and_race']['hex'].endswith('0f94c04066894140c3'), 'Ground zero/nonzero selector changed')
    require(ARCHIVE['code']['packet_sex_variant']['hex'] == '0fb6462988431d0fb6462a88431e', 'Sex/variant packet mapping changed')
    require(ARCHIVE['code']['SetSex']['hex'].startswith('c6462901'), 'SetSex field changed')
    checks = 0
    for name, count in [('it001', 24), ('fi001', 567)]:
        a = ARCHIVE[name]
        header = bytes.fromhex(a['header_hex'])
        require(struct.unpack_from('<I', header)[0] == 0x10000001 and header[4:12] == bytes([1, 0, 0, 0, 0, 0, 0, 0]), 'INA header mismatch')
        require(a['frame_count'] == count and struct.unpack_from('<I', header, 448)[0] == 1, 'INA/AN count mismatch')
        for ref in a['references']:
            frame = struct.unpack_from('<h', bytes.fromhex(ref['ina_record_hex']), 11)[0]
            expect = ref['action'] * 8 + ref['step'] if name == 'it001' else ref['step']
            require(frame == ref['frame'] == expect and 0 <= frame < count, 'INA frame-index mismatch')
            x, y, w, h, size = struct.unpack('<hhHHI', bytes.fromhex(ref['an']['header_hex']))
            require((x, y, w, h) == tuple(ref['an'][k] for k in ('x', 'y', 'w', 'h')) and size > 0, 'AN header mismatch')
            require(0 < ref['opaque_pixels'] <= w * h, 'AN decoded pixels mismatch')
            checks += 1
    require([int(ARCHIVE['monster_rows'][str(r)][3]) for r in IDS] == [124, 279, 284, 357, 298, 296], 'Portrait indices changed')
    require(tint_rgb555(0x7fff, 0x7c00) == 0x7c00 and tint_rgb555(0x4210, 0x001f) == 16, 'Tint arithmetic mismatch')
    require(mapping(543, 0) != mapping(543, 1), 'Variant ignored')
    return checks


def export_reference(client_root):
    from PIL import Image, ImageDraw
    canvas = Image.new('RGB', (840, 430), '#edf0f2')
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 8), 'T034: raw source frames, native size; NO dynamic/special tint applied', fill='black')
    draw.text((12, 28), 'These are index references, not a live-client screenshot.', fill='black')
    names = ('it001', 'fi001')
    frames = {n: an_frames((client_root / 'data/sprite' / (n + '.an')).read_bytes()) for n in names}
    columns = ['resource / sex independent', 'pocket grid A0', 'ground variant0 A2', 'ground variant1 A1', 'detail portrait fi001']
    for i, label in enumerate(columns):
        draw.text((12 + 165 * i, 55), label, fill='black')
    for j, resource in enumerate(IDS):
        m = mapping(resource, 0)
        y = 80 + j * 55
        draw.text((12, y + 8), str(resource) + (' (dynamic tint)' if m['effect_col8'] else ''), fill='black')
        for c, (name, idx) in enumerate([('it001', m['race_col4']), ('it001', 16 + m['race_col4']),
                                       ('it001', 8 + m['race_col4']), ('fi001', m['portrait']['frame'])], 1):
            frame = frames[name][idx]
            image = Image.new('RGBA', (frame['w'], frame['h']))
            for x, py, v in pixels(frame):
                image.putpixel((x, py), ((v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31, 255))
            canvas.paste(image, (12 + 165 * c, y), image)
            draw.text((60 + 165 * c, y + 10), 'F' + str(idx), fill='black')
    folder = ROOT / 'var/t034'
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / 'core-icons-reference.png'
    canvas.save(output)
    return str(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('client-root', 'client-asm', 'server', 'server-asm'):
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--export-reference', action='store_true')
    args = parser.parse_args()
    supplied = [args.client_root, args.client_asm, args.server, args.server_asm]
    require(not any(supplied) or all(supplied), 'Provide all four source paths or use archive-only')
    require(not args.export_reference or all(supplied), 'Reference export requires verified full sources')
    count = verify_archive()
    mode = 'archive-only: original binaries/resources NOT reverified'
    if all(supplied):
        actual = capture(*supplied)
        require(actual == ARCHIVE, 'Full-source fingerprints, code or resource evidence differ')
        mode = 'full-source: byte-identical evidence verified'
    fixture = ROOT / 'tests/fixtures/entry-packets.json'
    require(digest(fixture.read_bytes()) == 'b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a', 'Historical fixture changed')
    pets = []
    for row in json.loads(fixture.read_text()):
        packet = bytes.fromhex(row['data'])
        if len(packet) == 121 and packet[0] == 0x67:
            r = packet[1:]
            pets.append({'storage': r[0], 'slot': r[1], 'resource': int.from_bytes(r[2:4], 'little'),
                         'sex_record29': r[29], 'variant_record30': r[30], 'aux_record91': r[91]})
    require(len(pets) == 6 and {p['sex_record29'] for p in pets if p['resource'] == 543} == {0, 1}, 'Historical sex contrast missing')
    result = {'mode': mode, 'scope': 'static icons only; no live pickup/visual acceptance',
              'code_blocks': len(ARCHIVE['code']), 'resource_references_checked': count,
              'historical_records': pets, 'mapping': [mapping(r, v) for r in IDS for v in (0, 1)],
              'source_sha256': ARCHIVE['source_sha256']}
    if args.export_reference:
        result['raw_frame_reference'] = export_reference(args.client_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
