"""Server-authoritative combat/items. See docs/research/combat-packets-evidence.txt."""
import struct
from entry import Reader

def item_record(r):
    b=r.take(12)
    return {'item':int.from_bytes(b[:2],'little'),'count':int.from_bytes(b[2:4],'little'),
            'option':b[4],'option_level':b[5],'duration':int.from_bytes(b[6:10],'little'),
            'synergy':b[10],'synergy_level':b[11]}

def inventory_entry(body):
    r=Reader(body)
    if r.u8()!=0x68:raise ValueError('Not an inventory snapshot')
    result={'pocket':{},'equipment':{}}
    for name,limit in [('pocket',80),('equipment',15)]:
        count=r.u8()
        if count>limit:raise ValueError('Inventory count out of bounds')
        for _ in range(count):
            slot=r.u8()
            if slot>=limit or str(slot)in result[name]:raise ValueError('Invalid inventory slot')
            result[name][str(slot)]={'slot':slot,**item_record(r)}
    r.finish();return result

def inventory_delta(body):
    r=Reader(body)
    if r.u8()!=0x85:raise ValueError('Not a pocket update')
    slot,mode=r.u8(),r.u8()
    if slot>=80 or mode not in (0,1,2):raise ValueError('Invalid pocket update')
    item={'slot':slot,**item_record(r)}if mode==1 else None
    r.finish();return slot,item

def ground_entry(body):
    if len(body)!=11 or body[0]!=0x70:raise ValueError('Invalid ground item')
    identity,item,count,x,y=struct.unpack_from('<HIHBB',body,1)
    result={'id':identity&8191,'kind':identity>>13,'cell':[x,y]}
    if result['kind']==1:result.update(resource=item,variant=count)
    else:result.update(item=item,count=count)
    return result

def attack_request(target,actor=3):
    if type(target)is not int or not 0<=target<1024 or type(actor)is not int or not 0<=actor<=3:
        raise ValueError('Invalid attack target or actor')
    # Client 0x41c770 / 0x41c860; monster targets bypass CheckClientInfo.
    return struct.pack('<BHIB',0x7a,actor<<13|4<<10|target,0,0)

def attack_event(body,player_id):
    if len(body)==8 and body[0]==0x7b:
        packed,flags,damage,extra=struct.unpack_from('<HBHH',body,1)
        source=f'{packed>>13}:{player_id}';target=f'{(packed>>10)&7}:{packed&1023}'
    elif len(body)==10 and body[0]==0x7c:
        a,b,flags,damage,extra=struct.unpack_from('<HHBHH',body,1)
        source=f'{a>>13}:{a&8191}';target=f'{b>>13}:{b&8191}'
    else:raise ValueError('Invalid ordinary attack result')
    return {'source':source,'target':target,'flags':flags,'damage':damage,'extra':extra,'opcode':body[0]}


def observe_combat_entry(entries, entity):
    """Remember monster IDs across 6D removals, scoped to one map entry."""
    if entity['kind'] != 4:
        return
    key, generation = entity['key'], entity['entry_generation']
    previous = entries.get(key)
    if previous is None or previous[0] != generation:
        # A first sighting can show spectators' hits. Once reused, only a
        # fresh command from a specific local actor establishes a new binding.
        entries[key] = (generation, None if previous is None else set())


def bind_combat_actor(entries, key, generation, actor):
    current = entries.get(key)
    if current and current[0] == generation and current[1] is not None:
        current[1].add(actor)


def bind_attack_event(event, world, entries):
    """Return an attributable HP target. Keep uncertain results as logs only.

    Neither 7B nor 7C contains a spawn number. A 78 or 6E may change the
    current monster without introducing a new generation. Only full entries
    call observe_combat_entry. These bindings never create attack requests.
    """
    entities = world['entities']
    after_death = False
    for role in ('source', 'target'):
        key = event[role]
        if not key.startswith('4:'):
            continue
        monster = entities.get(key)
        current = entries.get(key)
        if not monster:
            event[role + '_unresolved'] = True
            return None
        generation = monster.get('entry_generation')
        if current:
            observed, actors = current
            fresh = (role == 'target' and event['opcode'] == 0x7b and
                     actors is not None and any(event['source'] == f"{actor}:{world['player']['entity_id']}"
                                                for actor in actors))
            if observed != generation or (actors is not None and not fresh):
                event[role + '_unresolved'] = True
                return None
        if generation is not None:
            event[role + '_entry_generation'] = generation
        if monster.get('status') == 1:
            # A 6E death can precede the last 7B/7C. Keep the verified
            # name until 6D, but never emit a second HP update or death.
            if current is None or generation is None:
                event[role + '_unresolved'] = True
                return None
            after_death = True
    if after_death:
        event['received_after_death'] = True
        return None
    return entities.get(event['target'])

