#!/usr/bin/env python3
"""T227 fixed five NPC SCT resources, archive-only by default.

--full-source reads only N0016/N0017/N0028/N1348/N1420.sct in the fixed
original script directory. No config, directory search, network, native program
execution, cache output, alternate version or resource substitution.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from protocol import crypt, TABLE

ARCHIVE_JSON = '{"baseline_attested":"5280b0e","cipher_table_sha256":"6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792","deployment_evidence":"docs/evidence/t220-pet-revive-deployment-03.json","deployment_sha256":"a217df6263b40a8c23be6ae09395ab77054d2a7128cd77627c0bcf4fe603eb29","records":[{"filename":"N0016.sct","hex":"305bfb298e9341a6859831f498a04f19062be26bd4a0ec6a89c288b98a2fc7759b88caf429f272394087972b0a46b1aa47ebfb40718c8cedd0ec4224d977ff9f5dbb79925378195e6a0581471cfc7bae53f386b5ce67982d9b1f9bde1cba30e4c2e6bbea1b9935f9de0018e761e1ba5143ee5799f751141d7facbfd967a3477cb27571f1d22341acd02c936a1297119976ae3e7a7bdf01f435f873a29a976c7edd149032ed97c9a3ea02b7c737885827d79f22862ec839b202c912dd325b5a033de9b38662095c57ae8b27de0e64ddd6d7511fb537d766520b6cca065343975053e030e4326c138a880170afd586f2068399e1c9d8bab8e2c24cbd2d93832b14e5d83626819e57cfb68033401012c1b39aea73dd581252719cb597dca04c93be213411369945a427318b85534e27ccd90295d9536c8a9303adec4932a47ee3977c8107f1361f047274000e4875f00eae0f80e8c5aa66a0279fae261dba0896280371b0eb48e1139bbb1279ff17b0c55b2ed748e8e87c3c220e8fe68070b5837c910c55fbd94b544ec547c36f79822bf80ea74f400baa60b1409114cef8efedcb2fd34b8529250ab8ff68ac7bfa4b969f3a40c48c7dc960a544c61bdc735f0a655c89e4eb58174146a7fc63b56c06bacdb74c5cb038cc33281a75f10a3848db533a993eea749ac5424a0170afd18541c630f2df97ddf7a0e7f04ee349b690041ab2853c7ce28c3acbadf82b566262aad4f7e977c122072c17aac280b28b1de21de6efa7f6429c662e3df2e6691430bdfb73b8914468ae5d246a378afc13bb9e8c18c077e4280410641c06e44202fa6aa12ef3fd97ca3cdd5887f25420dc7ff1220776cfee6efd5d9ba26a61976ab8c34836af29a638cbcff8c2560c3cb90cd064c67e09d9a807b83ad44aefe816f811837add384310a67bcdc4994cb3b49fb5c630a5657b2b6009b19821c19dfa4b969f3a44c33e","plain_sha256":"210110d574933fa028fb55162a156c9dba2bd646f518612ef120baa65fccaa86","resource":16,"sha256":"188286fd7d8d33474513f5ebb04b2c50aa48fe176c8ff50cea2329d443178914","size":692,"text":"16\\t合成助手\\t3\\t5\\t0\\t4\\t8\\r\\n相传从离鲁狄斯很远的东部国家阿特莱伊亚漂流来的人收集阿特莱伊亚金币\\t\\t\\t\\t\\t\\t\\r\\n\\"喜欢闪闪发光东西的变异大红鹰,翁克来斯,苏德特日都叼着金币走了\\"\\t\\t\\t\\t\\t\\t\\r\\n闪烁的是变异博士鹰和博士鹰，红叶也喜欢，好像这些怪物把金币都叼走了\\t\\t\\t\\t\\t\\t\\r\\n金币和给宠物搭配的道具可以交换，去看看怎么样？\\t\\t\\t\\t\\t\\t\\r\\n是怪物勇士吗？是.我是合成助手’宙斯 克拉里’。既恢复石化了的宠物，又合成。为诞生优秀的宠物骑士，无惧千万次的失败的话常常见我就可以。\\t\\t\\t\\t\\t\\t\\r\\n跟随你的宠物的名字太没个性了。也许它们自己都不喜欢!\\t\\t\\t\\t\\t\\t\\r\\n和怪物作战时丢失了宠物，不要太伤心了。为什么？因为我可以让死掉的宠物复活\\t\\t\\t\\t\\t\\t\\r\\n我不好看吗？实际上我后面的武器商人喜欢我。但我不喜欢他~~\\t\\t\\t\\t\\t\\t\\r\\n恢复宠物@合成@确认合成技巧@宠物名变更@销售宠物\\t\\t\\t\\t\\t\\t\\r\\n"},{"filename":"N0017.sct","hex":"305afb298e9341a6859831f498a04f19062be26bdba0ec6a89c288b98a2fc7759b88caf429f272394087972b0a46b1aa47ebfb40718c8cedd0ec4224d977ff9f5dbb79925378195e6a0581471cfc7bae53f386b5ce67982d9b1f9bde1cba30e4c2e6bbea1b9935f9de0018e761e1ba5143ee5799f751141d7facbfd967a3477cb27571f1d22341acd02c936a1297119976ae3e7a7bdf01f435f873a29a976c7edd149032ed97c9a3ea02b7c737885827d79f22862ec839b202c912dd325b5a033de9b38662095c57ae8b27de0e64ddd6d7511fb537d766520b6cca065343975053e030e4326c138a880170afd586f2068399e1c9d8bab8e2c24cbd2d93832b14e5d83626819e57cfb68033401012c1b39aea73dd581252719cb597dca04c93be213411369945a427318b85534e27ccd902e7885170f5ffeca88d4a3bb402b89045bd22ed286669204d0f993d798218be309483c5aa60a72f80dc551df97c9d3f667e87ea65f81282d4600cf428b3dd2d59a55892ad00024e029eaa1bf4c28806861d7f84a25b104ef42b94677d8222881ca844396513b50d8d23ad70518defa325dd218e072134d1fd71bbc11b8c70359ff6188c33d057ab08c870da5f220d1e7743163587d2e38816f77dab5772b5afef4938d26ecc682d250386027a3ed35979985ef061751ef0a2ce891c00445ccd7191d5bbf1d7a3fb994ae42bc7946963baa73550a39759c5bb5beef4a2a0731d3c9900da581e0e6b863699c2ea266c7f9ff5d7855ffb67514af59add121cc0fc05abea0b938faee7b88d6b3bf1b85957a372c42a9d","plain_sha256":"cdb5625c65039f23439db72f0b64c5e7588b73a8ff4990889d0d49b8199693f8","resource":17,"sha256":"a3118879511c898cc9805bd878e4111d60b79703b2903cde875d2de6e254b93e","size":581,"text":"17\\t合成助手\\t3\\t5\\t0\\t4\\t7\\r\\n相传从离鲁狄斯很远的东部国家阿特莱伊亚漂流来的人收集阿特莱伊亚金币\\t\\t\\t\\t\\t\\t\\r\\n\\"喜欢闪闪发光东西的变异大红鹰,翁克来斯,苏德特日都叼着金币走了\\"\\t\\t\\t\\t\\t\\t\\r\\n闪烁的是变异博士鹰和博士鹰，红叶也喜欢，好像这些怪物把金币都叼走了\\t\\t\\t\\t\\t\\t\\r\\n金币和给宠物搭配的道具可以交换，去看看怎么样？\\t\\t\\t\\t\\t\\t\\r\\n是怪物勇士啊。但了成为宠物骑士只打斗是不行的。合成是熟悉之后才最好。别把自己想的可怜.@你带着的宠物也希望能合成\\t\\t\\t\\t\\t\\t\\r\\n选择栏点击恢复宠物，恢复已石化的宠物\\t\\t\\t\\t\\t\\t\\r\\n宠物的名字不帅气。带来给我。我会起很帅气的名字。当然，不是免费的\\t\\t\\t\\t\\t\\t\\r\\n恢复宠物@合成@确认合成技巧@宠物更名@销售宠物\\t\\t\\t\\t\\t\\t\\r\\n"},{"filename":"N0028.sct","hex":"3355fb2897983cc3979c08f498a04f19062be26bdda0ec76a0a5f9b48f21c302ecf2b68467eb02572a84b3556a3af0da4196e2517084b7ffd1ec2925bf619457a372c42e9ebdd82f69019a4456fe4c2e5aeef4ad4912df5486ac5d64dc0f852e0184c7b06ec03fc3a62517b998ccf63056aa0a93a9bccff8c2560c38be","plain_sha256":"9d87d297b5f077d1e064c79b61abc8802dd412210e9eb5c4963449bc2b063709","resource":28,"sha256":"fde02623c2873603aaf4d7ef114ccdf7e1b8c8e643b7dbefd05eeecd3c5a3e6b","size":125,"text":"28\\t恢复宠物\\t3\\t5\\t0\\t4\\t1\\r\\n由于怪物的袭击，很多人牺牲了。你也要小心\\t\\t\\t\\t\\t\\t\\r\\n恢复宠物@合成@确认合成技巧@宠物名变更@销售宠物\\t\\t\\t\\t\\t\\t\\r\\n"},{"filename":"N1348.sct","hex":"305ec6ab48ea56c5bb93413c14a04c210e2be66bdca4d39460462e07","plain_sha256":"65c7538a3247eb20105b1f052a6f7a4e6dab2a856a1c2f824804d19cec36f3ca","resource":1348,"sha256":"01c54260a997479eb0a6c1870efe66cf3b4a2558418ccd2ee26a9638d0eca381","size":28,"text":"1348\\t兽的力量\\t618\\t0\\t0\\t51\\t0\\r\\n"},{"filename":"N1420.sct","hex":"3059c0a348e02dc399e7233c0d68c5190010e66bdca4d6ac5c472a3d54e5","plain_sha256":"bd59477e9ffe8ac657dde247ffd166d055578bdf9b1953db9e5976130e303a04","resource":1420,"sha256":"4f2703a3f06567c8c8e68a66626e4ab0414ffb85b157308d9fb0d7e70acf7d90","size":30,"text":"1420\\t昆虫的力量\\t620\\t0\\t0\\t51\\t0\\r\\n"}],"source_root":"/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script"}'
ARCHIVE_SHA256 = 'edb3eedc546a6af4491fb26a506f93182a599a2095b0d42fc474f79fa54f2d38'
ARCHIVE = json.loads(ARCHIVE_JSON)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_record(record):
    raw = bytes.fromhex(record['hex'])
    require(len(raw) == record['size'] and digest(raw) == record['sha256'], 'Archived SCT differs')
    plain = crypt(raw, 123, TABLE[500])
    require(digest(plain) == record['plain_sha256'], 'Decoded SCT digest differs')
    text = plain.decode('gb18030', errors='strict')
    require(text == record['text'] and text.encode('gb18030') == plain, 'SCT text differs')
    lines = text.splitlines()
    header = lines[0].split('\t')
    require(len(header) == 7 and header[0] == str(record['resource']), 'Header identity/shape differs')
    values = [int(header[i]) for i in (2, 3, 4, 5, 6)]
    sprite, loop_delay_flag, raw_field4, menu_type, body_count = values
    require(0 <= sprite < 1000 and all(0 <= n <= 255 for n in values[1:]), 'Header range differs')
    rows = [line.split('\t') for line in lines[1:]]
    require(all(len(row) == 7 and row[1:] == [''] * 6 for row in rows), 'Text row shape differs')
    if menu_type == 4:
        require(len(rows) == body_count + 1, 'Body/menu row count differs')
        body = [row[0] for row in rows[:body_count]]
        menu = rows[-1][0]
        require(menu.split('@')[0] == '恢复宠物', 'Expected first revive option')
    else:
        require(menu_type == 51 and body_count == 0 and not rows, 'Unexpected unsupported menu shape')
        body, menu = [], None
    return dict(resource=record['resource'], filename=record['filename'], size=record['size'],
                sha256=record['sha256'], header=header, name=header[1], sprite=sprite,
                sprite_mapping=f'np{sprite:03d}', loop_delay_flag=loop_delay_flag,
                raw_field4=raw_field4, menu_type=menu_type, body_count=body_count,
                body=body, menu_text=menu, service_candidate=menu_type == 4,
                art_source_verified=False)


def check_archive():
    require(digest(ARCHIVE_JSON.encode('utf-8')) == ARCHIVE_SHA256, 'Archive digest differs')
    require(digest((ROOT / 'gateway/cipher-table.json').read_bytes()) == ARCHIVE['cipher_table_sha256'],
            'Repository cipher table differs')
    evidence_bytes = (ROOT / ARCHIVE['deployment_evidence']).read_bytes()
    require(digest(evidence_bytes) == ARCHIVE['deployment_sha256'], 'T220 evidence differs')
    evidence = json.loads(evidence_bytes)
    require(evidence['status'] == 'configuration_observed' and evidence['console_logged_out'] is True,
            'Expected successful historical T220 observation')
    expected_rows = [(16,152,42),(17,152,155),(28,119,108),(1348,150,93),(1420,148,93)]
    require(evidence['npcs'] == [dict(idx=r,type=4,birth_zone_idx=57,birth_zone_x=x,birth_zone_y=y)
                              for r,x,y in expected_rows], 'T220 fixed rows differ')
    require([r['resource'] for r in ARCHIVE['records']] == [r for r,_,_ in expected_rows], 'Resource set differs')
    require(all(r['filename'] == f"N{r['resource']:04d}.sct" for r in ARCHIVE['records']), 'Filename differs')
    parsed = [parse_record(record) for record in ARCHIVE['records']]
    require([p['resource'] for p in parsed if p['service_candidate']] == [16,17,28], 'Candidate set differs')
    return parsed


def check_full_source():
    # No path arguments, glob, directory enumeration or fallback.
    fixed = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script')
    require(str(fixed) == ARCHIVE['source_root'], 'Fixed root differs')
    observed = []
    for record in ARCHIVE['records']:
        path = fixed / record['filename']
        try:
            with path.open('rb') as stream:
                raw = stream.read(65537)
        except FileNotFoundError:
            observed.append(dict(resource=record['resource'], status='missing'))
            continue
        require(len(raw) <= 65536, f"{record['filename']}: bounded input exceeded")
        require(raw == bytes.fromhex(record['hex']) and digest(raw) == record['sha256'],
                f"{record['filename']}: source differs")
        observed.append(dict(resource=record['resource'], status='present', sha256=digest(raw)))
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--archive-only', action='store_true')
    mode.add_argument('--full-source', action='store_true')
    parser.add_argument('--excerpts', action='store_true')
    args = parser.parse_args()
    parsed = check_archive()
    observed = check_full_source() if args.full_source else None
    missing = [r['resource'] for r in observed or [] if r['status'] == 'missing']
    result = dict(tool='T227', mode='full-source' if args.full_source else 'archive-only',
                  status='missing_source' if missing else 'pass',
                  archive_sha256=ARCHIVE_SHA256, archived_bytes=sum(r['size'] for r in ARCHIVE['records']),
                  candidates=[16,17,28], mismatched_menu_type=[1348,1420], missing=missing,
                  current_entity_verified=False, tax_observed=False, service_enabled=False,
                  sources=observed)
    if args.excerpts:
        result['records'] = parsed
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())
