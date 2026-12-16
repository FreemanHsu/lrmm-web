#!/usr/bin/env python3
"""Offline, explicit-root NPC art builder for explicitly reviewed NPC art.

Pure mapping/validation imports need neither Pillow nor resource configuration.
Adding an NPC requires reviewed SCT/INA/AN fingerprints, not a monster-ID fallback.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from protocol import TABLE, crypt
from ina import parse_ina_bytes, resolve
from research_inventory import virtual_read
from research_core_icons import an_frames
from review_frontier_art import npc_sources, registry

PROFILE = '1707-npc-original-rgb555-v1'
EXE_SHA256 = '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
NP003_FILES = {
    'data/sprite/np003.ina': '54f471c1034d20bc4b91e6389fb35ea2728084f491ec55fdc3c0b06e8d52803d',
    'data/sprite/np003.an': '3b7b36d5eaac871ed924999c3e45a38a0d31ce5cf6fc4e2ad09c9992cbd778c8',
}
NP005_FILES = {
    'data/sprite/np005.ina': 'bab55a3ff60f72ef93523be10ea1c8b15bec5fa932430729d9bd4f234cbb8695',
    'data/sprite/np005.an': '4c4aec91fa64b0372fe4c72f15d12eafcc3b62bf47206d672e1b48ebb584cc37',
}
VERIFIED = {
    58: {'sprite': 2, 'menu_type': 2, 'files': {
        'data/script/N0058.sct': '1fb4f43109f9a85531e55f587cf481f785d0d150ff00e79c8663d07fd7d79d6c',
        'data/sprite/np002.ina': 'f55d86553c211c8d8819a675981b61336a2ba9f897ed7dddf2ddd78acbe9b050',
        'data/sprite/np002.an': '129848bdfaeef18e709cf615a66ed84a83fb075287010b534ba165590744e869',
    }},
    66: {'sprite': 68, 'menu_type': 2, 'files': {
        'data/script/N0066.sct': '926b3e8583d2fd74ea853f2291d3a9676914bed5bdf663045da3ddec443f2b39',
        'data/sprite/np068.ina': '838c19b168668fa446060405dfc37811cad9ea93b5e3ade85b3880a1a8b25047',
        'data/sprite/np068.an': '6a71b2b7757858e81a84daf6946f161e3d339a40f0c8c035eed771745d706427',
    }},
    250: {'sprite': 24, 'menu_type': 51, 'files': {
        'data/script/N0250.sct': '2efd738dbd45dd75da1883a95fd51f98d00097a8588ed3bd06bec50b9aac071b',
        'data/sprite/np024.ina': '9524aaddfd4f934e122af641e56c015c531a2458bdc8b7552e9bcde90c6df9eb',
        'data/sprite/np024.an': 'b71e7c5ac13c6afbba24f6ffaecf653e064b0d836ea43cbdfe8e0d26c4dd7d07',
    }},
    # Keep 250 as the np024 atlas owner for existing shared actors.
    270: {'sprite': 24, 'menu_type': 51, 'files': {
        'data/script/N0270.sct': '35ed3f409645282ef524389a6cc50495ca336079886cd08751bf96dfeeb30eee',
        'data/sprite/np024.ina': '9524aaddfd4f934e122af641e56c015c531a2458bdc8b7552e9bcde90c6df9eb',
        'data/sprite/np024.an': 'b71e7c5ac13c6afbba24f6ffaecf653e064b0d836ea43cbdfe8e0d26c4dd7d07',
    }},
    217: {'sprite': 24, 'menu_type': 51, 'files': {
        'data/script/N0217.sct': '83bab5083ce624f6a615bf978614c8075a189b1abb85950fbd1dddb5ee63a8a5',
        'data/sprite/np024.ina': '9524aaddfd4f934e122af641e56c015c531a2458bdc8b7552e9bcde90c6df9eb',
        'data/sprite/np024.an': 'b71e7c5ac13c6afbba24f6ffaecf653e064b0d836ea43cbdfe8e0d26c4dd7d07',
    }},
    220: {'sprite': 24, 'menu_type': 51, 'files': {
        'data/script/N0220.sct': '00fde6d56018bf47a20e245d631a1247c90d6c24f960519d1b1574ea4ea1f9b3',
        'data/sprite/np024.ina': '9524aaddfd4f934e122af641e56c015c531a2458bdc8b7552e9bcde90c6df9eb',
        'data/sprite/np024.an': 'b71e7c5ac13c6afbba24f6ffaecf653e064b0d836ea43cbdfe8e0d26c4dd7d07',
    }},
    263: {'sprite': 24, 'menu_type': 51, 'files': {
        'data/script/N0263.sct': '1eb6f7ef150ee2a6084f919b66e4b72bbc1bff6a91492e59e7763ba37f6eb877',
        'data/sprite/np024.ina': '9524aaddfd4f934e122af641e56c015c531a2458bdc8b7552e9bcde90c6df9eb',
        'data/sprite/np024.an': 'b71e7c5ac13c6afbba24f6ffaecf653e064b0d836ea43cbdfe8e0d26c4dd7d07',
    }},
    # T1069: actual entity5:29 is resource265; art grants no NPC service.
    265: {'sprite': 12, 'menu_type': 51, 'files': {
        'data/script/N0265.sct': '6ea91327c879a2f4db6cd4bbf9a04732f1098e355b20f4ac2d7e68a27df0a2df',
        'data/sprite/np012.ina': '333cb703bca18964e80cb1f893f34c90b80d2937760a28bcc3625ac4818ab9fa',
        'data/sprite/np012.an': 'f50e73f20d458b1079829bafee94b498b6cbd18d3a127fe23461efea616fbdbd',
    }},
    # T1065: original NPC29 art only; type2 text grants no shop service.
    29: {'sprite': 10, 'menu_type': 2, 'files': {
        'data/script/N0029.sct': 'ffb53debce90dd7b0d854c13939fb9210d59e19236f20ae2757517a827b25c33',
        'data/sprite/np010.ina': 'e60da265329cb39ac663bedf084841c6d21b630ff17c124b4ec1710312d3f962',
        'data/sprite/np010.an': 'b5fe9573734862740870dbb4208dc843281e05538fd071c592377bef713ace2e',
    }},
    60: {'sprite': 10, 'menu_type': 2, 'files': {
        'data/script/N0060.sct': 'c5ff4228be4b180174037aced4eae41df9ae3d6948226718b103333f401cfac7',
        'data/sprite/np010.ina': 'e60da265329cb39ac663bedf084841c6d21b630ff17c124b4ec1710312d3f962',
        'data/sprite/np010.an': 'b5fe9573734862740870dbb4208dc843281e05538fd071c592377bef713ace2e',
    }},
    # T1055: original NPC300 art only; this registration grants no service.
    300: {'sprite': 73, 'menu_type': 51, 'files': {
        'data/script/N0300.sct': '6c550d5142c1423a446a998a76aef94d872dd064853cbc5dd1ffde18491ac3cb',
        'data/sprite/np073.ina': 'ade2d146e2dbb0b8023c526de98e37289dcaa0ee2eb9f228a446f441bcd6b7e4',
        'data/sprite/np073.an': '3b8c5cc4c060bed117c4302612467302411d4db474b6d8c191e0fdd8387a607c',
    }},
    # T1014: map003 resource IDs, never historical entity slots 0/4.
    38: {'sprite': 5, 'menu_type': 8, 'files': {
        'data/script/N0038.sct': '66e799a417ca9b792fbfdb24e2c153c36af18039e17f0777b847a7798e4c1758',
        **NP005_FILES}},
    963: {'sprite': 5, 'menu_type': 1, 'files': {
        'data/script/N0963.sct': '777ccc3db10073f0573da89ff0b38518bf30fa01cefe5f1c5b7d3915b85612ac',
        **NP005_FILES}},
    # T943: actual057 kind5 resources256/260, independent of entity slots27/28.
    256: {'sprite': 57, 'menu_type': 51, 'files': {
        'data/script/N0256.sct': '4c3f6020b38e7135c0922a571219aac397c669afe86d9d7c52c3ae2a5445d31c',
        'data/sprite/np057.ina': '88dd5e664177abfda4ac4303f297cff8e7fced324d57957fe2112822290d9f45',
        'data/sprite/np057.an': 'c2e99ba7a4eb2acf2a7addeea5d1068fa47de61a6d9a809158ecc532a117cd67',
    }},
    260: {'sprite': 48, 'menu_type': 51, 'files': {
        'data/script/N0260.sct': '97ee721eb47d2fdcca2bae24342cbdafba98d49d7b2f46df639b65d3724a8099',
        'data/sprite/np048.ina': 'ffad6c8c3869158851815696d35f9c64743a0323448ed5096d54ad15978d6db4',
        'data/sprite/np048.an': '0bf0b2bf4f1cc1d40283726786fbe3c048b98c5f1048119c104a374f23be86f1',
    }},
    # T839: actual057 kind5 resource IDs, independent of entity slots42/31.
    686: {'sprite': 551, 'menu_type': 51, 'files': {
        'data/script/N0686.sct': '0cd9345db6abcab4e73043422f9b1353d17d2e2ec7f27c73be9b41bc0538ba6b',
        'data/sprite/np551.ina': '2207a572e3cfbd6ae31ef009a4716c6573636974dff0da4c5f1fa12398d9a4b5',
        'data/sprite/np551.an': 'f6cf6a72332d468747c833b0ad1aea4206b284d1e5b884d876ed6089d50af436',
    }},
    269: {'sprite': 14, 'menu_type': 51, 'files': {
        'data/script/N0269.sct': 'c04bc260373ad653f9b010d27147a0e2661d9e9bb617fe575fb20e826883d47d',
        'data/sprite/np014.ina': '48f66a6805b8fd2169c7d3ce32cb2c18fb5235a1e441dab2805725e5291b3db9',
        'data/sprite/np014.an': '8090d00f1470ab24b9e07c6aa4b45bd0016dbedb436ba0ce0836c9081d87b0dd',
    }},
    # T721: actual338/339 map111 resources; independent of entity IDs 4/5.
    89: {'sprite': 69, 'menu_type': 3, 'files': {
        'data/script/N0089.sct': '629a133c7a3c9213efdba93d2c7464a282635a3d97ffcc234a4e0bf0b32d5fa4',
        'data/sprite/np069.ina': 'ecf351a95b166c570003cd1ce3be77ac85309dcee06c0290389bafc9e167c98a',
        'data/sprite/np069.an': '4b126df7d1ce5d0b6d6a1ecfad65d0645cf8c4dad465bceda6ca5dd4242fe8ec',
    }},
    271: {'sprite': 65, 'menu_type': 51, 'files': {
        'data/script/N0271.sct': '16d9a1d6b9db07615fee78edcfa63ee81b1182d90a52d1420e43f2572da5b426',
        'data/sprite/np065.ina': '979d28d5e118f6ed5db1a739380ee9dd7eba761346da5b391cf2d215c6890f28',
        'data/sprite/np065.an': '55b3a7c0be10c6bb242cdd5219500478464884ae3810c0afcdca370ba09a114a',
    }},
    # T695: actual325/326 kind5 resource IDs, never entity slots.
    9: {'sprite': 4, 'menu_type': 2, 'files': {
        'data/script/N0009.sct': '9ba3b2fe422b53e5233888e4ae69ed2dc48f0cde0acc0d9eed249e1f4a15fbcb',
        'data/sprite/np004.ina': '02ab2e70b3a165affbab138d8a0b05063a0906ce50434ede266282cb4a423146',
        'data/sprite/np004.an': '6d34fb427cbe802898e965d57e0328a21b2d5f5bc5386e2c30410fcf4ee7cdb6'}},
    10: {'sprite': 1, 'menu_type': 2, 'files': {
        'data/script/N0010.sct': 'db3d30eb9bade81a4dbbcceea1df030be607e293aafabe4015d8c60a61ab2fe4',
        'data/sprite/np001.ina': 'd58bc1b7012a6ef09de6a5934e08a1c56a35d733367c1c30c9fb966ce6df02f5',
        'data/sprite/np001.an': 'f39f348ffa86935541479c4fbdd39437d6482f1213033b987faafe0bfbadbc52'}},
    32: {'sprite': 6, 'menu_type': 2, 'files': {
        'data/script/N0032.sct': '320ba69579c65bc80757ff396f8726760db1470b76e1cad4ce969bcd98285eb2',
        'data/sprite/np006.ina': '3b7cf8ac58ead80ee2ed5a7f4b56dc54a363a6d46fbdff2b84d4a1227d8224de',
        'data/sprite/np006.an': '27c6aa3e2eed96244dd5180e75bdf8738d8b70c7684fa0c85d4608329f34a948'}},
    33: {'sprite': 9, 'menu_type': 2, 'files': {
        'data/script/N0033.sct': 'fef794927b62c92f6ea4874f9343d04d2ea5a4257bf3c37c370f582feade10cb',
        'data/sprite/np009.ina': '2ef23e75c247dd615ed7eabf7dfa887897a02d22e05e40946863da94fa08f468',
        'data/sprite/np009.an': '229855cbba6b7777fa504893e448a23a1acfceab07039678da6e9b82dba4e6e6'}},
    57: {'sprite': 2, 'menu_type': 2, 'files': {
        'data/script/N0057.sct': '3338b07fa7aa7aea9b23f3220feb45b038029c1b82db740150a9db9e1d1529b5',
        'data/sprite/np002.ina': 'f55d86553c211c8d8819a675981b61336a2ba9f897ed7dddf2ddd78acbe9b050',
        'data/sprite/np002.an': '129848bdfaeef18e709cf615a66ed84a83fb075287010b534ba165590744e869'}},
    70: {'sprite': 27, 'menu_type': 5, 'files': {
        'data/script/N0070.sct': '0c2d1dd35bd3f3879f9b054f08de00d78f65c27cd1012a12365c098e6c02eb81',
        'data/sprite/np027.ina': '479a735abaa08bb7904af66d51f89ea9b89dd6c25c82fb0286d848b9a230c507',
        'data/sprite/np027.an': '7d536591b69333d7dc11c7f15e5a3953c0061e7b56b76ae0595e5f203adefbb4'}},
    80: {'sprite': 26, 'menu_type': 2, 'files': {
        'data/script/N0080.sct': '0d3e7374cc18db3e93f61765d9cddb50a1a8cd98aafbe10e113d442a1790db8a',
        'data/sprite/np026.ina': '6767ce164660dcc1db76298c49b0157598bb05d68bffb6f26896ded34c9eaae2',
        'data/sprite/np026.an': '7d4be4c060374562d7947c57d1459c7e94be818ce97f325289329244ffdcbc21'}},
    91: {'sprite': 60, 'menu_type': 2, 'files': {
        'data/script/N0091.sct': 'f354c1aaf0a413dd9c6af6937a650c8885fed97ef91f6067d1ec4f28ea180276',
        'data/sprite/np060.ina': '6768c9d10ac393fa2a8e9f9b11dd4e04c724af02d26c767d62683974f60b1690',
        'data/sprite/np060.an': '35bfe4fa99e0e6fde7307b92c638264fae6b00312a5fa1eb15d2c026bfba965d'}},
    377: {'sprite': 62, 'menu_type': 51, 'files': {
        'data/script/N0377.sct': 'f7086e0bc4feb12892f56e34fba3b3e18c96e9979e2deedc72c348ddd69690f0',
        'data/sprite/np062.ina': 'd53f658b45ab38a2bdd4fa8d222b0669821bff8d17ad92555f6f9cd3ed49ec7c',
        'data/sprite/np062.an': 'b8e0b5dfdb853efe6c9d4ebb3ddd6f1a62b1f73b08b2a4a8a88355a259778d60'}},
    742: {'sprite': 553, 'menu_type': 51, 'files': {
        'data/script/N0742.sct': '1823854a3e20e276b982ccc33ce8590bde4c17ec6cbf2db3b32abd7a795e5ec7',
        'data/sprite/np553.ina': '4f582d07add0bdf18f98e4ed76f4cf89e98a111f764c0a2d600a00b0e52c9b6b',
        'data/sprite/np553.an': '3ce7d7fc2debe1200238b1f4ec401a039eab7f6eb9b8e8d1cee7350ac4863b2f'}},
    978: {'sprite': 84, 'menu_type': 1, 'files': {
        'data/script/N0978.sct': '156b73c6fc4e1f560d74587ce6547ed614819fb9966969fe32ca5027d2082ced',
        'data/sprite/np084.ina': 'c26432770c61f42178a8e9ea2b8e8e9817699e4c191768dcb0785c438242d48c',
        'data/sprite/np084.an': 'df801d561628ffb3181e503fe223f8e20d717a24d5be8ca2a2fe785fb04f7181'}},
    981: {'sprite': 553, 'menu_type': 51, 'files': {
        'data/script/N0981.sct': 'e4f2bf89970d465ae5130d3c259c36325c7b08654e41da643e2ec5a877eb153a',
        'data/sprite/np553.ina': '4f582d07add0bdf18f98e4ed76f4cf89e98a111f764c0a2d600a00b0e52c9b6b',
        'data/sprite/np553.an': '3ce7d7fc2debe1200238b1f4ec401a039eab7f6eb9b8e8d1cee7350ac4863b2f'}},
    1152: {'sprite': 54, 'menu_type': 51, 'files': {
        'data/script/N1152.sct': '36f949d4b7d2ea0aeb3506b87612dbeb27949075d8f10c70f528eabc8380810d',
        'data/sprite/np054.ina': 'e8931d995eb671109121e6fb52a38dc0de238fa93c84f634df409d0b4060d0f3',
        'data/sprite/np054.an': '74eb2c79fa3e546f6b0d6c62ac920a3ed82938e2b4d81ac9eee81427252bd4b1'}},
    1577: {'sprite': 42, 'menu_type': 12, 'files': {
        'data/script/N1577.sct': '4cbff74ecfed97f791b3868d7042fcaa74a5f3a35f5353353ee83c633595479e',
        'data/sprite/np042.ina': '93b04a36e7b5ed8ac98790aae4c30259b69d82523f914a040f9167627d345377',
        'data/sprite/np042.an': 'e9aeba606b922c0f9a450d82379cdd66dc1ab05f2ffa79333d2b76353f8a7f1d'}},
    16: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0016.sct': '188286fd7d8d33474513f5ebb04b2c50aa48fe176c8ff50cea2329d443178914',
        **NP003_FILES}},
    17: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0017.sct': 'a3118879511c898cc9805bd878e4111d60b79703b2903cde875d2de6e254b93e',
        **NP003_FILES}},
    18: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0018.sct': '9ebfadb8965bef2726cad5abf6ace8082110975cc5385dd2b12db245a8a47b81',
        **NP003_FILES}},
    19: {'sprite': 11, 'menu_type': 4, 'files': {
        'data/script/N0019.sct': 'e56f26b3b264b6bcc1023115361e01504654553a696c33286a467d705c7cb942',
        'data/sprite/np011.ina': '952da0bce640114ca8c74b7831535625a55f3160775573b451ad027c2cfd75c8',
        'data/sprite/np011.an': 'be2832c4d97467b6bde55b16eaefca115075eafd3af739ac2038123385e5c99b'}},
    28: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0028.sct': 'fde02623c2873603aaf4d7ef114ccdf7e1b8c8e643b7dbefd05eeecd3c5a3e6b',
        **NP003_FILES}},
    39: {'sprite': 5, 'menu_type': 8, 'files': {
        'data/script/N0039.sct': 'bc9b437ad800960c288d01403c47245a809ace4ade3c5b3ec6068acb7d5b79a5',
        **NP005_FILES}},
    84: {'sprite': 4, 'menu_type': 3, 'files': {
        'data/script/N0084.sct': '1ba90506ae40cb2f71d92103af2c378a85b5dc3f0acd8ae5a3ad1d00a6be3ed0',
        'data/sprite/np004.ina': '02ab2e70b3a165affbab138d8a0b05063a0906ce50434ede266282cb4a423146',
        'data/sprite/np004.an': '6d34fb427cbe802898e965d57e0328a21b2d5f5bc5386e2c30410fcf4ee7cdb6'}},
    # T809: original art/name only; the closed-shop body grants no service.
    77: {'sprite': 44, 'menu_type': 2, 'files': {
        'data/script/N0077.sct': 'b278fbe9e48aaae91beb0a9e08d111b625c3758b98f9ffd151b15df72075fe90',
        'data/sprite/np044.ina': '917e7a6bd4a3e1bbcb6318e8cdc55b89c93ff46afc44f4281a8c5351b4eaea68',
        'data/sprite/np044.an': '66e0869ffa2317eb0f4c50ae995556e44f282b263ce5690169674c20f7e6379c'}},
    90: {'sprite': 44, 'menu_type': 2, 'files': {
        'data/script/N0090.sct': 'd7c22ff9e23de84093b99ac4404d26f987338f82de272eceede160294a208925',
        'data/sprite/np044.ina': '917e7a6bd4a3e1bbcb6318e8cdc55b89c93ff46afc44f4281a8c5351b4eaea68',
        'data/sprite/np044.an': '66e0869ffa2317eb0f4c50ae995556e44f282b263ce5690169674c20f7e6379c'}},
    # T676 actual057 entities 5:18/5:19 carry resources 201/207, not 18/19.
    201: {'sprite': 45, 'menu_type': 51, 'files': {
        'data/script/N0201.sct': 'f5c01a4bb446efd52137959f4e58f95d49cf424819d117b8d730cc5df4382442',
        'data/sprite/np045.ina': 'e5f1e5a932933dbf75648c4f5cda2f062055ec1e919a76beeb16da735e928e04',
        'data/sprite/np045.an': '2d8698d2047a54932a6f735f3626b5f3b06e3a7f068112df24616b73dcf1789d'}},
    207: {'sprite': 1, 'menu_type': 51, 'files': {
        'data/script/N0207.sct': 'b6b87e6f395bfb2f007a0ff1a9e87b01e769d6301ef687fd1b4d7093b93de810',
        'data/sprite/np001.ina': 'd58bc1b7012a6ef09de6a5934e08a1c56a35d733367c1c30c9fb966ce6df02f5',
        'data/sprite/np001.an': 'f39f348ffa86935541479c4fbdd39437d6482f1213033b987faafe0bfbadbc52'}},
    210: {'sprite': 5, 'menu_type': 51, 'files': {
        'data/script/N0210.sct': '9b5fc1c5a4bc189dbd9b8a3d4bfd97e9e2f29365796239d28801cb8a4650abb3',
        **NP005_FILES}},
    223: {'sprite': 5, 'menu_type': 51, 'files': {
        'data/script/N0223.sct': 'c0b742e6dd6a5699dc8b30d4f4d0ed012c9c74da6139edd80e24c69106a6c2e9',
        **NP005_FILES}},
    251: {'sprite': 30, 'menu_type': 51, 'files': {
        'data/script/N0251.sct': '90b880d8a567f33a2e2eb3749a6bc44df06afc0f3558dae574e5454f36913ffd',
        'data/sprite/np030.ina': 'a79f65a2fd283e8d42e70f0f8849bee5b87cf815b95924825a153a33d2f36251',
        'data/sprite/np030.an': 'ce3540e7455b745d4dd68879663edeb09af8085211a42cd02cf3a4e19fe292e3'}},
    267: {'sprite': 56, 'menu_type': 51, 'files': {
        'data/script/N0267.sct': '43c629e68d6f2be3e3d598a20d9a1a9528410f74d5c5bdfb3d02eb3924936bf5',
        'data/sprite/np056.ina': '89dd0c311c40509852d2df5de1a8881d6ff1c08c2f166d1193c6af33999929b8',
        'data/sprite/np056.an': '501e23d6b91d9bc4b99c8157132055ba3bafbd5b5ab0523d0a11d239335056cb'}},
    383: {
        'sprite': 28,
        'menu_type': 51,
        'files': {
            'data/script/N0383.sct': 'abde6e37c8ec50328b3ef4c765337ac2730650a5787e14a3748cf3e36f9dc33a',
            'data/sprite/np028.ina': 'deb35987a9b282173593f307f4f080aebf25ce4d750cfcb66ad1e4980ada63f6',
            'data/sprite/np028.an': '2200f1a6b64b47886a9e94ec87f1f7fb0db690088aba238477d4f563aa5a9bc0',
        },
    },
}

# The older NPC exports retain their own atlas paths, including duplicates.
# Only the new display-only records may share a previously verified PNG.
FRONTIER_NPCS = {r: profile for r, profile in npc_sources(registry()).items() if r not in VERIFIED}
VERIFIED.update(FRONTIER_NPCS)
# Append after existing exports: even a lower resource ID must reuse an
# existing atlas instead of taking its place. Keep legacy SCT parsers intact.
RETURN_PROFILES = npc_sources(registry(routes=True))
if any(profile != VERIFIED[r] for r, profile in RETURN_PROFILES.items() if r in VERIFIED):
    raise ValueError('Conflicting original NPC mappings')
RETURN_NPCS = {r: profile for r, profile in RETURN_PROFILES.items() if r not in VERIFIED}
FRONTIER_NPCS.update(RETURN_NPCS)
VERIFIED.update(RETURN_NPCS)
TRAVEL_NPCS = npc_sources(registry(travel=True))
if TRAVEL_NPCS.keys() & VERIFIED.keys():
    raise ValueError('Travel NPC identity already assigned')
FRONTIER_NPCS.update(TRAVEL_NPCS)
VERIFIED.update(TRAVEL_NPCS)

# 111's return guide has a separate SCT. Only the np028 graphics and
# non-zero pause behaviour are shared with NPC383, never menu permissions.
RETURN_GUIDE = {'sprite': 28, 'menu_type': 51, 'files': {
    'data/script/N0281.sct': 'e3aec87ca9443353c207920e415d77560d376b1ad9db2f1b8539ba1d7387e322',
    'data/sprite/np028.ina': 'deb35987a9b282173593f307f4f080aebf25ce4d750cfcb66ad1e4980ada63f6',
    'data/sprite/np028.an': '2200f1a6b64b47886a9e94ec87f1f7fb0db690088aba238477d4f563aa5a9bc0',
}}
if 281 in VERIFIED:
    raise ValueError('Duplicate return guide')
FRONTIER_NPCS[281] = VERIFIED[281] = RETURN_GUIDE

# T706: separate background-dependent pipeline, never accepted by the PNG builder.
MARKED_VERIFIED = {
    1348: {'sprite': 618, 'menu_type': 51, 'files': {
        'data/script/N1348.sct': '01c54260a997479eb0a6c1870efe66cf3b4a2558418ccd2ee26a9638d0eca381',
        'data/sprite/np618.ina': 'cf2b49b401fb555b37a8c154e8900517a6c85a1a343503d35450ef54b732c428',
        'data/sprite/np618.an': '1e4f7589a31449e7c8e108d75b5a4d48d80d067f1f67da167ff27d97571760e0'}},
    1420: {'sprite': 620, 'menu_type': 51, 'files': {
        'data/script/N1420.sct': '4f2703a3f06567c8c8e68a66626e4ab0414ffb85b157308d9fb0d7e70acf7d90',
        'data/sprite/np620.ina': 'f3de5a7710353e04bb4a40367ee1cdcec5787fde4d27405e3db966e17cb6d5d1',
        'data/sprite/np620.an': 'd475e0f0e08df3a06e105de1c0118cac44ffeb45a8b99e45e3d9d31d7fcdab72'}},
}

# Exact reviewed physical SCT rows for art metadata only. Values are
# (type, body count, row widths, blank-row indexes, menu rows).
# Type 1 has body text only; types 2/3/5/12 include a final menu row.
ART_TEXT_LAYOUTS = {
    60: (2, 5, [7]*6, [], 1),
    58: (2, 7, [7]*8, [], 1),
    66: (2, 1, [7, 7], [], 1),
    29: (2, 6, [7]*7, [], 1),
    963: (1, 6, [7]*6, [], 0),
    89: (3, 5, [7]*6, [], 1),
    84: (3, 4, [7]*6, [2], 1),
    77: (2, 1, [7, 7], [], 1),
    90: (2, 2, [1, 6, 7], [], 1),
    9: (2, 2, [1, 7, 7], [], 1),
    10: (2, 6, [7, 7, 7, 7, 12, 7, 7], [], 1),
    32: (2, 3, [1, 1, 5, 7], [], 1),
    33: (2, 5, [7, 7, 7, 12, 7, 7], [], 1),
    57: (2, 5, [7, 7, 7, 7, 7, 7], [], 1),
    70: (5, 2, [7, 7, 7], [], 1),
    80: (2, 1, [7, 7], [], 1),
    91: (2, 2, [7, 7, 7], [], 1),
    978: (1, 1, [7], [], 0),
    1577: (12, 1, [7, 7], [], 1),
}

LIMITATIONS = [
    'Only explicitly fingerprinted NPC art is reviewed; no service authorization implied.',
    'RGB555 source-color export; active Windows display-mode equivalence unverified.',
    'Timing is the ideal 25ms logical-tick model, not a Windows runtime capture.',
    'Initial phase, wall-clock stalls/catch-up and GetTickCount wrap are not reproduced.',
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def npc_key(resource):
    require(type(resource) is int and 0 < resource < 10000, 'Invalid NPC resource')
    return f'npc:{resource}'


def parse_npc(data, resource):
    npc_key(resource)
    lines = crypt(data, 123, TABLE[500]).decode('gb18030').splitlines()
    require(lines, 'Missing NPC SCT header')
    row = lines[0].split('\t')
    require(len(row) == 7 and int(row[0]) == resource, 'NPC SCT identity/shape mismatch')
    values = [int(row[i]) for i in (2, 3, 4, 5, 6)]
    require(0 <= values[0] < 1000, 'Invalid NPC sprite')
    require(all(0 <= v <= 255 for v in values[1:]), 'Invalid NPC byte field')
    # Only reviewed layouts; this parser never establishes a service policy.
    menu_type, body_count = values[3:]
    text_rows = [line.split('\t') for line in lines[1:]]
    if resource in FRONTIER_NPCS:
        # Review tool checked the exact physical shape. N0901 has six
        # physical lines for count five. Read only its fingerprinted art header.
        expected = FRONTIER_NPCS[resource]['files'][f'data/script/N{resource:04d}.sct']
        require(digest(data) == expected, 'Changed frontier NPC art source')
    elif menu_type in (1, 2, 3, 5, 12):
        # The original tokenizer consumes TAB/CR/LF. Preserve reviewed physical
        # layouts, including uneven padding, without enabling any NPC service.
        require(resource in ART_TEXT_LAYOUTS, 'Unsupported NPC SCT layout')
        kind, count, widths, blanks, menu_rows = ART_TEXT_LAYOUTS[resource]
        require((menu_type, body_count) == (kind, count) and
                [len(r) for r in text_rows] == widths and
                [i for i, r in enumerate(text_rows) if not r[0]] == blanks and
                all(not any(r[1:]) for r in text_rows), 'Invalid service NPC SCT shape')
        require(sum(bool(r[0]) for r in text_rows) == body_count + menu_rows,
                'NPC SCT body/menu count mismatch')
    else:
        require(all(len(r) == 7 and r[1:] == [''] * 6 for r in text_rows),
                'Invalid NPC SCT text row')
        if menu_type == 8:
            # T637/T638/T1014: only N0038/N0039's two TAB-padded text rows.
            # Parsing its art metadata does not authorize its NPC service.
            require(resource in (38, 39) and body_count == 1 and len(text_rows) == 2
                    and all(r[0] for r in text_rows), 'Unsupported NPC SCT layout')
        elif menu_type == 4:
            require(len(text_rows) == body_count + 1, 'NPC SCT body/menu count mismatch')
        else:
            require(menu_type == 51 and body_count == 0 and not text_rows,
                    'Unsupported NPC SCT layout')
    return dict(resource=resource, name=row[1], sprite=values[0],
                loop_delay_flag=values[1], raw_field4=values[2], menu_type=menu_type,
                body_count=body_count, raw_fields=row)


def verify_exe(data):
    require(digest(data) == EXE_SHA256, 'Client fingerprint changed')
    require(struct.unpack('<I', virtual_read(data, 0x45b734, 4))[0] == 0x45aec6,
            'NPC loader dispatch changed')
    require(virtual_read(data, 0x51d308, 11) == b'np%03d.ina\0', 'NPC filename changed')
    require(struct.unpack('<I', virtual_read(data, 0x51bc2c, 4))[0] == 0x41e520,
            'NPC update vtable changed')
    require(virtual_read(data, 0x41e555, 6).hex() == '66c746440200', 'NPC threshold changed')


def source_references(ina):
    """Preserve INA order, visibility and direction resolution; no synthetic banks."""
    result = {}
    require(len({a['id'] for a in ina['actions']}) == len(ina['actions']), 'Duplicate action')
    for action in ina['actions']:
        for direction in range(ina['directions']):
            timeline = []
            for step in action['steps']:
                require(all(v == -1 for v in step['events']), 'Unimplemented NPC event')
                parts = []
                for layer, enabled in enumerate(ina['enabled']):
                    rec = step['layers'][layer]
                    if not enabled or rec['frame'] == -1 or rec['flags'] & 0xf0 <= 0x10:
                        continue
                    require(rec['flags'] == 0x20 and rec['raw_aux'] == [0, 0, 0],
                            'Unsupported NPC layer effect/offset')
                    frame, mirror = resolve(ina, action, step, layer, direction)
                    require(frame >= 0, 'Negative resolved NPC frame')
                    parts.append(dict(layer=layer, order=rec['order'][direction],
                                      frame=frame, mirror=mirror, an=ina['names'][layer]))
                require(len({p['order'] for p in parts}) == len(parts), 'Ambiguous layer order')
                require(all(0 <= p['order'] < 8 for p in parts), 'Invalid layer order')
                timeline.append(dict(ina_step_offset=step['offset'],
                                     parts=sorted(parts, key=lambda p: p['order'])))
            result[f"{action['id']}:{direction}"] = timeline
    return result


def compile_actor(meta, ina, banks):
    # Reuse strict ordinary AN pixel codec without importing config-reading decode.py.
    from PIL import Image
    from build_core_icons import decode_words
    references = source_references(ina)
    textures, images, unique, clips = [], [], {}, {}
    decoded = {}
    for name, frames in banks.items():
        for index, frame in enumerate(frames):
            if frame is None:
                continue
            words = decode_words(frame)
            im = Image.new('RGBA', (frame['w'], frame['h']))
            im.putdata([(0, 0, 0, 0) if word is None else
                        tuple((word >> s & 31) * 255 // 31 for s in (10, 5, 0)) + (255,)
                        for word in words])
            decoded[name, index] = im
    for key, refs in references.items():
        timeline = []
        for index, ref in enumerate(refs):
            signature = json.dumps(ref['parts'], sort_keys=True)
            if signature not in unique:
                parts = []
                for part in ref['parts']:
                    frames = banks[part['an']]
                    require(part['frame'] < len(frames), 'NPC frame beyond AN')
                    frame = frames[part['frame']]
                    if frame is None:
                        continue
                    im = decoded[part['an'], part['frame']]
                    x, y = frame['x'], frame['y']
                    if part['mirror']:
                        x = -x - im.width
                        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    parts.append((x, y, im))
                bounds = ([min(p[0] for p in parts), min(p[1] for p in parts),
                           max(p[0] + p[2].width for p in parts),
                           max(p[1] + p[2].height for p in parts)] if parts else [0, 0, 1, 1])
                x0, y0, x1, y1 = bounds
                im = Image.new('RGBA', (x1-x0, y1-y0))
                for x, y, piece in parts:
                    im.alpha_composite(piece, (x-x0, y-y0))
                unique[signature] = len(textures)
                images.append(im)
                textures.append(dict(dx=x0, dy=y0-7, w=im.width, h=im.height,
                                     source_bounds=bounds, anchor=[-x0, 7-y0],
                                     parts=ref['parts']))
            timeline.append(dict(texture=unique[signature], ms=50, ina_step=index))
        if meta['loop_delay_flag']:
            timeline.append(dict(texture=timeline[0]['texture'], ms=3000, hold='loop_pause'))
        clips[key] = dict(steps=timeline, duration=sum(s['ms'] for s in timeline),
                          ina_steps=len(refs), loop_delay_ms=3000 if meta['loop_delay_flag'] else 0)
    # The two large aircraft banks exceed 4096 px tall at a 2048 px
    # shelf width. 2752 keeps both axes under 4096, with no resampling.
    width = 2752 if meta['sprite'] in (612, 614) else 2048
    x = y = row = 0
    for tex in textures:
        require(tex['w'] <= 2048, 'NPC texture wider than atlas')
        if x + tex['w'] > width:
            x, y, row = 0, y + row + 2, 0
        tex.update(sx=x, sy=y)
        x += tex['w'] + 2
        row = max(row, tex['h'])
    require(y + row <= 4096, 'NPC atlas too tall')
    atlas = Image.new('RGBA', (max(t['sx']+t['w'] for t in textures), y+row))
    for tex, im in zip(textures, images):
        atlas.alpha_composite(im, (tex['sx'], tex['sy']))
    actor = dict(key=npc_key(meta['resource']), resource=meta['resource'], source=f"np{meta['sprite']:03d}",
                 name=meta['name'], atlas=f"npc/{meta['resource']}.png", profile=PROFILE,
                 directions=ina['directions'], clips=clips, textures=textures,
                 source_references=references, placement_offset=[0, -7],
                 timing=dict(tick_ms=25, ticks_per_step=2, loop_delay_ms=3000 if meta['loop_delay_flag'] else 0,
                             basis='41e520 NPC update via 478df2, 47c8bb, 44d7c3; 40Hz at 42f608',
                             first_cycle='INA steps first, then reset-to-step0 pause; no initial pause',
                             phase_verified=False), limitations=LIMITATIONS)
    return actor, atlas


def build_npc_assets(client_root, output_dir, resources=None):
    resources = tuple(VERIFIED) if resources is None else tuple(resources)
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir).resolve()
    require(output_dir != client_root and client_root not in output_dir.parents and
            output_dir not in client_root.parents, 'Output overlaps original client')
    require(resources and len(set(resources)) == len(resources), 'Empty/duplicate NPC selection')
    require(all(type(r) is int and r in VERIFIED for r in resources), 'Unreviewed NPC resource')
    exe = (client_root / 'MixMaster.exe').read_bytes()
    verify_exe(exe)
    actors, atlases, sources = {}, {}, {}
    hashes = {'MixMaster.exe': digest(exe)}
    for resource in resources:
        registry = VERIFIED[resource]
        blobs = {name: (client_root/name).read_bytes() for name in registry['files']}
        for name, blob in blobs.items():
            hashes[name] = digest(blob)
            require(hashes[name] == registry['files'][name], f'Changed source: {name}')
        meta = parse_npc(blobs[f'data/script/N{resource:04d}.sct'], resource)
        require(meta['sprite'] == registry['sprite'], 'NPC sprite mapping changed')
        require(meta['menu_type'] == registry['menu_type'], 'NPC menu type changed')
        # Match both the source bank and the original pause flag. Preserve
        # per-resource identity, name and authenticated file provenance.
        bank = (meta['sprite'], bool(meta['loop_delay_flag']))
        if resource in FRONTIER_NPCS and bank in sources:
            owner = sources[bank]
            actors[npc_key(resource)] = dict(
                actors[npc_key(owner)], key=npc_key(resource), name=meta['name'],
                resource=resource, atlasResource=owner, source_sha256=dict(registry['files']))
            continue
        ina = parse_ina_bytes(blobs[f"data/sprite/np{meta['sprite']:03d}.ina"])
        names = {ina['names'][i] for i, enabled in enumerate(ina['enabled']) if enabled}
        require(all(f'data/sprite/{name}.an' in blobs for name in names), 'Unreviewed NPC layer source')
        banks = {name: an_frames(blobs[f'data/sprite/{name}.an']) for name in names}
        actor, atlas = compile_actor(meta, ina, banks)
        actor['source_sha256'] = {name: hashes[name] for name in registry['files']}
        actors[npc_key(resource)] = actor
        atlases[resource] = atlas
        sources.setdefault(bank, resource)
    # Publish only after every selected source and reference validates.
    (output_dir/'npc').mkdir(parents=True, exist_ok=True)
    for resource, atlas in atlases.items():
        atlas.save(output_dir/f'npc/{resource}.png')
    payload = json.dumps(actors, ensure_ascii=False, separators=(',', ':'))
    (output_dir/'npc-assets.json').write_text(payload+'\n', encoding='utf-8')
    (output_dir/'npc-assets.js').write_text('window.NPC_ASSETS='+payload+';\n', encoding='utf-8')
    (output_dir/'npc-assets-validation.json').write_text(json.dumps(dict(
        profile=PROFILE, resources=list(resources), source_sha256=hashes,
        scope='Static source/pixel export only; no browser/game/Windows acceptance',
        limitations=LIMITATIONS), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return actors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--resource', type=int, action='append')
    args = parser.parse_args()
    result = build_npc_assets(args.client_root, args.output_dir, args.resource)
    print(json.dumps({k: dict(source=v['source'], textures=len(v['textures']), directions=v['directions'])
                      for k, v in result.items()}))


if __name__ == '__main__':
    main()
