import ast,hashlib,json
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1416'
text=(R/'tests/browser/test_map113_live.py').read_text();tree=ast.parse(text)
f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='party_motion')
original=ast.get_source_segment(text,f)
old="and type(m.get('deadline')) is int and 0 <= m['deadline'] <= 0xffffffff"
new="and ((type(m.get('deadline')) is int and 0 <= m['deadline'] <= 0xffffffff) or _stationary_seed(s,m))"
assert original.count(old)==1
header='''"""T1416 root-only proposal. Pure; no clocks/positions are synthesized.
Caller must retain original full lifecycle/assets/current context validation.
Install only into a root-private map module instance, never the shared module.
"""
import math

def require(value,message):
    if not value:raise AssertionError(message)

def _stationary_seed(s,m):
    if 'deadline' not in m or m['deadline'] is not None or type(m.get('slot')) is not int or m['slot'] not in (1,2,3):return False
    owners=[v for v in s['latest'] if v.get('slot')==0]
    if len(owners)!=1:return False
    owner=owners[0];pet=s['world']['pets'].get('0:'+str(m['slot']-1))
    if pet is None:return False
    clock=lambda n:type(n) in (int,float) and math.isfinite(n) and n>=0
    return (type(m.get('active_slot')) is int and m['active_slot']==m['slot']-1
        and type(m.get('motion_revision')) is int and m['motion_revision']==0
        and m.get('position_source')=='owner_stationary_report' and m.get('position_valid') is True
        and not m.get('position_requires_resync') and owner.get('position_valid') is True
        and not owner.get('position_requires_resync') and s['pending'] is None and not s['world']['combat']['target']
        and m['cell']==m['target']==owner['cell']==owner['target']
        and type(m.get('delay_ms')) is int and m['delay_ms']==0
        and type(pet.get('budget')) is int and 0<=pet['budget']<=255
        and type(m.get('budget')) is int and m['budget']==min(pet['budget'],31)
        and all(clock(n) for n in (owner.get('received_ms'),m.get('received_ms'),s.get('bridge_ms')))
        and owner['received_ms']<=m['received_ms']<=s['bridge_ms']
        and s['bridge_ms']-m['received_ms']<=180000)

'''
(O/'stationarity_scope.py').write_text(header+original.replace(old,new)+'\n')
(O/'root-wiring.txt').write_text('''Replace the ordinary global import of current/party_motion in this root wrapper only:

map_scope = module('t1416_private_map_scope', 'tests/browser/test_map113_live.py')
seed_scope = module('t1416_stationarity_scope', 'var/t1416/stationarity_scope.py')
map_scope.party_motion = seed_scope.party_motion
current, party_motion = map_scope.current, map_scope.party_motion

Include var/t1416/stationarity_scope.py in the frozen source set. Keep scope's
existing current(), party_motion(), owner cell and all-cell==target checks.
Do not mutate test_map113_live as imported by other helpers. Do not replace any
snapshot/latest fields or assign a made-up deadline. Existing full lifecycle
and asset guards still prove the pet and its generation; this is only position
stationarity. Root independently owns any continuation authorization; do not
replay active0's already confirmed summon.
''')
print('proposal written')
