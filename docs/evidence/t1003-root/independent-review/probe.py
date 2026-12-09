"""Offline AST-extracted selection probe against pinned pre-T1003 source.
No gateway/client construction, transport, network, database or subprocess.
This executes only selection/strict-equality/parser functions with synthetic data.
"""
import ast
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
from types import ModuleType, SimpleNamespace

BASE = Path(__file__).parent
SRC = BASE / 'reviewed-source'

def function(path, name, owner=None):
    tree = ast.parse((SRC/path).read_text())
    nodes = tree.body
    if owner:
        nodes = next(n for n in nodes if isinstance(n, ast.ClassDef) and n.name == owner).body
    node = next(n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SRC/path), 'exec'), globals())

SAFE_INTEGER = 2**53-1
function('gateway/pet_summon_session.py','strict_equal')
function('gateway/entry.py','entity_motion')
function('gateway/owner_snatcher_session.py','_owner_snatcher_selection','OwnerSnatcherSession')
bridge = ModuleType('bridge'); bridge.now = lambda: 1000; sys.modules['bridge'] = bridge
entity = dict(kind=4,id=27,key='4:27',resource=89,entry_generation=1,
              hp=100,status=0,cell=[20,20],target=[20,20],deadline=0,budget=5)
owner = dict(position_valid=True,generation=0,cell=[20,20],target=[20,20])
b = SimpleNamespace(motion_proof=True,motion_attack_tainted=False,
    latest={0:owner},skill_cooldown_until=0)
b._evasion_snapshot=lambda:dict(role=dict(stats=[0]*11+[100]))
b.owner_snatcher_capability_view=lambda:dict(level=7,max_distance=8)
b._owner_snatcher_target=lambda target:entity
obj=dict(expected=dict(level=7,mp=100),target=dict(key='4:27',resource=89,entry_generation=1))

def selection(frozen=None): return _owner_snatcher_selection(b,obj,frozen)
def receive(c,t):
    body=struct.pack('<BHB4BI',0x78,(4<<13)|27,5,*c,*t,0)
    entity.update(entity_motion(body),received_ms=123.456)
def refused(frozen=None):
    try: selection(frozen)
    except ValueError: return True
    return False

result={}
initial=selection()
receive([20,20],[22,20])
result['baseline_moving_monster_rejected']=refused()
receive([20,20],[20,20])
initial=selection()
receive([21,20],[21,20]); receive([20,20],[20,20])
result['baseline_A_B_A_final_frozen_comparison_passes']=not refused(initial)
receive([20,20],[20,20])
result['baseline_repeated_identical78_passes']=not refused(initial)
entity['motion_revision']=0
initial=selection()
receive([21,20],[21,20]); entity['motion_revision']+=1
receive([20,20],[20,20]); entity['motion_revision']+=1
result['added_revision_makes_A_B_A_frozen_comparison_reject']=refused(initial)
initial=selection()
receive([20,20],[20,20]); entity['motion_revision']+=1
result['added_revision_makes_identical78_frozen_comparison_reject']=refused(initial)
# Request ingress must compare browser preview's revision with gateway revision.
# Snapshotting only after ingress adopts the changed revision and cannot fix it.
preview_revision=entity['motion_revision']
receive([20,20],[20,20]); entity['motion_revision']+=1
result['fresh_ingress_snapshot_alone_passes']=not refused(selection())
result['explicit_expected_revision_rejects_stale_preview']=preview_revision != entity['motion_revision']
assert all(result.values()), result
(BASE/'probe-result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
