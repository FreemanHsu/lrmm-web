"""Finite offline T882 checks; all fixture writes confined to var/t882."""
import asyncio, json, struct, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
tempfile.tempdir=str(Path(__file__).resolve().parent)
sys.path.insert(0,str(ROOT/'tests/unit'))
from test_area_damage_session import AreaDamageSessionTests
from skill_packet_capture import skill_capture

async def check():
    fixture=AreaDamageSessionTests('test_wire_real_lock_mp_then95_non_target_assets')
    await fixture.asyncSetUp()
    try:
        await fixture.learn(2)
        fixture.obj['expected']['level']=2
        await fixture.submit()
        await fixture.area(level=2)
        hp_before_bc=fixture.entity()['hp']
        stats=list(fixture.b.world['player']['stats']);stats[11]=100
        body=b'\xbc\x03'+struct.pack('<14H',*stats)+b'\0\0\x05'
        await fixture.receive(body)
        op=fixture.result()
        assert len(body)==33 and op['status']=='confirmed' and op['mp_observed']
        assert hp_before_bc==77==fixture.entity()['hp'] and len(fixture.frames)==1
        captured=[]
        for result in (0,2,3,4,5,6,7,8,9,14,255):
            raw=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|27,result,13,0xabcd)
            safe=skill_capture(raw,fireball_level=5)
            assert bytes.fromhex(safe['data'])[6:8]==b'\0\0'
            assert safe['redactions']==[dict(offset=6,length=2,reason='server_bytes_without_initialization_guarantee')]
            captured.append(result)
        return dict(synthetic=True,owner_bc_length=len(body),status=op['status'],hp_after_first95=hp_before_bc,hp_after_bc=fixture.entity()['hp'],wire_frames=len(fixture.frames),redacted_99_results=captured)
    finally:
        await fixture.asyncTearDown()

print(json.dumps(asyncio.run(check()),indent=2))
