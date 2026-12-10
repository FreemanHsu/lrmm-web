"""T1416 root-only proposal. Pure; no clocks/positions are synthesized.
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

def party_motion(s):
    """Owner proof is explicit; native pet76 uses its current slot generation.

    Standalone.authoritative_update only adds position_valid to slot0. Fresh
    pet entry has that flag, but replacing it with a decoded76 need not retain
    it. An explicit invalid/resync flag still fails for every participant.
    """
    active = {}
    for key, pet in s['world']['pets'].items():
        if pet['storage'] != 0:continue
        slot, generation = pet['slot'], pet.get('generation')
        require(type(slot) is int and 0 <= slot <= 2 and key == f'0:{slot}'
                and type(generation) is int and generation > 0, 'Invalid active pet identity')
        active[slot+1] = generation
    rows = s['latest']; slots = [m.get('slot') for m in rows]
    require(all(type(slot) is int for slot in slots) and len(slots) == len(set(slots))
            and set(slots) == {0, *active}, 'Current complete party motions required')
    for m in rows:
        slot = m['slot']
        require(m.get('position_valid', True) is True and not m.get('position_requires_resync'),
                'Explicit invalid party motion')
        if slot == 0:
            require(m.get('position_valid') is True and type(m.get('generation')) is int
                    and m['generation'] >= 0, 'Authoritative owner position required')
        else:
            require(type(m.get('generation')) is int and m['generation'] == active[slot]
                    and type(m.get('motion_revision')) is int and m['motion_revision'] >= 0,
                    'Current pet motion generation required')
        require(all(type(m.get(k)) is list and len(m[k]) == 2
                    and all(type(v) is int and 0 <= v <= 255 for v in m[k])
                    for k in ('cell', 'target'))
                and type(m.get('budget')) is int and 0 <= m['budget'] <= (31 if slot else 32)
                and ((type(m.get('deadline')) is int and 0 <= m['deadline'] <= 0xffffffff) or _stationary_seed(s,m))
                and type(m.get('received_ms')) in (int,float) and m['received_ms'] >= 0,
                'Complete native party motion fields required')
