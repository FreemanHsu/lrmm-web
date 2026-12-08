"""Offline root verification of finite skill allocation/effect/MP recovery evidence."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from gameplay import inventory_entry, inventory_delta
from entry import map_entry
from skills import skill_list, skill_points
from skill_allocation import allocation_result
from skill_effects import skill_effects
from skill_cast import skill_alarm


def verify(directory):
    report_bytes = (directory / 'report.json').read_bytes()
    r = json.loads(report_bytes)
    data = (directory / 'packets.ndjson').read_bytes()
    raw = [json.loads(line) for line in data.splitlines()]
    assert r['status'] == 'passed' and r['actual_game_server'] and not r['synthetic_events']
    assert not r['errors'] and r['normal_close_verified'] and r['positive_mp_increase']
    assert hashlib.sha256(data).hexdigest() == r['raw_sha256']
    steps = {x['step']: x['state'] for x in r['steps']}
    first, last = steps['fresh_entry'], steps['recovered']
    epoch, recovery = first['epoch'], last['epoch']
    assert recovery > epoch
    decoded = [(row, bytes.fromhex(row['data'])) for row in raw]
    for row, b in decoded:
        assert b[0] not in (0x98, 0x49)
        if b[0] in (0x47, 0x4a, 0x99):
            assert 'redactions' in row
            for redaction in row['redactions']:
                a, n = redaction['offset'], redaction['length']
                assert b[a:a+n] == bytes(n)
    def packets(e, op): return [b for row, b in decoded if row['epoch'] == e and b[0] == op]
    def one(e, op):
        found = packets(e, op); assert len(found) == 1
        return found[0]
    for state in (first, last):
        e, w = state['epoch'], state['world']
        assert inventory_entry(one(e, 0x68)) == w['inventory']
        p = map_entry(one(e, 0x66), 0)['player']
        assert p['name'] == '1707120702' and p['gold'] == w['player']['gold'] == 2815212
        assert p['stats'] == w['player']['stats']
        assert skill_list(one(e, 0x4a)) == w['skills']
        assert skill_points(packets(e, 0x46)[0]) == w['skill_points']
        assert one(e, 0x44)[1:].hex() == w['initial_sections']['0x44']['payload_hex']
    assert first['world']['skills'] == [dict(skill=1, level=1, allocated_sp=4)]
    assert last['world']['skills'] == [dict(skill=1, level=2, allocated_sp=8)]
    assert (first['world']['skill_points'], last['world']['skill_points']) == (10, 6)
    assert allocation_result(one(epoch, 0x47)) == dict(status=0, success=[dict(skill=1, level=2, allocated_sp=8)], failure=[])
    assert packets(epoch, 0x46)[-1] == b'\x46\x06\x00'
    actor = first['world']['player']['entity_id']
    assert skill_alarm(one(epoch, 0x99)) == dict(caster_kind=3, target_kind=3, target_id=actor, raw_result=1, skill=1)
    effects = [skill_effects(b) for b in packets(epoch, 0x45)]
    assert effects == [dict(kind=3, entity=actor, action=action, effects=[dict(skill=1, effect=1)]) for action in (0, 1)]
    assert packets(epoch, 0xbd) == [bytes.fromhex(v) for v in ('bd030b0300', 'bd030b0400', 'bd030b0f00')]
    assert inventory_delta(one(epoch, 0x85)) == (12, None)
    expected = deepcopy(first['world']['inventory']); del expected['pocket']['12']
    assert expected == last['world']['inventory']
    for key in ('quests', 'initial_sections'):
        if key == 'quests': assert first['world'][key] == last['world'][key]
    assert first['world']['initial_sections']['0x44'] == last['world']['initial_sections']['0x44']
    pet_fields = ('resource','name','level','sex','variant','record91','experience','base_experience','next_experience',
                  'synergy','equipment_slots','equipment_items','equipment_durations','stats','storage','slot')
    assert set(first['world']['pets']) == set(last['world']['pets'])
    for k, pet in first['world']['pets'].items():
        assert {f:pet[f] for f in pet_fields} == {f:last['world']['pets'][k][f] for f in pet_fields}
    assert [q['path'] for q in r['requests']] == ['/api/login','/api/characters/select','/api/skills/allocate',
            '/api/skill/self-effect','/api/inventory/use-stat','/api/resync','/api/logout']
    assert all(q['http_status'] == 200 for q in r['requests'])
    assert all(last['packet_counts'].get('zone:send:'+str(op),0) == 0 for op in (72,152,132))
    assert r['terminal_state']['phase'] == 'offline' and r['terminal_state']['transport']['last_close']['complete']
    return dict(status='verified', source_commit=r['source_commit'], actual_game_server=True,
        report_sha256=hashlib.sha256(report_bytes).hexdigest(), raw_sha256=r['raw_sha256'], raw_packets=len(raw),
        entries=[epoch,recovery], offline_epoch=r['terminal_state']['epoch'],
        skill=dict(id=1,level_before=1,level_after=2,allocated_before=4,allocated_after=8,sp_before=10,sp_after=6),
        cast_mp=[15,3], natural_regen=[3,4], item_mp=[4,15], used_item=3705, source_slot=12, remaining=0,
        gold_unchanged=2815212, six_full_pet_records_unchanged=True, defined_skill_fields_verified=True,
        undefined_skill_tails_redacted=True, completed_action_recovery=True, sql_save=False, partial_cut=False,
        whole_skill_family_accepted=False, windows_visual_comparison=False)


def verify_learning(directory):
    """Learning-path evidence shares codecs; do not import an executing driver."""
    from skill_learning import learned_skill
    from npc import npc_dialog
    rb=(directory/'report.json').read_bytes();r=json.loads(rb)
    data=(directory/'packets.ndjson').read_bytes();raw=[json.loads(line) for line in data.splitlines()]
    assert r['status']=='passed' and r['actual_game_server'] and not r['synthetic_events']
    assert r['normal_close_verified'] and not r['errors'] and r['source_hashes_stable']
    assert hashlib.sha256(data).hexdigest()==r['raw_sha256']
    steps={x['step']:x['state'] for x in r['steps']};first,last=steps['fresh_entry'],steps['recovered']
    epoch,recovery=first['epoch'],last['epoch'];assert recovery>epoch
    def packets(e,op):return [bytes.fromhex(x['data']) for x in raw if x['epoch']==e and int(x['data'][:2],16)==op]
    def one(e,op):
        rows=packets(e,op);assert len(rows)==1;return rows[0]
    for row in raw:
        body=bytes.fromhex(row['data']);assert body[0]!=0x98
        if body[0] in (0x49,0x47,0x4a,0x99):
            assert 'redactions' in row
            for redaction in row['redactions']:
                a,n=redaction['offset'],redaction['length'];assert body[a:a+n]==bytes(n)
    for state in (first,last):
        e,w=state['epoch'],state['world'];player=map_entry(one(e,0x66),0)['player']
        assert player['name']=='1707120702' and player['stats']==w['player']['stats'] and player['gold']==w['player']['gold']
        assert inventory_entry(one(e,0x68))==w['inventory']
        assert skill_list(one(e,0x4a))==w['skills']
        assert skill_points(packets(e,0x46)[0])==w['skill_points']
        assert one(e,0x44)[1:].hex()==w['initial_sections']['0x44']['payload_hex']
    assert learned_skill(one(epoch,0x49))==dict(skill=2,level=0,allocated_sp=0)
    assert int.from_bytes(one(epoch,0xbe)[1:],'little')==2810212
    assert [skill_points(b) for b in packets(epoch,0x46)]==[6,6,3]
    assert allocation_result(one(epoch,0x47))==dict(status=0,success=[dict(skill=2,level=1,allocated_sp=3)],failure=[])
    actor=first['world']['player']['entity_id']
    assert skill_alarm(one(epoch,0x99))==dict(caster_kind=3,target_kind=3,target_id=actor,raw_result=1,skill=2)
    assert [skill_effects(b) for b in packets(epoch,0x45)]==[
        dict(kind=3,entity=actor,action=a,effects=[dict(skill=2,effect=2)]) for a in (0,1)]
    assert bytes.fromhex('bd030b0800') in packets(epoch,0xbd)
    menus=[npc_dialog(b) for b in packets(epoch,0xa7)];assert len(menus)==6 and len({m['npc'] for m in menus})==1
    a,b=first['world'],last['world']
    assert a['player']['gold']==2815212 and b['player']['gold']==2810212
    assert a['skills']==[dict(skill=1,level=2,allocated_sp=8)]
    assert b['skills']==a['skills']+[dict(skill=2,level=1,allocated_sp=3)]
    assert (a['skill_points'],b['skill_points'])==(6,3)
    assert a['inventory']==b['inventory'] and a['quests']==b['quests']
    assert a['initial_sections']['0x44']==b['initial_sections']['0x44']
    fields=('resource','name','level','sex','variant','record91','experience','base_experience','next_experience',
            'synergy','equipment_slots','equipment_items','equipment_durations','stats','storage','slot')
    assert set(a['pets'])==set(b['pets']) and len(a['pets'])==6
    for key,pet in a['pets'].items():assert {f:pet[f] for f in fields}=={f:b['pets'][key][f] for f in fields}
    assert [v for i,v in enumerate(a['player']['stats']) if i!=11]==[v for i,v in enumerate(b['player']['stats']) if i!=11]
    counts=steps['before_recovery']['packet_counts'];moves=r['actual_moves']
    for op,count in ((0x72,moves),(0xa6,6),(0x48,1),(0x98,1)):
        assert counts['zone:send:'+str(op)]==count and last['packet_counts'].get('zone:send:'+str(op),0)==0
    assert len(packets(epoch,0x75))==moves
    paths=[q['path'] for q in r['requests']]
    assert paths==['/api/login','/api/characters/select']+['/api/move']*moves+['/api/npc/open']+['/api/npc/select']*4+[
        '/api/skills/learn','/api/npc/close','/api/skills/allocate','/api/skill/self-effect','/api/resync','/api/logout']
    assert all(q['http_status']==200 for q in r['requests'])
    assert r['terminal_state']['phase']=='offline' and r['terminal_state']['transport']['last_close']['complete']
    return dict(status='verified_learning_allocation_cast_completed_recovery',source_commit=r['source_commit'],
        actual_game_server=True,synthetic_events=False,report_sha256=hashlib.sha256(rb).hexdigest(),raw_sha256=r['raw_sha256'],
        raw_packets=len(raw),entries=[epoch,recovery],offline_epoch=r['terminal_state']['epoch'],moves=moves,
        skill=2,learning_gold=5000,learning_sp=0,allocated_sp=3,remaining_sp=3,cast_mp=[15,8],
        final_mp=b['player']['stats'][11],gold=2810212,map=b['map'],cell=b['player']['cell'],
        all_non_target_inventory_and_six_pet_stats_unchanged=True,defined_skill_fields_verified=True,
        completed_action_recovery=True,partial_cut=False,sql_save=False,whole_family_accepted=False,skill2_visuals_accepted=False)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--output',type=Path);p.add_argument('--learning',action='store_true')
    a=p.parse_args();result=json.dumps((verify_learning if a.learning else verify)(a.directory),ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(result)
    else:print(result,end='')
