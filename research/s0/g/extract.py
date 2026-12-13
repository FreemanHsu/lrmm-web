"""Publish only allowlisted observations, never player records or transport payloads."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUTPUT = ROOT / 'server/regression'
PINS = {}


def source(name):
    path = 'docs/evidence/' + name + '.json'
    data = (ROOT / path).read_bytes()
    PINS['REPO:'+path] = hashlib.sha256(data).hexdigest()
    return json.loads(data)


def only(rows):
    row, = rows
    return row


def step(report, name):
    return only(s['state'] for s in report['steps'] if s['step']==name)


def filtered(row, keys):
    return {k:row[k] for k in keys.split() if k in row}


def item(row):
    fields = 'slot item count option option_level duration synergy synergy_level'
    result = filtered(row,fields)
    assert set(result)==set(fields.split()) and all(type(v) is int for v in result.values())
    return result


def generate():
    old = source('t591-quest-collection-live-01/report')
    proof = source('t591-root-verification')
    sql = source('t590-root-verification')
    first = source('t592-quest-submit-live-01/report')
    quest_sql = source('t596-root-verification')
    assert proof['report_sha256']==PINS['REPO:docs/evidence/t591-quest-collection-live-01/report.json']
    assert sql['live_report_sha256']==proof['report_sha256']
    assert quest_sql['live_report_sha256']==PINS['REPO:docs/evidence/t592-quest-submit-live-01/report.json']
    for report in (old,first):
        assert report['actual_game_server'] and report['real_browser'] and not report['synthetic_events']
        assert report['status']=='passed' and report['normal_close_verified']
    baseline = step(first,'entry_192')
    fight = only(old['fights'])
    attack = only(r['body'] for r in old['requests'] if r['path']=='/api/attack')
    assert fight['kill_verified'] and fight['reason']=='observed_kill'
    src = fight['before']['world']
    dst = fight['after']['world']
    ref = attack['target']
    origin = src['player']['gold']
    def combat_state(world):
        mob = world['entities'][ref]
        return dict(map=world['map'],hero_hp=world['player']['hp'],level=world['player']['level'],
                    gold_change=world['player']['gold']-origin,experience=world['player'].get('experience'),
                    target=filtered(mob,'resource level hp max_hp cell'))
    events = [dict(kind='hit',actor_ref=e['source'],target_ref=e['target'],damage=e['damage'])
              for e in dst['combat']['events']]
    assert not src['combat']['events'] and [e['damage'] for e in events if e['target_ref']==ref]==proof['battle']['own_damage']
    assert dst['player']['gold']==sql['gold']==baseline['world']['player']['gold']
    for d in proof['battle']['random_drops']:
        assert all(dst['drops'][str(d['id'])][k]==v for k,v in d.items())
        events.append(dict(kind='drop',drop_ref=d['id'],**filtered(d,'cell item count resource variant')))
    cases = {}
    cases['attack-003'] = dict(before=combat_state(src),
        input=dict(action='attack',session_ref=attack['epoch'],actor_ref=f"3:{src['player']['entity_id']}",target_ref=ref),
        events=events, after=combat_state(dst),
        reentry=dict(session_ref=baseline['epoch'],gold_change=baseline['world']['player']['gold']-origin,
                     experience=baseline['world']['player'].get('experience')))
    take = only(old['pickups'])
    drop = take['body']['expected']
    receipt = take['receipt']
    slot = str(receipt['slot'])
    before, after = [take[x]['world'] for x in ('before','after')]
    ground = str(drop['id'])
    assert all(before['drops'][ground][k]==v for k,v in drop.items()) and ground not in after['drops']
    assert receipt['request_id']==take['body']['request_id'] and receipt['drop']==drop
    pocket = after['inventory']['pocket']
    assert slot not in before['inventory']['pocket'] and receipt['item_observed']==pocket[slot]
    assert {k:v for k,v in pocket.items() if k!=slot}==before['inventory']['pocket']
    assert sql['all_pocket_slots_verified']==len(pocket)
    assert only(v for v in sql['beads'] if str(v['slot'])==slot)==filtered(pocket[slot],'slot item count')
    assert pocket==baseline['world']['inventory']['pocket']
    cases['pickup-355'] = dict(before=dict(map=before['map'],ground=filtered(drop,'item count cell'),
            drop_ref=drop['id'],slot=None),
        input=dict(action='pickup',session_ref=take['body']['epoch'],drop_ref=drop['id']),
        events=[dict(kind=receipt['kind'],status=receipt['status'],drop_ref=receipt['drop']['id'],
                     own=receipt['own_pickup_observed'],item=item(receipt['item_observed']))],
        after=dict(ground=None,slot=item(pocket[slot])),reentry=dict(session_ref=baseline['epoch'],
            slot=item(baseline['world']['inventory']['pocket'][slot])))
    action = first['submission']
    observed = action['receipt']['observed']
    assert '3000GP' in observed['dialog']['text'] and action['receipt']['status']=='confirmed'
    assert action['body']['expected_resource']==210 and quest_sql['quest_log'][0][:2]==[1,2]
    assert first['completed_menu_no_repeat'] and first['post_submit_reentry_verified']
    def q1(state):
        world = state['world']
        assert world['inventory']['pocket']==pocket
        return dict(state=world['quests']['1'],gold_change=world['player']['gold']-dst['player']['gold'],
                    beads={str(v['item']):v['count'] for v in pocket.values() if v['item'] in (354,355,356)})
    recovered = step(first,'entry_194')
    cases['quest-1'] = dict(before=q1(action['before']),
        input=dict(action='submit',quest=1,map=action['before']['map'],npc_resource=210,session_ref=action['body']['epoch']),
        events=[dict(kind='quest',**filtered(observed['quest'],'quest state')),dict(kind='dialog',promised_gp=3000)],
        after=q1(action['after']),reentry=dict(session_ref=recovered['epoch'],**q1(recovered)))
    final = source('t1800-world-loop/final-checks')['records']
    def window(tag):
        return only(r for r in final if r.get('window',[None])[-1]==tag)
    def relog(tag):
        r = window(tag)
        assert r['page']==['logout','login','characters/select'] and len(set(r['epochs']))==3
        assert {'inventory','player','quests','pets'} <= r['exactMatchSha256'].keys()
        return r
    solo = window('03-solo-attack')
    cast = window('03-solo-cast')
    assert solo['epoch']==cast['epoch'] and solo['window'][0]==cast['window'][1]
    assert solo['page']==['attack'] and solo['party']==[] and cast['target']['key']==solo['damageSourceTarget'][0][0]
    saved = relog('entryverify03')
    cases['attack-006'] = dict(before=dict(map=solo['map'],target_resource=cast['target']['resource'],
            gold_change=0,xp_change=0),
        input=dict(action='attack',target_ref=cast['target']['key'],session_ref=solo['epoch']),
        events=[dict(kind='hit',actor_ref=a,target_ref=b,damage=d) for a,b,d in solo['damageSourceTarget']],
        after=dict(xp_change=int(solo['experience'][1])-int(solo['experience'][0]),
                   gold_change=solo['gold'][1]-solo['gold'][0]),
        reentry=dict(session_ref=saved['epochs'][-1],xp_change=int(saved['state']['xp'])-int(solo['experience'][0]),
                     gold_change=saved['state']['gold']-solo['gold'][0]))
    reward = window('04-139post')
    check = relog('entryverify04')
    r = reward['observed']
    assert reward['page']==['quests/action'] and reward['status']=='confirmed'
    assert reward['pocketChanges']=={'11':[only(r['consumed']),None]}
    assert reward['petSlots']['1:17'][0] is None
    pet = reward['petSlots']['1:17'][1]
    assert [r['pet'][k] for k in ('resource','level','variant')]==[pet[0],pet[1],pet[3]]
    cases['quest-139'] = dict(before=dict(map=reward['map'],state=reward['questBefore'],skin=item(only(r['consumed'])),
            pet_slot=None,xp_change=0,gold_change=0),
        input=dict(action='submit',quest=reward['quest'],session_ref=reward['epoch']),
        events=[dict(kind='settlement',consumed=[item(only(r['consumed']))],
            pet=filtered(r['pet'],'storage slot resource variant level'),quest=filtered(r['quest'],'quest state'),
            xp_change=int(r['experience'])-int(reward['experience'][0]))],
        after=dict(state=reward['questAfter'],skin=None,pet_slot=filtered(r['pet'],'storage slot resource variant level'),
            xp_change=int(reward['experience'][1])-int(reward['experience'][0]),
            gold_change=reward['gold'][1]-reward['gold'][0]),
        reentry=dict(session_ref=check['epochs'][-1],state=check['state']['quests']['139'],
                     pets=check['pets'],xp_change=int(check['state']['xp'])-int(reward['experience'][0]),
                     gold_change=check['state']['gold']-reward['gold'][0]))
    return cases


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args = ap.parse_args()
    cases = generate()
    for path, obj in [(OUTPUT/'historical.json',cases),(HERE/'sources.json',PINS)]:
        text = json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
        if args.write:
            path.write_text(text)
        assert path.read_text()==text,path
    print(f'OK historical={len(cases)} sources={len(PINS)}')