def counter_context(event, world, epoch, entry, effects):
    """Record coincident slot 3. A normal hit can have the same private result."""
    hero = world['player']
    owner = hero.get('entity_id')
    flags, damage, extra = (event.get(k) for k in ('flags','damage','extra'))
    if (event.get('opcode') != 0x7b or type(owner) is not int or not 0 <= owner < 8192
            or event.get('source') != f'3:{owner}' or hero.get('status') != 0 or hero.get('hp',0) <= 0
            or type(flags) is not int or not 0 <= flags <= 255 or flags & 3 != 1
            or type(damage) is not int or not 0 < damage <= 65535 or type(extra) is not int or extra != 0
            or type(entry) is not int or entry <= 0 or type(epoch) is not int or epoch < 0
            or effects is None or not effects.complete or effects.epoch != epoch
            or effects.entity != owner or (3,3) not in effects.active
            or any(event.get(k) for k in ('source_unresolved','target_unresolved','received_after_death'))):
        return None
    target = world['entities'].get(event['target'])
    generation = event.get('target_entry_generation')
    if (not target or target.get('kind') != 4 or target.get('status') != 0
            or type(target.get('id')) is not int or not 0 <= target['id'] < 1024
            or target.get('key') != event['target'] or event['target'] != f"4:{target['id']}"
            or type(generation) is not int or generation <= 0 or target.get('entry_generation') != generation):
        return None
    return {'entry_generation': entry}


def incoming_miss(event, world, epoch, entry, effects):
    """7C ordinary monster attack against the owner. Never infer the cause of a miss."""
    actor = world['player'].get('entity_id')
    generation = event.get('source_entry_generation')
    if (type(actor) is not int or not 0 <= actor < 8192 or event['target'] != f'3:{actor}'
            or type(entry) is not int or entry < 1 or type(epoch) is not int or epoch < 0
            or type(generation) is not int or generation < 1
            or any(event.get(k) for k in ('source_unresolved', 'target_unresolved', 'received_after_death'))
            or any(type(event.get(k)) is not int or event[k] != value
                   for k, value in (('opcode', 0x7c), ('flags', 0), ('damage', 0), ('extra', 0)))):
        return None
    monster = world['entities'].get(event['source'])
    if (not monster or monster.get('kind') != 4 or monster.get('status') != 0
            or type(monster.get('id')) is not int or not 0 <= monster['id'] < 8192
            or monster.get('key') != event['source'] or event['source'] != f"4:{monster.get('id')}"
            or monster.get('entry_generation') != generation):
        return None
    # Same result with or without effect slot 1. Preserve only the state seen
    # at receipt. The packet has no indication of a prevented hit.
    active = (world['player'].get('status') == 0 and world['player'].get('hp', 0) > 0
              and effects is not None and effects.epoch == epoch and effects.complete
              and effects.entity == actor and (1, 1) in effects.active)
    return {'entry_generation': entry, 'evasion_observed': active}


def remote_skill_observation(world, first_seen, skill):
    """Bind a 9A to first-sighting entities. This is never an asset or hit receipt."""
    if not world or skill['source_kind'] > 3:
        return {}
    me = world.get('player', {}).get('entity_id')
    source_id = skill['source_id']
    if me is None or source_id == me:
        return {}
    # Only another hero or their pet acting on a monster or their own team.
    if skill['target_kind'] != 4 and skill['target_id'] != source_id:
        return {}
    entities = world.get('entities', {})
    owner_key = f'3:{source_id}'
    owner = entities.get(owner_key)
    if (not owner or owner.get('kind') != 3 or type(first_seen.get(owner_key)) is not int
            or first_seen[owner_key] <= 0 or first_seen[owner_key] != owner.get('entry_generation')):
        return {}
    result = {}
    for role in ('source', 'target'):
        kind = skill[role + '_kind']
        key = f"{kind}:{skill[role + '_id']}"
        actor = entities.get(key)
        generation = first_seen.get(key)
        if (not actor or actor.get('kind') != kind or type(generation) is not int
                or generation <= 0 or actor.get('entry_generation') != generation
                or kind < 3 and actor.get('owner_entry_generation') != first_seen[owner_key]):
            return {}
        result[role] = key
        result[role + '_entry_generation'] = generation
    return result
