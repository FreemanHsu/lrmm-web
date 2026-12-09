"""Offline T882 counterexample: complete owner BC03 has 33 bytes."""
import json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tests/browser'))
from test_area_stun_live import damage13_proofs, verify_damage13_receipt
stats=[0]*14
stats[11]=100
body=b'\xbc\x03'+struct.pack('<14H',*stats)+b'\0\0\x05'
area=struct.pack('<BHBHBHBH',0x95,(3<<13)|22,4,27,1,13,2,0)
proof=damage13_proofs([{'epoch':7,'data':b.hex()} for b in (body,area)],7,22,{'key':'4:27'},200)
op=dict(status='confirmed',mp_observed=True,area_observed=True,raw_result=1,results=[])
try:
    verify_damage13_receipt(op,proof)
    verdict='accepted'
except AssertionError as error:
    verdict=str(error)
print(json.dumps(dict(owner_bc_length=len(body),real_mp_before=200,real_mp_after=100,proof=proof,driver_verdict=verdict),indent=2))
assert len(body)==33
if '--expect-fixed' in sys.argv:
    assert proof['adjacent_mp_debits'] and verdict=='accepted'
else:
    assert not proof['adjacent_mp_debits'] and verdict!='accepted'
