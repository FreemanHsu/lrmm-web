#!/usr/bin/env python3
"""T044 finite, offline ordinary AN color evidence. Standard library only.

Default: verify embedded archive and synthetic vectors. --full-source: also
read only the named original EXE, asm, two INA and two AN files. No writes,
network, app/config imports, cache, processes or game access.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

WINDOWS = {
    'format_green_mask': (0x452cfa, 0x452d2a),
    'format_constants': (0x41644c, 0x416495),
    'resource_it_fi': (0x45b0e8, 0x45b0fb),
    'ina_default_tint': (0x45b31d, 0x45b38a),
    'ina_an_loader': (0x45b677, 0x45b6ab),
    'an_kind_and_payload': (0x45ab53, 0x45ac19),
    'an_format_dispatch': (0x45ac19, 0x45ac7a),
    'ordinary_load_conversion': (0x454ca0, 0x454d3c),
    'ground_plain_call': (0x41b256, 0x41b27d),
    'ina_plain_dispatch': (0x45ba46, 0x45bac5),
    'ground_blit': (0x455070, 0x455299),
    'pocket_plain_call': (0x470803, 0x47081e),
    'portrait_plain_call': (0x4700c0, 0x4700e8),
    'ui_direct_blit': (0x457150, 0x457272),
}
ARCHIVE = json.loads(r'''
{
  "hashes": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "it001.ina": "623033560ad7a356a51d9e5e3777bd6c7837cebe6705e72391f9f5216b91a42e",
    "it001.an": "715749c85b123770b2dfe8c704948cd0a694d974703e17c1d8143b6b1c52787d",
    "fi001.ina": "3aebaf8884bb95197eb94838c34873170dcccc7aa65193ac3e21d016f1e7439e",
    "fi001.an": "9302dbf75b97fffd69be6741c87969d6d0d7ab98ffc520860c3fbd939f5f2bb9"
  },
  "blocks": {
    "format_green_mask": {
      "start": 4533498,
      "end": 4533546,
      "hex": "8b46088d4c241051c744241420000000c7442418400000008b1050ff525466817c2424e0078bce0f94c2881538669f01",
      "sha256": "c96277603351aefbef7abfdf3a7c5b8033376285a2b8b680aa485a0f4bd6bd62",
      "asm": [
        "00452cfa mov eax, dword ptr [esi + 8]",
        "00452cfd lea ecx, [esp + 0x10]",
        "00452d01 push ecx",
        "00452d02 mov dword ptr [esp + 0x14], 0x20",
        "00452d0a mov dword ptr [esp + 0x18], 0x40",
        "00452d12 mov edx, dword ptr [eax]",
        "00452d14 push eax",
        "00452d15 call dword ptr [edx + 0x54]",
        "00452d18 cmp word ptr [esp + 0x24], 0x7e0",
        "00452d1f mov ecx, esi",
        "00452d21 sete dl",
        "00452d24 mov byte ptr [0x19f6638], dl"
      ]
    },
    "format_constants": {
      "start": 4285516,
      "end": 4285589,
      "hex": "803d38669f0101c7442410ffffffff751d66c70594689f011ff866c70590689f01e00766c7058c689f019ef7eb1b66c70594689f011f7c66c70590689f01e00366c7058c689f01de7b",
      "sha256": "bb745b8ed210c5fb96ef4d66824e2db1d8954953a379b5edafdc80fdc7b8de57",
      "asm": [
        "0041644c cmp byte ptr [0x19f6638], 1",
        "00416453 mov dword ptr [esp + 0x10], 0xffffffff",
        "0041645b jne 0x41647a",
        "0041645d mov word ptr [0x19f6894], 0xf81f",
        "00416466 mov word ptr [0x19f6890], 0x7e0",
        "0041646f mov word ptr [0x19f688c], 0xf79e",
        "00416478 jmp 0x416495",
        "0041647a mov word ptr [0x19f6894], 0x7c1f",
        "00416483 mov word ptr [0x19f6890], 0x3e0",
        "0041648c mov word ptr [0x19f688c], 0x7bde"
      ]
    },
    "resource_it_fi": {
      "start": 4567272,
      "end": 4567291,
      "hex": "566890d25100eb3c566884d25100e9af000000",
      "sha256": "9e28c4155f3277d79d3aeaff3ffbd6c7889b6d133e130cb514ff049c6cd734b4",
      "asm": [
        "0045b0e8 push esi",
        "0045b0e9 push 0x51d290",
        "0045b0ee jmp 0x45b12c",
        "0045b0f0 push esi",
        "0045b0f1 push 0x51d284",
        "0045b0f6 jmp 0x45b1aa"
      ]
    },
    "ina_default_tint": {
      "start": 4567837,
      "end": 4567946,
      "hex": "c7442414000000008d7340556a018d5424186a0152c744242000000000e88fd909008b44242083c41085c0742f6a44e8efea09008bf883c40485ff893e74aa33c0b911000000f3ab8b06c64001018b0e66c74140ffff8b16c64202018b4424144083c60483f808894424147c9e",
      "sha256": "b9b9c881e4b1ebcfae6f775879bdd1fba0f2cbc3a9d3ef37c8901ba5e4764188",
      "asm": [
        "0045b31d mov dword ptr [esp + 0x14], 0",
        "0045b325 lea esi, [ebx + 0x40]",
        "0045b328 push ebp",
        "0045b329 push 1",
        "0045b32b lea edx, [esp + 0x18]",
        "0045b32f push 1",
        "0045b331 push edx",
        "0045b332 mov dword ptr [esp + 0x20], 0",
        "0045b33a call 0x4f8cce",
        "0045b33f mov eax, dword ptr [esp + 0x20]",
        "0045b343 add esp, 0x10",
        "0045b346 test eax, eax",
        "0045b348 je 0x45b379",
        "0045b34a push 0x44",
        "0045b34c call 0x4f9e40",
        "0045b351 mov edi, eax",
        "0045b353 add esp, 4",
        "0045b356 test edi, edi",
        "0045b358 mov dword ptr [esi], edi",
        "0045b35a je 0x45b306",
        "0045b35c xor eax, eax",
        "0045b35e mov ecx, 0x11",
        "0045b363 rep stosd dword ptr es:[edi], eax",
        "0045b365 mov eax, dword ptr [esi]",
        "0045b367 mov byte ptr [eax + 1], 1",
        "0045b36b mov ecx, dword ptr [esi]",
        "0045b36d mov word ptr [ecx + 0x40], 0xffff",
        "0045b373 mov edx, dword ptr [esi]",
        "0045b375 mov byte ptr [edx + 2], 1",
        "0045b379 mov eax, dword ptr [esp + 0x14]",
        "0045b37d inc eax",
        "0045b37e add esi, 4",
        "0045b381 cmp eax, 8",
        "0045b384 mov dword ptr [esp + 0x14], eax",
        "0045b388 jl 0x45b328"
      ]
    },
    "ina_an_loader": {
      "start": 4568695,
      "end": 4568747,
      "hex": "8d7340bf08000000908b0685c0741f8a480184c9741883c003508d44243050b99c689f01e820f3ffff8b0e89413883c6044f75d5",
      "sha256": "fe422324e8ee137f9fa27b0a40adcbf5bd1abb58ff7babbf31f319f07777b809",
      "asm": [
        "0045b677 lea esi, [ebx + 0x40]",
        "0045b67a mov edi, 8",
        "0045b67f nop ",
        "0045b680 mov eax, dword ptr [esi]",
        "0045b682 test eax, eax",
        "0045b684 je 0x45b6a5",
        "0045b686 mov cl, byte ptr [eax + 1]",
        "0045b689 test cl, cl",
        "0045b68b je 0x45b6a5",
        "0045b68d add eax, 3",
        "0045b690 push eax",
        "0045b691 lea eax, [esp + 0x30]",
        "0045b695 push eax",
        "0045b696 mov ecx, 0x19f689c",
        "0045b69b call 0x45a9c0",
        "0045b6a0 mov ecx, dword ptr [esi]",
        "0045b6a2 mov dword ptr [ecx + 0x38], eax",
        "0045b6a5 add esi, 4",
        "0045b6a8 dec edi",
        "0045b6a9 jne 0x45b680"
      ]
    },
    "an_kind_and_payload": {
      "start": 4565843,
      "end": 4566041,
      "hex": "8b47248b4c24108b3488556a016a0256e866e1090083c41066813e31757513556a016a0256e851e1090083c410c60701eb08803f007503c6070066813e3075750cc7460800000000e9c6000000556a018d56026a0252e820e10900556a018d46046a0250e812e10900556a018d4e066a0251e804e10900556a018d5424506a0452e8f5e009008b46088b5c245883c44085c0741050e8a9f1090083c404c746080000000053e843f2090083c40485c08946080f84a90000008b4c2418556a015150e8b5e00900",
      "sha256": "ce065cd60092c2efc94b11a8d97976d1d1976e92e4a6adaf4bd3cc1eac9bedf7",
      "asm": [
        "0045ab53 mov eax, dword ptr [edi + 0x24]",
        "0045ab56 mov ecx, dword ptr [esp + 0x10]",
        "0045ab5a mov esi, dword ptr [eax + ecx*4]",
        "0045ab5d push ebp",
        "0045ab5e push 1",
        "0045ab60 push 2",
        "0045ab62 push esi",
        "0045ab63 call 0x4f8cce",
        "0045ab68 add esp, 0x10",
        "0045ab6b cmp word ptr [esi], 0x7531",
        "0045ab70 jne 0x45ab85",
        "0045ab72 push ebp",
        "0045ab73 push 1",
        "0045ab75 push 2",
        "0045ab77 push esi",
        "0045ab78 call 0x4f8cce",
        "0045ab7d add esp, 0x10",
        "0045ab80 mov byte ptr [edi], 1",
        "0045ab83 jmp 0x45ab8d",
        "0045ab85 cmp byte ptr [edi], 0",
        "0045ab88 jne 0x45ab8d",
        "0045ab8a mov byte ptr [edi], 0",
        "0045ab8d cmp word ptr [esi], 0x7530",
        "0045ab92 jne 0x45aba0",
        "0045ab94 mov dword ptr [esi + 8], 0",
        "0045ab9b jmp 0x45ac66",
        "0045aba0 push ebp",
        "0045aba1 push 1",
        "0045aba3 lea edx, [esi + 2]",
        "0045aba6 push 2",
        "0045aba8 push edx",
        "0045aba9 call 0x4f8cce",
        "0045abae push ebp",
        "0045abaf push 1",
        "0045abb1 lea eax, [esi + 4]",
        "0045abb4 push 2",
        "0045abb6 push eax",
        "0045abb7 call 0x4f8cce",
        "0045abbc push ebp",
        "0045abbd push 1",
        "0045abbf lea ecx, [esi + 6]",
        "0045abc2 push 2",
        "0045abc4 push ecx",
        "0045abc5 call 0x4f8cce",
        "0045abca push ebp",
        "0045abcb push 1",
        "0045abcd lea edx, [esp + 0x50]",
        "0045abd1 push 4",
        "0045abd3 push edx",
        "0045abd4 call 0x4f8cce",
        "0045abd9 mov eax, dword ptr [esi + 8]",
        "0045abdc mov ebx, dword ptr [esp + 0x58]",
        "0045abe0 add esp, 0x40",
        "0045abe3 test eax, eax",
        "0045abe5 je 0x45abf7",
        "0045abe7 push eax",
        "0045abe8 call 0x4f9d96",
        "0045abed add esp, 4",
        "0045abf0 mov dword ptr [esi + 8], 0",
        "0045abf7 push ebx",
        "0045abf8 call 0x4f9e40",
        "0045abfd add esp, 4",
        "0045ac00 test eax, eax",
        "0045ac02 mov dword ptr [esi + 8], eax",
        "0045ac05 je 0x45acb4",
        "0045ac0b mov ecx, dword ptr [esp + 0x18]",
        "0045ac0f push ebp",
        "0045ac10 push 1",
        "0045ac12 push ecx",
        "0045ac13 push eax",
        "0045ac14 call 0x4f8cce"
      ]
    },
    "an_format_dispatch": {
      "start": 4566041,
      "end": 4566138,
      "hex": "a038669f0183c4103c017529803f008bce7407e80fa1ffffeb05e868a0ffffc70598689f0110464500c70588689f01704a4500eb14c70598689f01e0434500c70588689f01404845008b5c24148b4424108b4f20403bc1894424100f8cd9feffff",
      "sha256": "4eb005fc71d0be5c79cc3e9b4b8d23e61324c6fc58f8da8f0ac1ade84e513ea7",
      "asm": [
        "0045ac19 mov al, byte ptr [0x19f6638]",
        "0045ac1e add esp, 0x10",
        "0045ac21 cmp al, 1",
        "0045ac23 jne 0x45ac4e",
        "0045ac25 cmp byte ptr [edi], 0",
        "0045ac28 mov ecx, esi",
        "0045ac2a je 0x45ac33",
        "0045ac2c call 0x454d40",
        "0045ac31 jmp 0x45ac38",
        "0045ac33 call 0x454ca0",
        "0045ac38 mov dword ptr [0x19f6898], 0x454610",
        "0045ac42 mov dword ptr [0x19f6888], 0x454a70",
        "0045ac4c jmp 0x45ac62",
        "0045ac4e mov dword ptr [0x19f6898], 0x4543e0",
        "0045ac58 mov dword ptr [0x19f6888], 0x454840",
        "0045ac62 mov ebx, dword ptr [esp + 0x14]",
        "0045ac66 mov eax, dword ptr [esp + 0x10]",
        "0045ac6a mov ecx, dword ptr [edi + 0x20]",
        "0045ac6d inc eax",
        "0045ac6e cmp eax, ecx",
        "0045ac70 mov dword ptr [esp + 0x10], eax",
        "0045ac74 jl 0x45ab53"
      ]
    },
    "ordinary_load_conversion": {
      "start": 4541600,
      "end": 4541756,
      "hex": "51558b690885ed750532c05d59c30fb74d0033d285c956be01000000894c24087e745357668b44750483c602663dffff750583c602eb5833ff6685c076488d44750233c9668b0883c0028bd9c1eb0ac1e90580e31f80e11f660fb6db660fb6c9c1e3050bd98a48fe80e11f660fb6c9c1e3060bd9668958fe0fb74c7500473bf97cc08b4c24100fb74475008d740601423bd17c905f5b5eb0015d59c3",
      "sha256": "2d61e2fc0297400ef047e227cf4d9ac54b23abbb8726fc16b10b01a8e9bc5ce2",
      "asm": [
        "00454ca0 push ecx",
        "00454ca1 push ebp",
        "00454ca2 mov ebp, dword ptr [ecx + 8]",
        "00454ca5 test ebp, ebp",
        "00454ca7 jne 0x454cae",
        "00454ca9 xor al, al",
        "00454cab pop ebp",
        "00454cac pop ecx",
        "00454cad ret ",
        "00454cae movzx ecx, word ptr [ebp]",
        "00454cb2 xor edx, edx",
        "00454cb4 test ecx, ecx",
        "00454cb6 push esi",
        "00454cb7 mov esi, 1",
        "00454cbc mov dword ptr [esp + 8], ecx",
        "00454cc0 jle 0x454d36",
        "00454cc2 push ebx",
        "00454cc3 push edi",
        "00454cc4 mov ax, word ptr [ebp + esi*2 + 4]",
        "00454cc9 add esi, 2",
        "00454ccc cmp ax, 0xffff",
        "00454cd0 jne 0x454cd7",
        "00454cd2 add esi, 2",
        "00454cd5 jmp 0x454d2f",
        "00454cd7 xor edi, edi",
        "00454cd9 test ax, ax",
        "00454cdc jbe 0x454d26",
        "00454cde lea eax, [ebp + esi*2 + 2]",
        "00454ce2 xor ecx, ecx",
        "00454ce4 mov cx, word ptr [eax]",
        "00454ce7 add eax, 2",
        "00454cea mov ebx, ecx",
        "00454cec shr ebx, 0xa",
        "00454cef shr ecx, 5",
        "00454cf2 and bl, 0x1f",
        "00454cf5 and cl, 0x1f",
        "00454cf8 movzx bx, bl",
        "00454cfc movzx cx, cl",
        "00454d00 shl ebx, 5",
        "00454d03 or ebx, ecx",
        "00454d05 mov cl, byte ptr [eax - 2]",
        "00454d08 and cl, 0x1f",
        "00454d0b movzx cx, cl",
        "00454d0f shl ebx, 6",
        "00454d12 or ebx, ecx",
        "00454d14 mov word ptr [eax - 2], bx",
        "00454d18 movzx ecx, word ptr [ebp + esi*2]",
        "00454d1d inc edi",
        "00454d1e cmp edi, ecx",
        "00454d20 jl 0x454ce2",
        "00454d22 mov ecx, dword ptr [esp + 0x10]",
        "00454d26 movzx eax, word ptr [ebp + esi*2]",
        "00454d2b lea esi, [esi + eax + 1]",
        "00454d2f inc edx",
        "00454d30 cmp edx, ecx",
        "00454d32 jl 0x454cc4",
        "00454d34 pop edi",
        "00454d35 pop ebx",
        "00454d36 pop esi",
        "00454d37 mov al, 1",
        "00454d39 pop ebp",
        "00454d3a pop ecx",
        "00454d3b ret "
      ]
    },
    "ground_plain_call": {
      "start": 4305494,
      "end": 4305533,
      "hex": "0fbf4e3e0fbf56468b4620510fbf4e40528b5634512b500c8b4e30522b4808518bcfe8f3050400",
      "sha256": "21afcf25a83862e45c695cd4488b8495fd4ec142ecaae14edcbfb61e1ad57986",
      "asm": [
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
        "0041b278 call 0x45b870"
      ]
    },
    "ina_plain_dispatch": {
      "start": 4569670,
      "end": 4569797,
      "hex": "8b4d383b41200f8dad00000085c00f8ca50000008a198b49248b04818b4c242884db8a5c2413741784db50518bce527407e8e4a9ffffeb47e8cda5ffffeb4033ff668b7d406681ffffff741e84db57505152740bff1588689f0183c410eb20ff1598689f0183c410eb1584db50518bce527407e832beffffeb05e8ab95ffff",
      "sha256": "0ab4771b5ed055695decf577d451056122a4caf535fb2e251a6bdbb1f4e8ac36",
      "asm": [
        "0045ba46 mov ecx, dword ptr [ebp + 0x38]",
        "0045ba49 cmp eax, dword ptr [ecx + 0x20]",
        "0045ba4c jge 0x45baff",
        "0045ba52 test eax, eax",
        "0045ba54 jl 0x45baff",
        "0045ba5a mov bl, byte ptr [ecx]",
        "0045ba5c mov ecx, dword ptr [ecx + 0x24]",
        "0045ba5f mov eax, dword ptr [ecx + eax*4]",
        "0045ba62 mov ecx, dword ptr [esp + 0x28]",
        "0045ba66 test bl, bl",
        "0045ba68 mov bl, byte ptr [esp + 0x13]",
        "0045ba6c je 0x45ba85",
        "0045ba6e test bl, bl",
        "0045ba70 push eax",
        "0045ba71 push ecx",
        "0045ba72 mov ecx, esi",
        "0045ba74 push edx",
        "0045ba75 je 0x45ba7e",
        "0045ba77 call 0x456460",
        "0045ba7c jmp 0x45bac5",
        "0045ba7e call 0x456050",
        "0045ba83 jmp 0x45bac5",
        "0045ba85 xor edi, edi",
        "0045ba87 mov di, word ptr [ebp + 0x40]",
        "0045ba8b cmp di, 0xffff",
        "0045ba90 je 0x45bab0",
        "0045ba92 test bl, bl",
        "0045ba94 push edi",
        "0045ba95 push eax",
        "0045ba96 push ecx",
        "0045ba97 push edx",
        "0045ba98 je 0x45baa5",
        "0045ba9a call dword ptr [0x19f6888]",
        "0045baa0 add esp, 0x10",
        "0045baa3 jmp 0x45bac5",
        "0045baa5 call dword ptr [0x19f6898]",
        "0045baab add esp, 0x10",
        "0045baae jmp 0x45bac5",
        "0045bab0 test bl, bl",
        "0045bab2 push eax",
        "0045bab3 push ecx",
        "0045bab4 mov ecx, esi",
        "0045bab6 push edx",
        "0045bab7 je 0x45bac0",
        "0045bab9 call 0x4578f0",
        "0045babe jmp 0x45bac5",
        "0045bac0 call 0x455070"
      ]
    },
    "ground_blit": {
      "start": 4542576,
      "end": 4543129,
      "hex": "558bec83ec108b4d10530fbf5906560fbf7104578b790885ff8975f8897d100f84fb01000085f60f8ef301000085db0f8eeb0100000fbf010345080fbf510203550c8d0c3085c90f8cd301000003da0f88cb0100003d000400000f8dc001000081fa000300000f8db40100003da8fdffff0f8ca700000081fa44fdffff0f8c9b00000081f96c0700000f8d8f00000081fb140500000f8d8300000069d2c409000003d0a140669f018d8c50906c3500894d088b7d088b751033d233c933c0668b1683c602668b06c1e010668b4602d1e003f883c604668b1e6683fbff741e668b0e83c602668bd966d1e9f3a5668bcb6683e101f366a5664a75caeb17b8c4090000668b5e02662bc3d1e003f883c604664a75b15f5eb0015b8be55dc20c000fb7378bda69d28813000069dbc40900008975fc8b3540669f0103d88d845e906c35008d9e906c350003d6895df48d9e7e9698008db2906c350081c2b876350089550c8b55fc85d2c7451000000000b901000000895df08975080f8e97000000bb881300000fb7344f0fb7544f02c1e6100bd6668b744f0483c1026681feffff8d045075228b75f8bac40900002bd68b750c8d04508b550803d383c10203f389550889750ceb4133d26685f676328d744f023b45f476153b45f073103b4508760b3b450c7306668b1e6689180fb71c4f83c0024283c6023bd37cd7bb881300000fb7144f8d4c1101ff45108b55fc3955100f8c6effffff5f5eb0015b8be55dc20c005f5e32c05b8be55dc2",
      "sha256": "2aab023013c6d34f0ae709c7a6eaddf7841b7ad2e47acc84cc526e3e4c19410d",
      "asm": [
        "00455070 push ebp",
        "00455071 mov ebp, esp",
        "00455073 sub esp, 0x10",
        "00455076 mov ecx, dword ptr [ebp + 0x10]",
        "00455079 push ebx",
        "0045507a movsx ebx, word ptr [ecx + 6]",
        "0045507e push esi",
        "0045507f movsx esi, word ptr [ecx + 4]",
        "00455083 push edi",
        "00455084 mov edi, dword ptr [ecx + 8]",
        "00455087 test edi, edi",
        "00455089 mov dword ptr [ebp - 8], esi",
        "0045508c mov dword ptr [ebp + 0x10], edi",
        "0045508f je 0x455290",
        "00455095 test esi, esi",
        "00455097 jle 0x455290",
        "0045509d test ebx, ebx",
        "0045509f jle 0x455290",
        "004550a5 movsx eax, word ptr [ecx]",
        "004550a8 add eax, dword ptr [ebp + 8]",
        "004550ab movsx edx, word ptr [ecx + 2]",
        "004550af add edx, dword ptr [ebp + 0xc]",
        "004550b2 lea ecx, [eax + esi]",
        "004550b5 test ecx, ecx",
        "004550b7 jl 0x455290",
        "004550bd add ebx, edx",
        "004550bf js 0x455290",
        "004550c5 cmp eax, 0x400",
        "004550ca jge 0x455290",
        "004550d0 cmp edx, 0x300",
        "004550d6 jge 0x455290",
        "004550dc cmp eax, 0xfffffda8",
        "004550e1 jl 0x45518e",
        "004550e7 cmp edx, 0xfffffd44",
        "004550ed jl 0x45518e",
        "004550f3 cmp ecx, 0x76c",
        "004550f9 jge 0x45518e",
        "004550ff cmp ebx, 0x514",
        "00455105 jge 0x45518e",
        "0045510b imul edx, edx, 0x9c4",
        "00455111 add edx, eax",
        "00455113 mov eax, dword ptr [0x19f6640]",
        "00455118 lea ecx, [eax + edx*2 + 0x356c90]",
        "0045511f mov dword ptr [ebp + 8], ecx",
        "00455122 mov edi, dword ptr [ebp + 8]",
        "00455125 mov esi, dword ptr [ebp + 0x10]",
        "00455128 xor edx, edx",
        "0045512a xor ecx, ecx",
        "0045512c xor eax, eax",
        "0045512e mov dx, word ptr [esi]",
        "00455131 add esi, 2",
        "00455134 mov ax, word ptr [esi]",
        "00455137 shl eax, 0x10",
        "0045513a mov ax, word ptr [esi + 2]",
        "0045513e shl eax, 1",
        "00455140 add edi, eax",
        "00455142 add esi, 4",
        "00455145 mov bx, word ptr [esi]",
        "00455148 cmp bx, -1",
        "0045514c je 0x45516c",
        "0045514e mov cx, word ptr [esi]",
        "00455151 add esi, 2",
        "00455154 mov bx, cx",
        "00455157 shr cx, 1",
        "0045515a rep movsd dword ptr es:[edi], dword ptr [esi]",
        "0045515c mov cx, bx",
        "0045515f and cx, 1",
        "00455163 rep movsw word ptr es:[edi], word ptr [esi]",
        "00455166 dec dx",
        "00455168 jne 0x455134",
        "0045516a jmp 0x455183",
        "0045516c mov eax, 0x9c4",
        "00455171 mov bx, word ptr [esi + 2]",
        "00455175 sub ax, bx",
        "00455178 shl eax, 1",
        "0045517a add edi, eax",
        "0045517c add esi, 4",
        "0045517f dec dx",
        "00455181 jne 0x455134",
        "00455183 pop edi",
        "00455184 pop esi",
        "00455185 mov al, 1",
        "00455187 pop ebx",
        "00455188 mov esp, ebp",
        "0045518a pop ebp",
        "0045518b ret 0xc",
        "0045518e movzx esi, word ptr [edi]",
        "00455191 mov ebx, edx",
        "00455193 imul edx, edx, 0x1388",
        "00455199 imul ebx, ebx, 0x9c4",
        "0045519f mov dword ptr [ebp - 4], esi",
        "004551a2 mov esi, dword ptr [0x19f6640]",
        "004551a8 add ebx, eax",
        "004551aa lea eax, [esi + ebx*2 + 0x356c90]",
        "004551b1 lea ebx, [esi + 0x356c90]",
        "004551b7 add edx, esi",
        "004551b9 mov dword ptr [ebp - 0xc], ebx",
        "004551bc lea ebx, [esi + 0x98967e]",
        "004551c2 lea esi, [edx + 0x356c90]",
        "004551c8 add edx, 0x3576b8",
        "004551ce mov dword ptr [ebp + 0xc], edx",
        "004551d1 mov edx, dword ptr [ebp - 4]",
        "004551d4 test edx, edx",
        "004551d6 mov dword ptr [ebp + 0x10], 0",
        "004551dd mov ecx, 1",
        "004551e2 mov dword ptr [ebp - 0x10], ebx",
        "004551e5 mov dword ptr [ebp + 8], esi",
        "004551e8 jle 0x455285",
        "004551ee mov ebx, 0x1388",
        "004551f3 movzx esi, word ptr [edi + ecx*2]",
        "004551f7 movzx edx, word ptr [edi + ecx*2 + 2]",
        "004551fc shl esi, 0x10",
        "004551ff or edx, esi",
        "00455201 mov si, word ptr [edi + ecx*2 + 4]",
        "00455206 add ecx, 2",
        "00455209 cmp si, 0xffff",
        "0045520e lea eax, [eax + edx*2]",
        "00455211 jne 0x455235",
        "00455213 mov esi, dword ptr [ebp - 8]",
        "00455216 mov edx, 0x9c4",
        "0045521b sub edx, esi",
        "0045521d mov esi, dword ptr [ebp + 0xc]",
        "00455220 lea eax, [eax + edx*2]",
        "00455223 mov edx, dword ptr [ebp + 8]",
        "00455226 add edx, ebx",
        "00455228 add ecx, 2",
        "0045522b add esi, ebx",
        "0045522d mov dword ptr [ebp + 8], edx",
        "00455230 mov dword ptr [ebp + 0xc], esi",
        "00455233 jmp 0x455276",
        "00455235 xor edx, edx",
        "00455237 test si, si",
        "0045523a jbe 0x45526e",
        "0045523c lea esi, [edi + ecx*2 + 2]",
        "00455240 cmp eax, dword ptr [ebp - 0xc]",
        "00455243 jbe 0x45525a",
        "00455245 cmp eax, dword ptr [ebp - 0x10]",
        "00455248 jae 0x45525a",
        "0045524a cmp eax, dword ptr [ebp + 8]",
        "0045524d jbe 0x45525a",
        "0045524f cmp eax, dword ptr [ebp + 0xc]",
        "00455252 jae 0x45525a",
        "00455254 mov bx, word ptr [esi]",
        "00455257 mov word ptr [eax], bx",
        "0045525a movzx ebx, word ptr [edi + ecx*2]",
        "0045525e add eax, 2",
        "00455261 inc edx",
        "00455262 add esi, 2",
        "00455265 cmp edx, ebx",
        "00455267 jl 0x455240",
        "00455269 mov ebx, 0x1388",
        "0045526e movzx edx, word ptr [edi + ecx*2]",
        "00455272 lea ecx, [ecx + edx + 1]",
        "00455276 inc dword ptr [ebp + 0x10]",
        "00455279 mov edx, dword ptr [ebp - 4]",
        "0045527c cmp dword ptr [ebp + 0x10], edx",
        "0045527f jl 0x4551f3",
        "00455285 pop edi",
        "00455286 pop esi",
        "00455287 mov al, 1",
        "00455289 pop ebx",
        "0045528a mov esp, ebp",
        "0045528c pop ebp",
        "0045528d ret 0xc",
        "00455290 pop edi",
        "00455291 pop esi",
        "00455292 xor al, al",
        "00455294 pop ebx",
        "00455295 mov esp, ebp",
        "00455297 pop ebp",
        "00455298 ret 0xc"
      ]
    },
    "pocket_plain_call": {
      "start": 4655107,
      "end": 4655134,
      "hex": "0fb6cb516a006a006a008bcee87caffeff5055578bcee83269feff",
      "sha256": "7bc5118d68d9ca747331dbef2dddb5c4e2011bcd96633b622625ee813e41b549",
      "asm": [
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
        "00470819 call 0x457150"
      ]
    },
    "portrait_plain_call": {
      "start": 4653248,
      "end": 4653288,
      "hex": "0fb7d06bd2340fb7829c268a00506a006a006a008bcee8b5b6feff50538d4f01518bcee86870feff",
      "sha256": "84102d85db7e69e4da1d04fb8b282f43ddda5f345e028383defeb4637c0f47ea",
      "asm": [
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
    "ui_direct_blit": {
      "start": 4550992,
      "end": 4551282,
      "hex": "558bec8b4d1085c90f84100100008b410885c00f84050100000fbf41040fbf510656578b7d088d343885f60f8ce50000008b450c03d00f88da00000081ff000400000f8dce0000003d000300000f8dc300000081ffa8fdffff0f8cb70000003d44fdffff0f8cac00000081fe6c0700000f8da000000081fa140500000f8d940000008b1540669f0169c0c409000003c78d8442906c3500a360669f018b490853890d84689f018b3d60669f018b3584689f0133d233c933c0668b1683c602668b06c1e010668b4602d1e003f883c604668b1e6683fbff7519b8c4090000668b5e02662bc3d1e003f883c604664a75cfeb1c668b0e83c602668bd966d1e9f3a5668bcb6683e101f366a5664a75b15b5fb0015e5dc20c005f32c05e5dc20c0032c05dc2",
      "sha256": "a35725675c9b80573e3a8a41b272e42e7a770537cc208e59963cc72c1adbcbb1",
      "asm": [
        "00457150 push ebp",
        "00457151 mov ebp, esp",
        "00457153 mov ecx, dword ptr [ebp + 0x10]",
        "00457156 test ecx, ecx",
        "00457158 je 0x45726e",
        "0045715e mov eax, dword ptr [ecx + 8]",
        "00457161 test eax, eax",
        "00457163 je 0x45726e",
        "00457169 movsx eax, word ptr [ecx + 4]",
        "0045716d movsx edx, word ptr [ecx + 6]",
        "00457171 push esi",
        "00457172 push edi",
        "00457173 mov edi, dword ptr [ebp + 8]",
        "00457176 lea esi, [eax + edi]",
        "00457179 test esi, esi",
        "0045717b jl 0x457266",
        "00457181 mov eax, dword ptr [ebp + 0xc]",
        "00457184 add edx, eax",
        "00457186 js 0x457266",
        "0045718c cmp edi, 0x400",
        "00457192 jge 0x457266",
        "00457198 cmp eax, 0x300",
        "0045719d jge 0x457266",
        "004571a3 cmp edi, 0xfffffda8",
        "004571a9 jl 0x457266",
        "004571af cmp eax, 0xfffffd44",
        "004571b4 jl 0x457266",
        "004571ba cmp esi, 0x76c",
        "004571c0 jge 0x457266",
        "004571c6 cmp edx, 0x514",
        "004571cc jge 0x457266",
        "004571d2 mov edx, dword ptr [0x19f6640]",
        "004571d8 imul eax, eax, 0x9c4",
        "004571de add eax, edi",
        "004571e0 lea eax, [edx + eax*2 + 0x356c90]",
        "004571e7 mov dword ptr [0x19f6660], eax",
        "004571ec mov ecx, dword ptr [ecx + 8]",
        "004571ef push ebx",
        "004571f0 mov dword ptr [0x19f6884], ecx",
        "004571f6 mov edi, dword ptr [0x19f6660]",
        "004571fc mov esi, dword ptr [0x19f6884]",
        "00457202 xor edx, edx",
        "00457204 xor ecx, ecx",
        "00457206 xor eax, eax",
        "00457208 mov dx, word ptr [esi]",
        "0045720b add esi, 2",
        "0045720e mov ax, word ptr [esi]",
        "00457211 shl eax, 0x10",
        "00457214 mov ax, word ptr [esi + 2]",
        "00457218 shl eax, 1",
        "0045721a add edi, eax",
        "0045721c add esi, 4",
        "0045721f mov bx, word ptr [esi]",
        "00457222 cmp bx, -1",
        "00457226 jne 0x457241",
        "00457228 mov eax, 0x9c4",
        "0045722d mov bx, word ptr [esi + 2]",
        "00457231 sub ax, bx",
        "00457234 shl eax, 1",
        "00457236 add edi, eax",
        "00457238 add esi, 4",
        "0045723b dec dx",
        "0045723d jne 0x45720e",
        "0045723f jmp 0x45725d",
        "00457241 mov cx, word ptr [esi]",
        "00457244 add esi, 2",
        "00457247 mov bx, cx",
        "0045724a shr cx, 1",
        "0045724d rep movsd dword ptr es:[edi], dword ptr [esi]",
        "0045724f mov cx, bx",
        "00457252 and cx, 1",
        "00457256 rep movsw word ptr es:[edi], word ptr [esi]",
        "00457259 dec dx",
        "0045725b jne 0x45720e",
        "0045725d pop ebx",
        "0045725e pop edi",
        "0045725f mov al, 1",
        "00457261 pop esi",
        "00457262 pop ebp",
        "00457263 ret 0xc",
        "00457266 pop edi",
        "00457267 xor al, al",
        "00457269 pop esi",
        "0045726a pop ebp",
        "0045726b ret 0xc",
        "0045726e xor al, al",
        "00457270 pop ebp",
        "00457271 ret 0xc"
      ]
    }
  },
  "selected": {
    "it001": [
      {
        "frame": 0,
        "offset": 4,
        "x": 4,
        "y": 4,
        "w": 30,
        "h": 30,
        "header_hex": "040004001e001e00ae080000",
        "payload_sha256": "20ccb958bcf3c775a2b40c7d099cccd279e19c45c524a5b305a1d4d178d06648",
        "loaded565_payload_sha256": "18aabe0a110c43cf3343604f36c466c062aebbe15c17ee6296e7c4778839e755",
        "opaque": 900,
        "transparent": 0,
        "black": 312,
        "bit15": 0,
        "changed_rgb8": 218,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 1,
        "offset": 2238,
        "x": 4,
        "y": 6,
        "w": 30,
        "h": 30,
        "header_hex": "040006001e001e00ae080000",
        "payload_sha256": "eef6b3372a8d8593a1157e4f4ad1e68ba88d719b4c1b269e7f7e434b1427044a",
        "loaded565_payload_sha256": "ac5e9147318fc6b3434b5c82d7454483b4c1dd6e2dce7f34617246c20d30cc35",
        "opaque": 900,
        "transparent": 0,
        "black": 333,
        "bit15": 0,
        "changed_rgb8": 435,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 2,
        "offset": 4472,
        "x": 4,
        "y": 4,
        "w": 30,
        "h": 30,
        "header_hex": "040004001e001e00ae080000",
        "payload_sha256": "b6b670bda37c7e48f6eaa8afaa8cf81c93a20534b453705e9e8a05f544398aef",
        "loaded565_payload_sha256": "dbac3690237497c2e2f09399ccd6d08d83103570a35c5f5041c07bdad58d98cd",
        "opaque": 900,
        "transparent": 0,
        "black": 314,
        "bit15": 0,
        "changed_rgb8": 534,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 3,
        "offset": 6706,
        "x": 6,
        "y": 3,
        "w": 30,
        "h": 30,
        "header_hex": "060003001e001e00ae080000",
        "payload_sha256": "d16ec4a77db34498ce10fd40b52d0f43d3b3976bfb5c44be9de324614dcdb975",
        "loaded565_payload_sha256": "977566ebfc10ece3a377f65d77847502a1aa8a843d54d7ce3ba42809650d4ca7",
        "opaque": 900,
        "transparent": 0,
        "black": 301,
        "bit15": 0,
        "changed_rgb8": 549,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 4,
        "offset": 8940,
        "x": 6,
        "y": 5,
        "w": 30,
        "h": 30,
        "header_hex": "060005001e001e00ae080000",
        "payload_sha256": "388b0be496a4014c5d33294e08e4920e58d6c79b9a790e67cd37f9be382d64c8",
        "loaded565_payload_sha256": "d658494c62a0b3cf0f6b28414da7891f3c365acc3cdbe09c40f49a95cca9c4cd",
        "opaque": 900,
        "transparent": 0,
        "black": 361,
        "bit15": 0,
        "changed_rgb8": 504,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 5,
        "offset": 11174,
        "x": 6,
        "y": 5,
        "w": 30,
        "h": 30,
        "header_hex": "060005001e001e00ae080000",
        "payload_sha256": "824dbcfba696834046ebd2130088e9c0a642d1fc56864a6503c701faa3820810",
        "loaded565_payload_sha256": "b20f84a1642258b4fae42d6c518ebda36caac09fb58bd8792005263f23213001",
        "opaque": 900,
        "transparent": 0,
        "black": 347,
        "bit15": 0,
        "changed_rgb8": 504,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 6,
        "offset": 13408,
        "x": 4,
        "y": 5,
        "w": 30,
        "h": 30,
        "header_hex": "040005001e001e00ae080000",
        "payload_sha256": "3e4f38bd5aa716e64066e784ba7f876c07aa5a60796ddb37ccd2bfc9eaf5f590",
        "loaded565_payload_sha256": "995045abab1542edddc15f9335e660c814fce90fed977b593e3e5f2f8ba9671b",
        "opaque": 900,
        "transparent": 0,
        "black": 399,
        "bit15": 0,
        "changed_rgb8": 501,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 7,
        "offset": 15642,
        "x": 5,
        "y": 5,
        "w": 30,
        "h": 30,
        "header_hex": "050005001e001e00ae080000",
        "payload_sha256": "7c3866b975363b5d414eb0e6cdcf371dd8330d96b50a07eab78bbc7cb34929a7",
        "loaded565_payload_sha256": "8bcfb063136cd5af9ea51b35e246d7a3c71e7a205b8631f45d8bc83c2f7af1e2",
        "opaque": 900,
        "transparent": 0,
        "black": 332,
        "bit15": 0,
        "changed_rgb8": 461,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 8,
        "offset": 17876,
        "x": 4,
        "y": 4,
        "w": 32,
        "h": 31,
        "header_hex": "0400040020001f00ae060000",
        "payload_sha256": "a55b71017e6c014ee65ea003cce60f2c77f5d2852b88e5edaa6dde51c0211e42",
        "loaded565_payload_sha256": "7803fabb91f32eb0e458e8e27432ec5a1ffd23ff3c7f617ae0771a10f6d85615",
        "opaque": 616,
        "transparent": 376,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 606,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 9,
        "offset": 19598,
        "x": 5,
        "y": 8,
        "w": 31,
        "h": 25,
        "header_hex": "050008001f001900cc050000",
        "payload_sha256": "6b47d3969cd0dc7aec039bed5d3b53811b0756a6b1d412fff02ddec3feffc0bb",
        "loaded565_payload_sha256": "e1ece7bf6df7dc44b0586e828ef3dab67b3a1653860b42e714b0ef681a5119ee",
        "opaque": 554,
        "transparent": 221,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 528,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 10,
        "offset": 21094,
        "x": 6,
        "y": 6,
        "w": 31,
        "h": 30,
        "header_hex": "060006001f001e0082060000",
        "payload_sha256": "0563f0293948e5edd0c39b9a2b48a4bc8b56ee8a21bc07ed97a561f5d300d790",
        "loaded565_payload_sha256": "23616706178fb53355c3d48903e46d98fb1937beec150d315215d3f913fc729e",
        "opaque": 610,
        "transparent": 320,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 595,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 11,
        "offset": 22772,
        "x": 8,
        "y": 5,
        "w": 30,
        "h": 29,
        "header_hex": "080005001e001d00da050000",
        "payload_sha256": "87b28f2df6a398482f00ab6fa286e076028f6733308c69d0784e40e815250644",
        "loaded565_payload_sha256": "30b2be62c59a4168ae37b9f78147dce34508249a2987e7c536491657575e9fe8",
        "opaque": 536,
        "transparent": 334,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 536,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 12,
        "offset": 24282,
        "x": 3,
        "y": 8,
        "w": 35,
        "h": 26,
        "header_hex": "0300080023001a00fa050000",
        "payload_sha256": "8b8132e88bab1ada56a17f127f8c285e3c2ec4998f6167514c882f0e06e7748d",
        "loaded565_payload_sha256": "637d96ee41536b828198979cb1629068b7f29ce8bb5f70627d6f09bfe899a804",
        "opaque": 576,
        "transparent": 334,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 576,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 13,
        "offset": 25824,
        "x": 7,
        "y": 4,
        "w": 30,
        "h": 31,
        "header_hex": "070004001e001f00c6060000",
        "payload_sha256": "f4e2c941ffd3aa8b14b6dc6c8703f1aafb1e61b402ba7a9e0e092156ed0883b2",
        "loaded565_payload_sha256": "e002c3ae36b1318ce3da7c520382b3ec6c1de57450222433dc9521d256e25a99",
        "opaque": 649,
        "transparent": 281,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 635,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 14,
        "offset": 27570,
        "x": 8,
        "y": 7,
        "w": 27,
        "h": 25,
        "header_hex": "080007001b0019003e050000",
        "payload_sha256": "6f528c41cc3d2b91654e8eb2981b3c395fc6ac7f77221b0984c7da8c08996c8a",
        "loaded565_payload_sha256": "a02bf0826bfdccebc6c1e710a11b1ca85852e77e7c318ad33757e0cebabf644e",
        "opaque": 495,
        "transparent": 180,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 495,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 15,
        "offset": 28924,
        "x": 7,
        "y": 6,
        "w": 29,
        "h": 28,
        "header_hex": "070006001d001c003a060000",
        "payload_sha256": "53416557b19e0e8c090c66d625a29d09f5d6d72d12426903d80e2277a1b58736",
        "loaded565_payload_sha256": "c5050f2de8044a3d8af4b5f3fe303e38a9b0d5d835cfb9c86a27d6959679e8db",
        "opaque": 597,
        "transparent": 215,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 527,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 16,
        "offset": 30530,
        "x": 4,
        "y": 4,
        "w": 31,
        "h": 31,
        "header_hex": "040004001f001f0084060000",
        "payload_sha256": "05d07432db835742da20e227b7297ff76d60b52089eb45d007e3b10a59f4c4a6",
        "loaded565_payload_sha256": "23c5fd5e94e9d364e7ff4ede680222f5b0749c0822cbf3eee30a66a65ea4e4ca",
        "opaque": 598,
        "transparent": 363,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 265,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 17,
        "offset": 32210,
        "x": 4,
        "y": 6,
        "w": 32,
        "h": 28,
        "header_hex": "0400060020001c0084060000",
        "payload_sha256": "e34699bd70e2b3aaac20a47387c397b5b714a58a4d0cd9d75f277f065b24af1d",
        "loaded565_payload_sha256": "859179124d665b680fda3f68b35ecdc685cd509451604c0aa602cbb676f29c08",
        "opaque": 625,
        "transparent": 271,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 548,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 18,
        "offset": 33890,
        "x": 4,
        "y": 4,
        "w": 31,
        "h": 31,
        "header_hex": "040004001f001f0078060000",
        "payload_sha256": "a1910326584e1b9e6746f94c4e9255ed798cd6406a355f9f631b876ad60ea261",
        "loaded565_payload_sha256": "8ad11483ddf40964cf9edad7a4522d1abdbfccea90b4778cd7b9baf9a1d0f2cd",
        "opaque": 589,
        "transparent": 372,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 589,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 19,
        "offset": 35558,
        "x": 6,
        "y": 3,
        "w": 30,
        "h": 32,
        "header_hex": "060003001e002000b6060000",
        "payload_sha256": "9bdc118f0b188a621a53d079930ab76417ec5ccd2c4deb70de1e1db374e9abf6",
        "loaded565_payload_sha256": "739655dda4e43b045c5431dcfc1bf17ffd527f4ebe6871fd396a264f60fa6fe6",
        "opaque": 631,
        "transparent": 329,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 618,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 20,
        "offset": 37288,
        "x": 5,
        "y": 5,
        "w": 32,
        "h": 30,
        "header_hex": "0500050020001e002c060000",
        "payload_sha256": "24772b192f08c1c5f075ec09b3fd318ba072781e0afcd89000bfc027c6ed055d",
        "loaded565_payload_sha256": "559000d0ec1a407032131823ecacec7e732241f7adc26d1ab85e802c5cb8186f",
        "opaque": 576,
        "transparent": 384,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 563,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 21,
        "offset": 38880,
        "x": 8,
        "y": 5,
        "w": 28,
        "h": 31,
        "header_hex": "080005001c001f003e060000",
        "payload_sha256": "0c59b802a190fe4e47002d695aec568fbcaaf64f2b4c277d64f9599678997d78",
        "loaded565_payload_sha256": "684f9eeb549b26981fdadc17245fab10141bdaa1eeb824e0b9623bf032535c93",
        "opaque": 581,
        "transparent": 287,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 570,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 22,
        "offset": 40490,
        "x": 7,
        "y": 8,
        "w": 26,
        "h": 25,
        "header_hex": "070008001a0019004a050000",
        "payload_sha256": "2b2a604abcef3627ed0110bfc018596bfe1c375a0c9ffec909215f859d9a09d8",
        "loaded565_payload_sha256": "0b359387873958fd38ac4995c41492bc86c2f2155770e2392c2d551773e7950c",
        "opaque": 501,
        "transparent": 149,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 501,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 23,
        "offset": 41856,
        "x": 7,
        "y": 6,
        "w": 27,
        "h": 28,
        "header_hex": "070006001b001c0000060000",
        "payload_sha256": "d0951fc58276a5e04ffffdf751627a4a26fd7a50309051050b946d3c1e3b1314",
        "loaded565_payload_sha256": "e77d8f469f9ff7031dc3473d0640e629ec88d139d02f81829286b0ee7d3acbac",
        "opaque": 568,
        "transparent": 188,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 461,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      }
    ],
    "fi001": [
      {
        "frame": 124,
        "offset": 384056,
        "x": -20,
        "y": -20,
        "w": 40,
        "h": 40,
        "header_hex": "ecffecff28002800120c0000",
        "payload_sha256": "31def3476f71a420c29c3cc1caeaed1d919c91673dc9205f8c4e58e734bcf205",
        "loaded565_payload_sha256": "c07a39b5957ee20ed24b638ed7a6cf3191698f7a0760d20417068ecc7bdfadfd",
        "opaque": 1264,
        "transparent": 336,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 1010,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 279,
        "offset": 845440,
        "x": -20,
        "y": -20,
        "w": 40,
        "h": 40,
        "header_hex": "ecffecff28002800fc090000",
        "payload_sha256": "e888be6cfd02068c2305dd3d60f6de865e3557ddd5c7db402b5d66dc6dfffc93",
        "loaded565_payload_sha256": "7e7e149cc59be17d38f19dc2db7487b62a1b2c82264d21f9fbbe9b206aef2b0c",
        "opaque": 979,
        "transparent": 621,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 903,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 284,
        "offset": 859010,
        "x": -20,
        "y": -20,
        "w": 40,
        "h": 40,
        "header_hex": "ecffecff280028000a0a0000",
        "payload_sha256": "c7b771ae2ad95ddbb1e08b9673e0c189dad10c37eb4c320140c70a6001a00672",
        "loaded565_payload_sha256": "7b26cfb25692c422df9268f2339adac1a878c9c07d9dd15d7e3a0d698f49a7b7",
        "opaque": 959,
        "transparent": 641,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 836,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 357,
        "offset": 1052906,
        "x": -20,
        "y": -20,
        "w": 40,
        "h": 40,
        "header_hex": "ecffecff28002800460c0000",
        "payload_sha256": "4836657ca762086b4656e3b01b80320958fa19991a99f8328b07e17fbb1af597",
        "loaded565_payload_sha256": "ece17bf75e2ca5d0e8aa525a0ed0d27acb25bd4085807c55b7dd6e37032d95ca",
        "opaque": 1173,
        "transparent": 427,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 502,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 298,
        "offset": 894940,
        "x": -20,
        "y": -20,
        "w": 40,
        "h": 40,
        "header_hex": "ecffecff280028002e0b0000",
        "payload_sha256": "589e272d166b214b89483377b6d4f15157edd86a65ecb0ac33b94140e2e5927f",
        "loaded565_payload_sha256": "c913003f215e5c73c9100c6e790d80dcd4de4a48113c5a74ad9624e329b24235",
        "opaque": 1117,
        "transparent": 483,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 549,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      },
      {
        "frame": 296,
        "offset": 889592,
        "x": -20,
        "y": -20,
        "w": 40,
        "h": 40,
        "header_hex": "ecffecff28002800200a0000",
        "payload_sha256": "8b79b65552a7cea11727cc953c8fd24b795e637ff0513ca77bee738613cafda2",
        "loaded565_payload_sha256": "181939c63ce7ec98805457e3ca25c13f29c958fc9ad3830adcf982f6fc8998a2",
        "opaque": 994,
        "transparent": 606,
        "black": 0,
        "bit15": 0,
        "changed_rgb8": 660,
        "opaque_7c1f": 0,
        "opaque_ffff": 0
      }
    ]
  }
}
''')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pe_read(data, address, size):
    require(data[:2] == b'MZ', 'Expected PE')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    require(data[pe:pe+4] == b'PE\0\0', 'Expected PE signature')
    count = struct.unpack_from('<H', data, pe+6)[0]
    opt = struct.unpack_from('<H', data, pe+20)[0]
    base = struct.unpack_from('<I', data, pe+52)[0]
    for i in range(count):
        section = pe + 24 + opt + i*40
        _, rva, length, raw = struct.unpack_from('<4I', data, section+8)
        if base+rva <= address and address+size <= base+rva+length:
            return data[raw+address-base-rva:raw+address-base-rva+size]
    raise ValueError('Unmapped PE address')


def plain_word(word, mode):
    require(type(word) is int and 0 <= word <= 65535, 'Invalid source word')
    require(mode in ('RGB555', 'RGB565'), 'Invalid mode')
    return (((word & 0x7fe0) << 1) | (word & 31)) if mode == 'RGB565' else word


def rgb8(word, mode):
    """Explicit browser quantization convention, not a Windows DAC claim."""
    r = (word >> (11 if mode == 'RGB565' else 10)) & 31
    g = (word >> 5) & (63 if mode == 'RGB565' else 31)
    return [r*255//31, g*255//(63 if mode == 'RGB565' else 31), (word&31)*255//31]


def instruction_word(cx):
    """Register operations at 0x454ce2..0x454d14, no simplified formula."""
    original = cx
    ebx = cx
    ebx >>= 10
    cx >>= 5
    bl = (ebx & 255) & 31
    cl = (cx & 255) & 31
    ebx = (ebx & 0xffff0000) | bl  # movzx bx,bl
    cx = cl                      # movzx cx,cl
    ebx <<= 5
    ebx |= cx
    return ((ebx << 6) | (original & 31)) & 65535


def load565(payload):
    """Memory traversal of 0x454ca0, preserving all non-pixel words."""
    words = list(struct.unpack('<' + 'H'*(len(payload)//2), payload))
    records, esi = words[0], 1
    for _ in range(records):
        ax = words[esi+2]
        esi += 2
        if ax == 65535:
            esi += 2
            continue
        for edi in range(ax):
            index = esi + 1 + edi
            words[index] = instruction_word(words[index])
        esi += ax + 1
    require(esi == len(words), 'Load traversal did not consume payload')
    return struct.pack('<' + 'H'*len(words), *words)


def decode(payload, w, h):
    """Independent ordinary scanline grammar, retaining None vs opaque zero."""
    words = list(struct.unpack('<'+'H'*(len(payload)//2), payload))
    pos, x, y = 1, 0, 0
    out = [None]*(w*h)
    while pos < len(words):
        op = words[pos]
        pos += 1
        if op == 0:
            x += words[pos]
            pos += 1
            require(x <= w, 'Skip outside width')
        elif op == 65535:
            require(words[pos] == x == w, 'Bad scanline end')
            pos += 1
            y += 1
            x = 0
        else:
            require(y < h and x+op <= w, 'Run outside image')
            out[y*w+x:y*w+x+op] = words[pos:pos+op]
            require(pos+op <= len(words), 'Truncated pixels')
            x += op
            pos += op
    require(y == h and x == 0, 'Incomplete image')
    return out


def frames(data):
    count = struct.unpack_from('<I', data)[0]
    pos, result = 4, []
    require(count <= 1000, 'Unbounded AN')
    for index in range(count):
        start = pos
        magic = struct.unpack_from('<H', data, pos)[0]
        if magic == 0x7530:
            result.append(None)
            pos += 2
            continue
        require(magic != 0x7531, 'Effect AN outside scope')
        x, y, w, h, size = struct.unpack_from('<hhHHI', data, pos)
        pos += 12
        require(0 < w*h <= 1000000 and pos+size <= len(data), 'Bad frame')
        result.append(dict(frame=index, offset=start, x=x, y=y, w=w, h=h,
                           payload=data[pos:pos+size], header_hex=data[start:pos].hex()))
        pos += size
    require(pos == len(data), 'Trailing AN bytes')
    return result


def source_capture(root, asm_path):
    paths = {'client': root/'MixMaster.exe', 'asm': asm_path}
    paths.update({n+'.'+ext:root/'data/sprite'/f'{n}.{ext}'
                  for n in ('it001', 'fi001') for ext in ('ina', 'an')})
    data = {name:path.read_bytes() for name,path in paths.items()}
    lines = data['asm'].decode().splitlines()
    blocks = {}
    for name, (start,end) in WINDOWS.items():
        raw = pe_read(data['client'], start, end-start)
        blocks[name] = dict(start=start, end=end, hex=raw.hex(), sha256=sha(raw),
                            asm=[line for line in lines if line and start <= int(line[:8],16) < end])
    selected = {}
    for name, indices in [('it001',range(24)), ('fi001',[124,279,284,357,298,296])]:
        parsed = frames(data[name+'.an'])
        selected[name] = []
        for index in indices:
            f = parsed[index]
            require(f is not None, 'Selected empty frame')
            original = decode(f['payload'], f['w'], f['h'])
            loaded = load565(f['payload'])
            converted = decode(loaded, f['w'], f['h'])
            expected = [None if v is None else plain_word(v,'RGB565') for v in original]
            require(converted == expected, 'Loader vs independent pixel formula mismatch')
            opaque = [v for v in original if v is not None]
            diffs = sum(rgb8(v,'RGB555') != rgb8(plain_word(v,'RGB565'),'RGB565') for v in opaque)
            selected[name].append({k:v for k,v in f.items() if k != 'payload'} | dict(
                payload_sha256=sha(f['payload']), loaded565_payload_sha256=sha(loaded),
                opaque=len(opaque), transparent=original.count(None), black=opaque.count(0),
                bit15=sum(v>>15 for v in opaque), changed_rgb8=diffs,
                opaque_7c1f=opaque.count(0x7c1f), opaque_ffff=opaque.count(65535)))
    return dict(hashes={name:sha(raw) for name,raw in data.items()}, blocks=blocks, selected=selected)


def verify_vectors():
    for word in range(65536):
        require(instruction_word(word) == plain_word(word,'RGB565'), 'Word mismatch')
        require(plain_word(word,'RGB555') == word, '555 copy mismatch')
        require((plain_word(word,'RGB565') & 32) == 0, 'Unexpected green low bit')
        require(plain_word(word,'RGB565') == plain_word(word^32768,'RGB565'), 'bit15 mismatch')
    # Two opaque runs, skip, scanline markers; includes black and literal 0xffff.
    raw_words = [3,0,1,4,0,0x8000,0x7c1f,0xffff,0,0,65535,5,0,0,3,0x20,0x3e0,0x7fff,0,2,65535,5]
    # Four RLE blocks: row1 opaque + EOL; row2 opaque + EOL.
    raw_words[0] = 4
    payload = struct.pack('<'+'H'*len(raw_words), *raw_words)
    before = decode(payload,5,2)
    after = decode(load565(payload),5,2)
    fixed_before = [None,0,32768,31775,65535,32,992,32767,None,None]
    fixed_after = [None,0,0,63519,65503,64,1984,65503,None,None]
    require(before == fixed_before and after == fixed_after, 'Synthetic RLE vector mismatch')
    fixed = [(0,0,[0,0,0]),(0x20,0x40,[0,8,0]),(0x3e0,0x7c0,[0,250,0]),
             (0x7c00,0xf800,[255,0,0]),(0x7fff,0xffdf,[255,250,255]),
             (0x8000,0,[0,0,0]),(0xffff,0xffdf,[255,250,255]),
             (0x4210,0x8410,[131,129,131])]
    for source, output, expected_rgb in fixed:
        require(plain_word(source,'RGB565') == output and rgb8(output,'RGB565') == expected_rgb,
                'Fixed RGB vector mismatch')
    return dict(exhaustive_words=65536, synthetic_before=before, synthetic_after=after,
                reference_vectors=[dict(source=s,output565=o,rgb565=rgb,rgb555=rgb8(s,'RGB555'))
                                   for s,o,rgb in fixed])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    parser.add_argument('--client-root', type=Path, default=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
    parser.add_argument('--client-asm', type=Path, default=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'))
    args = parser.parse_args()
    require(isinstance(ARCHIVE,dict), 'Missing archive')
    for name, block in ARCHIVE['blocks'].items():
        raw = bytes.fromhex(block['hex'])
        require(len(raw) == block['end']-block['start'] and sha(raw) == block['sha256'], 'Bad archive '+name)
        require(tuple(WINDOWS[name]) == (block['start'],block['end']), 'Bad window')
    result = dict(mode='archive-only', blocks=len(ARCHIVE['blocks']), vectors=verify_vectors())
    if args.full_source:
        require(source_capture(args.client_root,args.client_asm) == ARCHIVE, 'Full source differs from archive')
        result['mode'] = 'full-source byte-identical'
        result['selected_frames'] = sum(len(v) for v in ARCHIVE['selected'].values())
    result['status'] = 'PASS'
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
