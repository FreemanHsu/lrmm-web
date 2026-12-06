#!/usr/bin/env python3
"""T023 static evidence. No game/network/Lua execution or filesystem writes.

Default: archive-only checks; --full-source also checks original EXE, assembly
and Lua hashes and every archived byte/text anchor. Neither mode verifies a live
server. The embedded evidence is intentionally self-contained.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

ARCHIVE = json.loads(r'''
{
  "sources": {
    "client": {
      "path": "/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe",
      "sha256": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a"
    },
    "asm": {
      "path": "/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt",
      "sha256": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e"
    },
    "script": {
      "path": "/private/tmp/lrmm-pets.a88Xku/script/quest41_传送猪和GP场传送.lua",
      "sha256": "4dabc8e6db928c6918d1f1676d9fd3faeb16ef5e21f2f7d5a0d7c857e02b81ae"
    }
  },
  "report_sha256": "3f894fce8dff926c51170a937e6f031addddc377402feb6011853e674749e6cb",
  "chunks": [
    {
      "name": "at_converter",
      "address": 4330384,
      "hex": "558b2dbcb25100568b74240c56ffd53bc67452535785c0744a8bc82bce83f9017538803e4075338d7e01bbb04254008bcf2bdf8a1188140b4184d275f6c6060db9b04254002bf1c6070a83c6028d49008a1188140e4184d275f6508bf0ffd53bc675b25f5b5e5dc3",
      "sha256": "8f35a2b8bbe368357e2a8fe1d19a4dcb05f36742b0e65f9631a07aba3f664dc1",
      "asm": "00421390 push ebp\n00421391 mov ebp, dword ptr [0x51b2bc]\n00421397 push esi\n00421398 mov esi, dword ptr [esp + 0xc]\n0042139c push esi\n0042139d call ebp\n0042139f cmp eax, esi\n004213a1 je 0x4213f5\n004213a3 push ebx\n004213a4 push edi\n004213a5 test eax, eax\n004213a7 je 0x4213f3\n004213a9 mov ecx, eax\n004213ab sub ecx, esi\n004213ad cmp ecx, 1\n004213b0 jne 0x4213ea\n004213b2 cmp byte ptr [esi], 0x40\n004213b5 jne 0x4213ea\n004213b7 lea edi, [esi + 1]\n004213ba mov ebx, 0x5442b0\n004213bf mov ecx, edi\n004213c1 sub ebx, edi\n004213c3 mov dl, byte ptr [ecx]\n004213c5 mov byte ptr [ebx + ecx], dl\n004213c8 inc ecx\n004213c9 test dl, dl\n004213cb jne 0x4213c3\n004213cd mov byte ptr [esi], 0xd\n004213d0 mov ecx, 0x5442b0\n004213d5 sub esi, ecx\n004213d7 mov byte ptr [edi], 0xa\n004213da add esi, 2\n004213dd lea ecx, [ecx]\n004213e0 mov dl, byte ptr [ecx]\n004213e2 mov byte ptr [esi + ecx], dl\n004213e5 inc ecx\n004213e6 test dl, dl\n004213e8 jne 0x4213e0\n004213ea push eax\n004213eb mov esi, eax\n004213ed call ebp\n004213ef cmp eax, esi\n004213f1 jne 0x4213a5\n004213f3 pop edi\n004213f4 pop ebx\n004213f5 pop esi\n004213f6 pop ebp\n004213f7 ret "
    },
    {
      "name": "a7_join_options",
      "address": 4259827,
      "hex": "f3a58bc883e1038d43013bc2f3a47d178d7c24304f8a4f014784c975f8668b0d4cb7510066890f8b4c24108bd881c1800000003bda894c24107c9a",
      "sha256": "58dafb7fa0b21b09d09f8f3d874067d7cb5baf797daca4a245de287df7b6098e",
      "asm": "0040fff3 rep movsd dword ptr es:[edi], dword ptr [esi]\n0040fff5 mov ecx, eax\n0040fff7 and ecx, 3\n0040fffa lea eax, [ebx + 1]\n0040fffd cmp eax, edx\n0040ffff rep movsb byte ptr es:[edi], byte ptr [esi]\n00410001 jge 0x41001a\n00410003 lea edi, [esp + 0x30]\n00410007 dec edi\n00410008 mov cl, byte ptr [edi + 1]\n0041000b inc edi\n0041000c test cl, cl\n0041000e jne 0x410008\n00410010 mov cx, word ptr [0x51b74c]\n00410017 mov word ptr [edi], cx\n0041001a mov ecx, dword ptr [esp + 0x10]\n0041001e mov ebx, eax\n00410020 add ecx, 0x80\n00410026 cmp ebx, edx\n00410028 mov dword ptr [esp + 0x10], ecx\n0041002c jl 0x40ffc8"
    },
    {
      "name": "body_prepare",
      "address": 4646207,
      "hex": "8b44242cba68699f01890d2c699f012bd08a08880c02403acb75f66868699f01e82c2efbff83c404536868699f018d54241852b9ccf95e00e8d4bbfdff3beba384729f010f8e400100008b442430ba786d9f012bd08a08880c02403acb75f6",
      "sha256": "f833630dba7cc5e41aee5e93d99c5d254547a36fe2e13c12a5ad5c40116f06a9",
      "asm": "0046e53f mov eax, dword ptr [esp + 0x2c]\n0046e543 mov edx, 0x19f6968\n0046e548 mov dword ptr [0x19f692c], ecx\n0046e54e sub edx, eax\n0046e550 mov cl, byte ptr [eax]\n0046e552 mov byte ptr [edx + eax], cl\n0046e555 inc eax\n0046e556 cmp cl, bl\n0046e558 jne 0x46e550\n0046e55a push 0x19f6968\n0046e55f call 0x421390\n0046e564 add esp, 4\n0046e567 push ebx\n0046e568 push 0x19f6968\n0046e56d lea edx, [esp + 0x18]\n0046e571 push edx\n0046e572 mov ecx, 0x5ef9cc\n0046e577 call 0x44a150\n0046e57c cmp ebp, ebx\n0046e57e mov dword ptr [0x19f7284], eax\n0046e583 jle 0x46e6c9\n0046e589 mov eax, dword ptr [esp + 0x30]\n0046e58d mov edx, 0x19f6d78\n0046e592 sub edx, eax\n0046e594 mov cl, byte ptr [eax]\n0046e596 mov byte ptr [edx + eax], cl\n0046e599 inc eax\n0046e59a cmp cl, bl\n0046e59c jne 0x46e594"
    },
    {
      "name": "options_prepare",
      "address": 4646601,
      "hex": "881d786d9f0168786d9f01e8b72cfbff83c4045368786d9f018d44241850b9ccf95e00e85fbafdff8b0db0329f01685b010000a3d0689f01",
      "sha256": "44412c1662861d321719a4c385b1083b212f59703e263c08304ca357734f278f",
      "asm": "0046e6c9 mov byte ptr [0x19f6d78], bl\n0046e6cf push 0x19f6d78\n0046e6d4 call 0x421390\n0046e6d9 add esp, 4\n0046e6dc push ebx\n0046e6dd push 0x19f6d78\n0046e6e2 lea eax, [esp + 0x18]\n0046e6e6 push eax\n0046e6e7 mov ecx, 0x5ef9cc\n0046e6ec call 0x44a150\n0046e6f1 mov ecx, dword ptr [0x19f32b0]\n0046e6f7 push 0x15b\n0046e6fc mov dword ptr [0x19f68d0], eax"
    },
    {
      "name": "draw_menu",
      "address": 4619724,
      "hex": "a118699f016a106868699f016a0068000000ff508d4c242451b9ccf95e00e82129feff8b0db0329f01686c010000e8a18bfdff8b880c0100008b90040100008ba8140100008bb0080100008bb8000100008b801001000003ea8d6c29065503c78d4430085003d15203fe578d4c242051ffd38b1590729f016a1168786d9f016a0068000000ff528d44242450b9ccf95e00e85e24feff",
      "sha256": "66ae846e6f57dced966275d54cd046319ff868e875ed92cc032400d7d93f0506",
      "asm": "00467dcc mov eax, dword ptr [0x19f6918]\n00467dd1 push 0x10\n00467dd3 push 0x19f6968\n00467dd8 push 0\n00467dda push 0xff000000\n00467ddf push eax\n00467de0 lea ecx, [esp + 0x24]\n00467de4 push ecx\n00467de5 mov ecx, 0x5ef9cc\n00467dea call 0x44a710\n00467def mov ecx, dword ptr [0x19f32b0]\n00467df5 push 0x16c\n00467dfa call 0x4409a0\n00467dff mov ecx, dword ptr [eax + 0x10c]\n00467e05 mov edx, dword ptr [eax + 0x104]\n00467e0b mov ebp, dword ptr [eax + 0x114]\n00467e11 mov esi, dword ptr [eax + 0x108]\n00467e17 mov edi, dword ptr [eax + 0x100]\n00467e1d mov eax, dword ptr [eax + 0x110]\n00467e23 add ebp, edx\n00467e25 lea ebp, [ecx + ebp + 6]\n00467e29 push ebp\n00467e2a add eax, edi\n00467e2c lea eax, [eax + esi + 8]\n00467e30 push eax\n00467e31 add edx, ecx\n00467e33 push edx\n00467e34 add edi, esi\n00467e36 push edi\n00467e37 lea ecx, [esp + 0x20]\n00467e3b push ecx\n00467e3c call ebx\n00467e3e mov edx, dword ptr [0x19f7290]\n00467e44 push 0x11\n00467e46 push 0x19f6d78\n00467e4b push 0\n00467e4d push 0xff000000\n00467e52 push edx\n00467e53 lea eax, [esp + 0x24]\n00467e57 push eax\n00467e58 mov ecx, 0x5ef9cc\n00467e5d call 0x44a2c0"
    },
    {
      "name": "measure",
      "address": 4497830,
      "hex": "8b5424248bc2538d58018a084084c975f968102400008d4c2414512bc3505256ff1510b3510055568bd8ff156cb051008b57088b82940100005650ff15dcb2510085db75038b5f148bc399f77f145b5f5e5d83c410",
      "sha256": "7baf6cf0d3bdf1379a94d0f0059e0413b0e798e20127aa64c419f3f80e4851f5",
      "asm": "0044a1a6 mov edx, dword ptr [esp + 0x24]\n0044a1aa mov eax, edx\n0044a1ac push ebx\n0044a1ad lea ebx, [eax + 1]\n0044a1b0 mov cl, byte ptr [eax]\n0044a1b2 inc eax\n0044a1b3 test cl, cl\n0044a1b5 jne 0x44a1b0\n0044a1b7 push 0x2410\n0044a1bc lea ecx, [esp + 0x14]\n0044a1c0 push ecx\n0044a1c1 sub eax, ebx\n0044a1c3 push eax\n0044a1c4 push edx\n0044a1c5 push esi\n0044a1c6 call dword ptr [0x51b310]\n0044a1cc push ebp\n0044a1cd push esi\n0044a1ce mov ebx, eax\n0044a1d0 call dword ptr [0x51b06c]\n0044a1d6 mov edx, dword ptr [edi + 8]\n0044a1d9 mov eax, dword ptr [edx + 0x194]\n0044a1df push esi\n0044a1e0 push eax\n0044a1e1 call dword ptr [0x51b2dc]\n0044a1e7 test ebx, ebx\n0044a1e9 jne 0x44a1ee\n0044a1eb mov ebx, dword ptr [edi + 0x14]\n0044a1ee mov eax, ebx\n0044a1f0 cdq \n0044a1f1 idiv dword ptr [edi + 0x14]\n0044a1f4 pop ebx\n0044a1f5 pop edi\n0044a1f6 pop esi\n0044a1f7 pop ebp\n0044a1f8 add esp, 0x10"
    },
    {
      "name": "option_lines",
      "address": 4498219,
      "hex": "8b0d58895400506a006a0051ff152cb351008b15588954005352ff1528b35100a1588954008b1d14b351006a006a0068ba00000050ffd38b8c24980000008d140f3bd07e082bc1894424148bf833ed85ff0f8e9b0000008b44242489442410eb078b8c24980000008b15588954006a0003cd5168bb00000052ffd36a008bf0a1588954005668c100000050ffd38b4c24188bf85703ce518d54243052e8a4f30a008b8c24ac0000008b9424a80000008b74241c8d442434508b44242c6a006a006a00518b4c244052565051c6443c5800e840edffff8b8c24d80000008b44244483c4304503f13be889742410",
      "sha256": "31440e7caf3d18c76898fa1b8aca9a440b0f2430d7273b8ac4c52fb7b403b446",
      "asm": "0044a32b mov ecx, dword ptr [0x548958]\n0044a331 push eax\n0044a332 push 0\n0044a334 push 0\n0044a336 push ecx\n0044a337 call dword ptr [0x51b32c]\n0044a33d mov edx, dword ptr [0x548958]\n0044a343 push ebx\n0044a344 push edx\n0044a345 call dword ptr [0x51b328]\n0044a34b mov eax, dword ptr [0x548958]\n0044a350 mov ebx, dword ptr [0x51b314]\n0044a356 push 0\n0044a358 push 0\n0044a35a push 0xba\n0044a35f push eax\n0044a360 call ebx\n0044a362 mov ecx, dword ptr [esp + 0x98]\n0044a369 lea edx, [edi + ecx]\n0044a36c cmp edx, eax\n0044a36e jle 0x44a378\n0044a370 sub eax, ecx\n0044a372 mov dword ptr [esp + 0x14], eax\n0044a376 mov edi, eax\n0044a378 xor ebp, ebp\n0044a37a test edi, edi\n0044a37c jle 0x44a41d\n0044a382 mov eax, dword ptr [esp + 0x24]\n0044a386 mov dword ptr [esp + 0x10], eax\n0044a38a jmp 0x44a393\n0044a38c mov ecx, dword ptr [esp + 0x98]\n0044a393 mov edx, dword ptr [0x548958]\n0044a399 push 0\n0044a39b add ecx, ebp\n0044a39d push ecx\n0044a39e push 0xbb\n0044a3a3 push edx\n0044a3a4 call ebx\n0044a3a6 push 0\n0044a3a8 mov esi, eax\n0044a3aa mov eax, dword ptr [0x548958]\n0044a3af push esi\n0044a3b0 push 0xc1\n0044a3b5 push eax\n0044a3b6 call ebx\n0044a3b8 mov ecx, dword ptr [esp + 0x18]\n0044a3bc mov edi, eax\n0044a3be push edi\n0044a3bf add ecx, esi\n0044a3c1 push ecx\n0044a3c2 lea edx, [esp + 0x30]\n0044a3c6 push edx\n0044a3c7 call 0x4f9770\n0044a3cc mov ecx, dword ptr [esp + 0xac]\n0044a3d3 mov edx, dword ptr [esp + 0xa8]\n0044a3da mov esi, dword ptr [esp + 0x1c]\n0044a3de lea eax, [esp + 0x34]\n0044a3e2 push eax\n0044a3e3 mov eax, dword ptr [esp + 0x2c]\n0044a3e7 push 0\n0044a3e9 push 0\n0044a3eb push 0\n0044a3ed push ecx\n0044a3ee mov ecx, dword ptr [esp + 0x40]\n0044a3f2 push edx\n0044a3f3 push esi\n0044a3f4 push eax\n0044a3f5 push ecx\n0044a3f6 mov byte ptr [esp + edi + 0x58], 0\n0044a3fb call 0x449140\n0044a400 mov ecx, dword ptr [esp + 0xd8]\n0044a407 mov eax, dword ptr [esp + 0x44]\n0044a40b add esp, 0x30\n0044a40e inc ebp\n0044a40f add esi, ecx\n0044a411 cmp ebp, eax\n0044a413 mov dword ptr [esp + 0x10], esi"
    },
    {
      "name": "body_draw_flags",
      "address": 4499252,
      "hex": "395c2450750ac744245011200000eb05834c245010",
      "sha256": "ca701da0efac509efb1d5f47641290847df6b3a7e370f1f1308a41c540042746",
      "asm": "0044a734 cmp dword ptr [esp + 0x50], ebx\n0044a738 jne 0x44a744\n0044a73a mov dword ptr [esp + 0x50], 0x2011\n0044a742 jmp 0x44a749\n0044a744 or dword ptr [esp + 0x50], 0x10"
    },
    {
      "name": "body_color_draw",
      "address": 4499736,
      "hex": "8b5424485256ff1544b051008bc78d48018da424000000008a104084d275f92bc18b4c24545153505756ffd5",
      "sha256": "ac668793658059bbaf1d609b151faaab74e88e7488b7c86c23ef169cb852bf8a",
      "asm": "0044a918 mov edx, dword ptr [esp + 0x48]\n0044a91c push edx\n0044a91d push esi\n0044a91e call dword ptr [0x51b044]\n0044a924 mov eax, edi\n0044a926 lea ecx, [eax + 1]\n0044a929 lea esp, [esp]\n0044a930 mov dl, byte ptr [eax]\n0044a932 inc eax\n0044a933 test dl, dl\n0044a935 jne 0x44a930\n0044a937 sub eax, ecx\n0044a939 mov ecx, dword ptr [esp + 0x54]\n0044a93d push ecx\n0044a93e push ebx\n0044a93f push eax\n0044a940 push edi\n0044a941 push esi\n0044a942 call ebp"
    },
    {
      "name": "click_row",
      "address": 4743236,
      "hex": "8b0db0329f0155686c010000e84ba9fbff8bb00c0100008b90040100008b8c24f42b00002bce2bcab879787878f7e98b0db0329f01c1fa038bf2c1ee1f03f28b1590729f01685b01000003f2",
      "sha256": "f802488a14ad793dea2f0a55166d59a6783925ba288c7c313e48830f0e058e8c",
      "asm": "00486044 mov ecx, dword ptr [0x19f32b0]\n0048604a push ebp\n0048604b push 0x16c\n00486050 call 0x4409a0\n00486055 mov esi, dword ptr [eax + 0x10c]\n0048605b mov edx, dword ptr [eax + 0x104]\n00486061 mov ecx, dword ptr [esp + 0x2bf4]\n00486068 sub ecx, esi\n0048606a sub ecx, edx\n0048606c mov eax, 0x78787879\n00486071 imul ecx\n00486073 mov ecx, dword ptr [0x19f32b0]\n00486079 sar edx, 3\n0048607c mov esi, edx\n0048607e shr esi, 0x1f\n00486081 add esi, edx\n00486083 mov edx, dword ptr [0x19f7290]\n00486089 push 0x15b\n0048608e add esi, edx"
    },
    {
      "name": "close_row",
      "address": 4743433,
      "hex": "a1d0689f01483bf07521e8a811f8ff803801750ce89e11f8ff8bc8e8276c02006a008bcde8aed7f7ffeb89",
      "sha256": "3504e4c164693c3d734bca25e66d9759c78954ee96f473c64fe3822407d9252d",
      "asm": "00486109 mov eax, dword ptr [0x19f68d0]\n0048610e dec eax\n0048610f cmp esi, eax\n00486111 jne 0x486134\n00486113 call 0x4072c0\n00486118 cmp byte ptr [eax], 1\n0048611b jne 0x486129\n0048611d call 0x4072c0\n00486122 mov ecx, eax\n00486124 call 0x4acd50\n00486129 push 0\n0048612b mov ecx, ebp\n0048612d call 0x4038e0\n00486132 jmp 0x4860bd"
    },
    {
      "name": "send_choice",
      "address": 4745249,
      "hex": "3b35d0689f010f8d90f8ffff81f967040000740881f9680400007507c60506739f010133c0668b04751e699f0133c9668b0da0729f015051e852a1fdff83c408",
      "sha256": "5813b30bf1cb481ec11dafdf39fc865112038dd1552f344870346199d11999e7",
      "asm": "00486821 cmp esi, dword ptr [0x19f68d0]\n00486827 jge 0x4860bd\n0048682d cmp ecx, 0x467\n00486833 je 0x48683d\n00486835 cmp ecx, 0x468\n0048683b jne 0x486844\n0048683d mov byte ptr [0x19f7306], 1\n00486844 xor eax, eax\n00486846 mov ax, word ptr [esi*2 + 0x19f691e]\n0048684e xor ecx, ecx\n00486850 mov cx, word ptr [0x19f72a0]\n00486857 push eax\n00486858 push ecx\n00486859 call 0x4609b0\n0048685e add esp, 8"
    }
  ],
  "imports": [
    {
      "slot": 5354172,
      "dll": "USER32.dll",
      "symbol": "CharNextA",
      "name_address": 5421066,
      "hex": "2a00436861724e6578744100"
    },
    {
      "slot": 5354256,
      "dll": "USER32.dll",
      "symbol": "DrawTextA",
      "name_address": 5421148,
      "hex": "bc0044726177546578744100"
    },
    {
      "slot": 5354260,
      "dll": "USER32.dll",
      "symbol": "SendMessageA",
      "name_address": 5421160,
      "hex": "3b0253656e644d6573736167654100"
    },
    {
      "slot": 5354280,
      "dll": "USER32.dll",
      "symbol": "SetWindowTextA",
      "name_address": 5421176,
      "hex": "860253657457696e646f77546578744100"
    },
    {
      "slot": 5354284,
      "dll": "USER32.dll",
      "symbol": "MoveWindow",
      "name_address": 5421194,
      "hex": "eb014d6f766557696e646f7700"
    },
    {
      "slot": 5353540,
      "dll": "GDI32.dll",
      "symbol": "SetTextColor",
      "name_address": 5421888,
      "hex": "3c0253657454657874436f6c6f7200"
    }
  ],
  "join": {
    "address": 5355340,
    "hex": "4000"
  },
  "script_welcome": {
    "offset": 759,
    "hex": "a3ba4020202020c4fabac32cbbb6d3adc4fac0b4b5bd3c3cc1d4c8cb6d6db5a5bbfab0e63e3e404020202020ced2cac7b4abcbcdcaa6a3acbfc9d2d4c8c3c4fab4abcbcdb5bdcfebc8a5b5c4b5d8b7bda3acb5abc4fab1d8d0ebd0afb4f8b4abcbcdbde4d6b8a3acb6f8c7d2c3bfb4ceb4abcbcdd0e8d2aacad5c8a1"
  },
  "sample": {
    "text": "arlen1707：@    您好,欢迎您来到<<猎人mm单机版>>@@    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，而且每次传送需要收取500GP的费用。",
    "options": [
      {
        "id": 2,
        "text": "传送至 贝赫鲁"
      },
      {
        "id": 3,
        "text": "传送至 黑尔斯波"
      },
      {
        "id": 4,
        "text": "传送至 米格瑞塔"
      },
      {
        "id": 5,
        "text": "传送至 马吉利塔"
      },
      {
        "id": 6,
        "text": "传送至 罗林克斯平原"
      },
      {
        "id": 7,
        "text": "传送至 鲁狄斯"
      }
    ],
    "body_id": 0
  }
}
''')


def virtual_read(data, address, size):
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    if data[:2] != b'MZ' or data[pe:pe + 4] != b'PE\0\0':
        raise ValueError('Expected reviewed PE')
    count = struct.unpack_from('<H', data, pe + 6)[0]
    optional_size = struct.unpack_from('<H', data, pe + 20)[0]
    base = struct.unpack_from('<I', data, pe + 52)[0]
    for i in range(count):
        section = pe + 24 + optional_size + 40 * i
        _, rva, length, raw = struct.unpack_from('<4I', data, section + 8)
        if base + rva <= address and address + size <= base + rva + length:
            return data[raw + address - base - rva:raw + address - base - rva + size]
    raise ValueError('Unmapped address')


def project(text, *, verified_encoding=False):
    """Proposed safe Unicode display contract, NOT a Win32 renderer emulator.

    A replacement-decoded invalid byte string must set verified_encoding=False.
    Keep raw text, empty lines, spaces, IDs and literal markup. No HTML output.
    """
    if not isinstance(text, str):
        raise TypeError('Unicode text required')
    if not verified_encoding:
        return {'raw_text': text, 'mode': 'literal-fallback', 'lines': [text]}
    display = text.replace('@', '\r\n')
    lines = display.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    return {'raw_text': text, 'mode': 'a7-at-lines-v1', 'lines': lines}


def check_archive():
    known = lambda text: project(text, verified_encoding=True)
    for chunk in ARCHIVE['chunks']:
        assert hashlib.sha256(bytes.fromhex(chunk['hex'])).hexdigest() == chunk['sha256']
    converter = next(c for c in ARCHIVE['chunks'] if c['name'] == 'at_converter')
    for instruction in ['cmp ecx, 1', 'cmp byte ptr [esi], 0x40',
                        'mov byte ptr [esi], 0xd', 'mov byte ptr [edi], 0xa']:
        assert instruction in converter['asm']
    assert next(i for i in ARCHIVE['imports'] if i['slot'] == 0x51b2bc)['symbol'] == 'CharNextA'
    assert ARCHIVE['join']['hex'] == '4000'
    assert known('A@B@@C')['lines'] == ['A', 'B', '', 'C']
    assert known('@A@@')['lines'] == ['', 'A', '', '']
    assert known('\\@＠')['lines'] == ['\\', '＠']  # no backslash or @@ escape
    literal = '<img src=x onerror=alert(1)>&#64; &red;'
    assert known(literal)['lines'] == [literal]
    assert known('a\r\nb\rc\nd')['lines'] == ['a', 'b', 'c', 'd']
    assert project('A@B')['lines'] == ['A@B']
    # 0x40 may be a valid Chinese multibyte trail byte. Decode first.
    assert bytes.fromhex('8140').decode('gb18030') == '丂'
    assert known(bytes.fromhex('814040').decode('gb18030'))['lines'] == ['丂', '']
    four = '𠀀'.encode('gb18030')
    assert len(four) == 4 and project(four.decode('gb18030'))['lines'] == ['𠀀']
    sample = ARCHIVE['sample']
    lines = known(sample['text'])['lines']
    assert len(lines) == 4 and lines[0] == 'arlen1707：' and lines[2] == ''
    assert lines[1] == '    您好,欢迎您来到<<猎人mm单机版>>'
    assert lines[3].startswith('    我是传送师') and lines[3].endswith('500GP的费用。')
    assert [o['id'] for o in sample['options']] == [2, 3, 4, 5, 6, 7]
    assert all(len(known(o['text'])['lines']) == 1 for o in sample['options'])
    assert sample['body_id'] == 0


def check_sources(args):
    data = {}
    for key, spec in ARCHIVE['sources'].items():
        path = getattr(args, key) or Path(spec['path'])
        data[key] = path.read_bytes()
        if hashlib.sha256(data[key]).hexdigest() != spec['sha256']:
            raise ValueError(f'{key}: source SHA256 differs')
    asm_lines = data['asm'].decode().splitlines()
    for chunk in ARCHIVE['chunks']:
        expected = bytes.fromhex(chunk['hex']); start = chunk['address']
        assert virtual_read(data['client'], start, len(expected)) == expected
        excerpt = '\n'.join(line for line in asm_lines
                            if start <= int(line[:8], 16) < start + len(expected))
        assert excerpt == chunk['asm']
    for item in ARCHIVE['imports']:
        raw = bytes.fromhex(item['hex'])
        assert virtual_read(data['client'], item['name_address'], len(raw)) == raw
        assert struct.unpack('<I', virtual_read(data['client'], item['slot'], 4))[0] == item['name_address'] - 0x400000
    join = ARCHIVE['join']
    assert virtual_read(data['client'], join['address'], 2).hex() == join['hex']
    welcome = ARCHIVE['script_welcome']; raw = bytes.fromhex(welcome['hex']); start = welcome['offset']
    assert data['script'][start:start + len(raw)] == raw


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--archive-only', action='store_true')
    mode.add_argument('--full-source', action='store_true')
    for key in ARCHIVE['sources']:
        ap.add_argument('--' + key, type=Path)
    ap.add_argument('--excerpts', action='store_true')
    args = ap.parse_args()
    check_archive()
    if args.full_source:
        check_sources(args)
        print('FULL-SOURCE PASS: pinned EXE/assembly/Lua hashes and archived anchors match.')
    else:
        print('ARCHIVE-ONLY PASS: internal evidence integrity and projection vectors only; sources NOT verified.')
    print(json.dumps(project(ARCHIVE['sample']['text'], verified_encoding=True), ensure_ascii=False, indent=2))
    if args.excerpts:
        for c in ARCHIVE['chunks']:
            print('\n' + c['name'] + ' ' + hex(c['address']) + ' SHA256=' + c['sha256'])
            print(c['asm'])
        print(json.dumps(ARCHIVE['imports'], indent=2))
    print('No network, live server, client application, Lua execution or cache writes.')


if __name__ == '__main__':
    main()
