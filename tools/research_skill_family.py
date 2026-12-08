#!/usr/bin/env python3
"""T692 read-only archive/original verifier. Never SQL, network or game IO."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from skill_family_profiles import original_profile

ARCHIVE = ROOT/'docs/evidence/t692-skill-family.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(full_source=False):
    archive = json.loads(ARCHIVE.read_text())
    for window in archive['code']:
        assert sha(bytes.fromhex(window['hex'])) == window['sha256']
    keys = set()
    for row in archive['skill_data']:
        raw = bytes.fromhex(row['hex'])
        marker, skill, level, mp, distance, radius, sp, duration, cooldown = struct.unpack('<6BHII',raw)
        assert marker == 255 and distance == 8 and radius == 0
        assert (skill, level) not in keys
        keys.add((skill, level))
        profile = original_profile(skill, level)
        assert profile and (profile.mp_cost, profile.required_sp, profile.duration_ms, profile.cooldown_ms) == (mp,sp,duration,cooldown)
    assert keys == {(s,l) for s,n in ((1,7),(2,7),(3,5),(7,5)) for l in range(1,n+1)}
    # Pinned payload comparison only, NOT a general MyISAM decoder. Identical
    # dynamic-record flags and same string widths preserve all field positions.
    for row in archive['skill_property']:
        raw = bytes.fromhex(row['hex'])
        profile = original_profile(row['skill'],1)
        assert len(raw)==44 and raw[:6] == bytes.fromhex('030027019202')
        assert raw[6]==profile.skill and raw[7]==9 and raw[17]==raw[26]==8
        assert raw[18:26].decode()==profile.target_class
        assert raw[27:35].decode()==profile.pk_target_class
        assert raw[35]==1 and raw[36]==profile.effect
        assert raw[37] == {1:7,2:7,3:5,7:5}[profile.skill]
        assert raw[38]==2 and raw[43]==0
    for row in archive['excluded_property']:
        raw = bytes.fromhex(row['hex'])
        assert raw[6] == row['skill'] and raw[:6] != bytes.fromhex('030027019202')
        if row['skill'] in (4,5,8):
            assert raw[18:26] == b't0000001' and raw[27:35] == b't0001111'
    for row in archive['excluded_area_data']:
        raw = bytes.fromhex(row['hex'])
        assert raw[1] == row['skill'] and raw[2] == 1 and raw[5] == 4
    reference = ROOT/'docs/evidence/t442-evasion-configuration-01.json'
    assert sha(reference.read_bytes()) == archive['reference_sha256']
    assert json.loads(reference.read_text())['configuration']['skill_property'] == original_profile(1,1).configuration()['skill_property']
    if full_source:
        from research_inventory import SERVER, SERVER_ASM, HASHES, virtual_read
        from research_skill_basics import static_files
        binary = SERVER.read_bytes()
        assert sha(binary) == archive['server_sha256'] == HASHES['server']
        assert sha(SERVER_ASM.read_bytes()) == archive['server_asm_sha256'] == HASHES['server_asm']
        for window in archive['code']:
            raw = bytes.fromhex(window['hex'])
            assert virtual_read(binary,int(window['va'],16),len(raw)) == raw
        tables = static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
        assert {name:sha(data) for name,data in tables.items()} == archive['table_sha256']
        for rows,name in ((archive['skill_data']+archive['excluded_area_data'],'s_SkillData.MYD'),(archive['skill_property']+archive['excluded_property'],'s_SkillProperty.MYD')):
            for row in rows:
                raw=bytes.fromhex(row['hex'])
                assert tables[name][row['offset']:row['offset']+len(raw)] == raw
    return dict(profiles=len(keys), property_rows=4, code_windows=len(archive['code']),
                original_sources_verified=full_source, live_verified=False)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source',action='store_true')
    args=parser.parse_args()
    print(json.dumps(verify(args.full_source),sort_keys=True))
