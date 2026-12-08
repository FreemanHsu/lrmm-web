"""T359 PREPARED ONLY: future genuine T354 report -> one summon/recall UI run.

Import/help/digest are offline. Root alone may run after independent approval,
source freeze and loaded-process attestation. No consumption, movement, retry,
reentry, SQL, console, process control or manufactured live evidence.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t359_scroll', Path(__file__).with_name('test_pet_revive_scroll_live.py'))
scroll = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scroll)
base, observe, reward, reentry = scroll.base, scroll.observe, scroll.reward, scroll.reentry
selection, creation, helper = scroll.selection, scroll.creation, scroll.helper
require, digest, copy, safe_error, ORIGIN = scroll.require, scroll.digest, scroll.copy, scroll.safe_error, scroll.ORIGIN
SUMMON, RECALL = '/api/pets/summon', '/api/pets/recall'
POSTS = reentry.POST_API | {SUMMON, RECALL}
OWN = ('tests/browser/test_pet_management_live.py','tests/unit/test_pet_management_live_harness.py')
REQUIRED_STATIC = {'/','/pet-ui.js','/live-connection.js','/map-object-renderer.js'}
PRODUCTION = {'web/pet-ui.js','web/index.html','gateway/pet_summon.py','gateway/pet_summon_session.py',
              'gateway/pet_recall.py','gateway/pet_recall_session.py','gateway/pet_view.py'}
T354_FAILED_SHA = '045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d'
T361_SHA = 'f475aa81c00ada0fd364155fb3a1bf6e1e1eb9beef60ba61031de946fd5e1828'
T361_TOOL_SHA = '5b59f8a3854e32e0b89da9b5855527bb8dc73749584bdd7cc01d135e6666061c'
OPERATION_SHA = '704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43'


def hashes():
    result = scroll.hashes()
    for name in OWN:
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name,128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def tool_tree_sources(source, commit):
    names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines()
    require(set(OWN)|PRODUCTION <= set(names)&set(source), 'Frozen tree lacks management integration')
    result = {}
    for name in sorted(set(names)&set(source)):
        raw = observe.subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == source[name], 'Frozen tracked bytes differ')
        result[name] = source[name]
    return result


def packet_row(row):
    """Validate complete current received 67; generation is session-only."""
    import sys
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from pet_view import PetView
        from owner_pet_session import _rows
    finally:
        sys.path.pop(0)
    require(type(row) is dict and type(row.get('generation')) is int and row['generation'] > 0,
            'Current generation required')
    raw = row.get('record_hex')
    require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw), 'Complete actual 120B required')
    raw = bytes.fromhex(raw)
    expected = _rows({'row':dict(generation=row['generation'],projection=PetView.from_packet(b'\x67'+raw).public())})['row']
    # T619 schema addition: retain exact validation of pre-growth archived rows.
    growth_fields=('experience','base_experience','next_experience')
    if not any(field in row for field in growth_fields):
        for field in growth_fields:expected.pop(field)
    require(digest(row) == digest(expected), 'Current row differs from actual packet')
    return raw


def ordinary_public(public):
    require(type(public) is dict and set(public) == set(reward.FIELDS), 'Complete public field set required')
    require(type(public['epoch']) is int and public['epoch'] > 0, 'Public epoch required')
    require(all(public[k] is True for k in reward.FIELDS[-3:]), 'Complete barriers required')
    p = public['player']
    require(p.get('name') == '1707120701' and type(p.get('type')) is int and p['type'] == 0
            and type(p.get('gold')) is int and p['gold'] == 0 and p.get('level') == 1
            and public['map'] == '057', 'Fixed owner/map/level/gold required')
    require(type(p.get('entity_id')) is int and 0 <= p['entity_id'] < 8192, 'Actual owner entity required')


def compare_reentry(prior, current):
    """T215: only state30 and HP/MP change in new 67 after A4.

    Prior origin is deliberately dormant. Compare new actual bytes with these
    exact semantic changes; do not compare historical hash/provenance/revision
    or generation to a new received record, and never inject a generated packet.
    """
    ordinary_public(prior); ordinary_public(current)
    require(current['epoch'] > prior['epoch'], 'Entry must follow actual T354')
    a,b = copy(prior),copy(current)
    for v in (a,b):
        v.pop('epoch'); v['player'].pop('entity_id')
    require(set(a['pets']) == set(b['pets']) == {f'1:{s}' for s in (1,2,3,4,5,19)}, 'Exact six pockets required')
    generations = set()
    for key, old in a['pets'].items():
        new = b['pets'][key]
        raw = packet_row(new)
        require(new['generation'] not in generations, 'Duplicate current pet generation')
        generations.add(new['generation'])
        expected = bytearray.fromhex(old['origin']['record_hex'])
        if key == '1:1':
            require(old['variant'] == 0 and old['provenance'] == 'revive' and expected[30] == 1,
                    'Actual A4 projection required')
            expected[30] = 0
            expected[82:86] = expected[86:90]
        else:
            scroll.packet_row(old)
        require(raw == bytes(expected), 'Reentry full 120B differs beyond T215')
    a.pop('pets');b.pop('pets')
    require(digest(a) == digest(b), 'Reentry other full assets changed')
    return dict(matches=True,full_pet_bytes_per_record=120,permanent_identity_inferred=False,
                normalized_fields=['epoch','player.entity_id','pet generation/projection metadata'],
                target_raw_changes=['record30:1->0','stats10/11:prior max12/13'])


def validate_prior(report, continuation=None):
    """Accept original failure only with its separately observed T361 closure.

    Neither dictionary is rewritten into a successful report. The combined
    evidence proves one actual consumption and recovered assets/closure only.
    """
    recovery=continuation is not None
    require(report.get('tool') == 'T354' and report.get('errors') == []
            and report.get('synthetic_events') is False, 'Actual T354 required')
    for key in ('actual_game_server','source_hashes_stable','assets_stable','cancel_zero_post',
                'authorize_one_scroll_consumption_attested'):
        require(report.get(key) is True, 'T354 actual gate missing')
    if recovery:
        require(report.get('status')=='failed' and report.get('failed_stage')=='refresh'
                and report.get('ended_offline') is False and report.get('root_action_required') is True
                and report.get('closes')==[], 'Only recorded T354 refresh failure may bridge')
    else:
        require(report.get('status')=='observed' and not report.get('root_action_required')
                and 'cleanup_error' not in report, 'Successful T354 or explicit T361 bridge required')
        for key in ('ended_offline','bounded_scroll_confirmed','revived','other_assets_unchanged',
                    'original_reward_unchanged','refresh_zero_c3'):
            require(report.get(key) is True, 'T354 actual completion gate missing')
    before,after = report['before_public'],report['after_public']
    ordinary_public(before);ordinary_public(after)
    require(before['epoch'] == after['epoch'] and digest(before) == digest(report['before_scroll_public'])
            and digest(after) == digest(report['last_public']), 'T354 final assets differ')
    require(set(before['pets']) == {f'1:{i}' for i in (1,2,3,4,5,19)}, 'T354 six sources missing')
    for slot,profile in {1:(208,16),2:(208,16),3:(208,16),4:(327,38),5:(278,35),19:(341,38)}.items():
        row = before['pets'][f'1:{slot}'];scroll.packet_row(row)
        require((row['resource'],row['level'],row['slot']) == (*profile,slot), 'T354 fixed source differs')
    require(set(before['inventory']['pocket']) == {str(i) for i in range(12)}
            and before['inventory']['equipment'] == {}, 'T354 inventory layout differs')
    for slot,(item,count) in enumerate(scroll.ITEMS):
        row = before['inventory']['pocket'][str(slot)]
        expected = dict(slot=slot,item=item,count=count,option=0,option_level=0,
                        duration=10800 if slot==0 else 0,synergy=0,synergy_level=0)
        require(digest(row) == digest(expected), 'T354 full fixed items differ')
    scroll.compare_assets(before,after,revived=True)
    body = scroll.intent(report['scroll_intent'],before['epoch'],before)
    proof = report['confirmation_evidence']
    expected = dict(kind='pet_revive_scroll',request_id=body['request_id'],item_slot=2,pocket_slot=1,
                    source_generation=before['pets']['1:1']['generation'],item_count_before=10,
                    gold_before=0,epoch=before['epoch'],status='confirmed')
    require(digest(proof['receipt']) == digest(expected) and digest(proof['target']) == digest(after['pets']['1:1'])
            and proof['item_count_before'] == 10 and proof['item_count_after'] == 9
            and proof['raw_wire_capture'] is False, 'T354 full confirmation differs')
    counts0,counts1 = proof['packet_counts_before'],proof['packet_counts_after']
    require(counts0 == report['counts_before'], 'T354 baseline counts differ')
    for key in ('zone:send:195','zone:receive:164','zone:receive:133'):
        require(counts0.get(key,0) == 0 and counts1.get(key) == 1, 'T354 unique C3/A4/85 absent')
    scroll.audit({'packet_counts':counts0},False,complete=True)
    scroll.audit({'packet_counts':counts1},True,complete=True)
    if not recovery:
        refreshed=report['refresh_confirmation']
        require(all(digest(refreshed[k])==digest(proof[k]) for k in ('receipt','target','item_count_before','item_count_after')),
                'T354 reload confirmation differs')
        require(all(refreshed['packet_counts_after'].get(k,0)==counts1.get(k,0) for k in
                    ('zone:send:195','zone:receive:164','zone:receive:133')), 'T354 reload action counts changed')
        require(report['closes'] == [dict(epoch=before['epoch'],complete=True,roles=['login','manager','zone'])],
                'T354 complete normal close required')
        require(report['original_reward_operation_sha256_after']==OPERATION_SHA, 'T354 final reward changed')
    expected_paths=['/api/login','/api/characters/select',scroll.SCROLL]+([] if recovery else ['/api/logout'])
    require([r['path'] for r in report['requests'] if r['method']=='POST']==expected_paths,
            'T354 unique action sequence differs')
    require(report['original_reward_operation_sha256']==OPERATION_SHA
            and digest(report['original_receipt_before'])==digest(report['original_receipt_last']), 'T354 reward changed')
    if recovery:validate_continuation(continuation,report)
    source = report['source_sha256_start']
    require(source == report['source_sha256_end'] and digest(source) == report['source_digest']
            and re.fullmatch('[0-9a-f]{40}',report['commit_start'])
            and report['commit_start'] == report['commit_end'], 'T354 frozen source envelope differs')
    return report


def validate_continuation(close, prior):
    require(close.get('tool')=='T361' and close.get('tool_sha256')==T361_TOOL_SHA
            and close.get('status')=='observed' and close.get('predecessor_sha256')==T354_FAILED_SHA
            and close.get('actual_game_server') is True and close.get('synthetic_events') is False
            and close.get('consumption_repeated') is False and close.get('ended_offline') is True
            and close.get('requests')==[dict(method='POST',path='/api/logout')], 'Actual single-close T361 required')
    before,after=close['before_state'],close['final_state']
    epoch,retry=close['owned_epoch'],close['retry']
    require(type(epoch) is int and type(retry) is int and retry==4
            and epoch==prior['after_public']['epoch']+retry, 'Exact original recovery chain required')
    require(before.get('mode')=='standalone' and before.get('epoch')==epoch and before.get('retry')==retry
            and before.get('phase')=='online' and before.get('connected') is True and before.get('ready') is True
            and before.get('character_selection') is None and before.get('pending') is None
            and before.get('transport',{}).get('zone_connections')==1
            and before['transport'].get('last_close')==dict(epoch=epoch-1,complete=True,roles=['login','manager','zone']),
            'Actual recovered ready owner/one Zone required')
    # Project archived fields directly; never set retry=0 to trick a live validator.
    public={k:copy(before['world'][k]) for k in reward.FIELDS if k!='epoch'}
    public['epoch']=before['epoch'];compare_reentry(prior['after_public'],public)
    require(digest(base.original_receipt(before))==digest(prior['original_receipt_before']), 'Recovered original reward differs')
    historical=dict(prior['confirmation_evidence']['receipt'],prior_session=True)
    for state in (before,after):
        require(digest(state.get('pet_revive_scroll_operation'))==digest(historical)
                and state.get('pet_revive_scroll_operations')==[]
                and state.get('pet_revive_operation') is None, 'Original confirmed history must stay prior_session')
        audit(state,False,False,complete=True)
    require(before['world'].get('pet_operation') is None, 'No management before T359')
    require(after.get('mode')=='standalone' and after.get('epoch')==epoch+1 and after.get('retry')==retry
            and helper.is_offline(after) and after.get('ready') is False and after.get('world') is None
            and after.get('character_selection') is None and after.get('pending') is None
            and after.get('transport')==dict(last_close=dict(epoch=epoch,complete=True,roles=['login','manager','zone']),
                manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
            and selection.counters(after)==selection.counters(before), 'T361 final complete close differs')
    return dict(original_status=prior['status'],closure_status=close['status'],recovered_public=public,
                offline_epoch=epoch+1,retry=retry,browser_refresh_verified=False,consumption_repeated=False)


def read_report(path, sha):
    require(type(path) is str and type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha), 'Explicit prior path/SHA required')
    target=ROOT/path
    require(not any(p.is_symlink() for p in (target,*target.parents)), 'Prior symlink refused')
    target=target.resolve()
    require(target.suffix=='.json' and (target.is_relative_to(ROOT/'docs/evidence') or target.is_relative_to(ROOT/'var')),
            'Prior must be dedicated local JSON report')
    raw=creation.read_regular(target,4*1024*1024)
    require(hashlib.sha256(raw).hexdigest()==sha, 'Prior report SHA differs')
    return json.loads(raw,object_pairs_hook=creation.unique_pairs)


def prior_report(path, sha, continuation_path=None, continuation_sha=None):
    report=read_report(path,sha)
    require((continuation_path is None)==(continuation_sha is None), 'Both continuation path/SHA required')
    continuation=None
    if continuation_path is not None:
        require(sha==T354_FAILED_SHA and continuation_sha==T361_SHA, 'Only fixed actual failure/closure bridge supported')
        continuation=read_report(continuation_path,continuation_sha)
    validate_prior(report,continuation)
    source,commit = report['source_sha256_start'],report['commit_start']
    names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines()
    tracked = {}
    for name in sorted(set(names)&set(source)):
        blob = observe.subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT)
        require(hashlib.sha256(blob).hexdigest() == source[name], 'Historical T354 Git bytes differ')
        tracked[name] = source[name]
    require({'tests/browser/test_pet_revive_scroll_live.py','gateway/pet_revive_scroll.py',
             'gateway/pet_revive_scroll_session.py'} <= tracked.keys()
            and tracked == report['tool_tracked_tree_sha256'], 'T354 tracked coverage differs')
    return report


def current_assets(state, epoch):
    base.owner(state,epoch)
    value = reward.public_snapshot(state);ordinary_public(value)
    require(state.get('connected') is True and state.get('transport',{}).get('zone_connections') == 1, 'One owned Zone required')
    return value


def compare_assets(before, after, phase='initial'):
    """Exact unrelated assets. Target raw base fields and equipment stay fixed.

    Only actual BC stats/synergy and 8E/67 duration/budget may change for target;
    authoritative ordered receipt is additionally mandatory for success.
    """
    ordinary_public(after)
    a,b=copy(before),copy(after)
    old=a['pets'].pop('1:1')
    for key,row in a['pets'].items():
        require(digest(b['pets'].get(key)) == digest(row), 'Unrelated pet changed')
        b['pets'].pop(key)
    remaining=b.pop('pets');a.pop('pets')
    require(digest(a) == digest(b), 'Other assets/owner/cell/gold changed')
    allowed={'initial':{'1:1'},'summon_pending':{'1:1','0:0'},'summoned':{'0:0'},
             'recall_pending':{'0:0','1:0'},'recalled':{'1:0'}}[phase]
    require(len(remaining) <= 1 and (remaining or phase=='recall_pending')
            and set(remaining) <= allowed, 'Unexpected target address/cardinality')
    if not remaining:return
    key,row=next(iter(remaining.items()))
    if key=='1:1':
        require(digest(row)==digest(old),'Original target changed before conversion');return
    raw_old=bytes.fromhex(old['origin']['record_hex'])
    require(type(row.get('generation')) is int and row['generation'] > old['generation']
            and (row.get('storage'),row.get('slot')) == ((0,0) if key=='0:0' else (1,0)), 'Target address/generation differs')
    fixed=('resource','name','sex','variant','level','record91','equipment_slots','equipment_items')
    require(all(digest(row.get(k)) == digest(old[k]) for k in fixed), 'Target fixed fields changed')
    require(type(row.get('stats')) is list and len(row['stats'])==14
            and all(type(v) is int and 0<=v<=65535 for v in row['stats'])
            and row.get('hp')==row['stats'][10] and row.get('max_hp')==row['stats'][12]
            and row['hp'] > 0 and type(row.get('synergy')) is int and 0<=row['synergy']<=255,
            'Target authoritative stats invalid')
    if key=='0:0':
        require(digest(row.get('origin'))==digest(old['origin']) and row.get('budget')==old['budget']
                and row.get('equipment_durations')==old['equipment_durations']
                and 'record_hex' not in row and 'raw_hash' not in row
                and row.get('provenance') in ('conversion','stats','stat_delta')
                and type(row.get('projection_revision')) is int and row['projection_revision']>=1,
                'Active target origin/conversion differs')
        require(set(row)==set(old)-{'record_hex','raw_hash'}, 'Unknown active target field')
        if phase=='summoned':require(row.get('stats_current') is True,'Full BC required')
    else:
        if row.get('provenance')=='conversion' and phase=='recall_pending':
            require(row.get('origin')==old['origin'] and row.get('stats_current') is False,'Recall conversion differs')
            return
        raw=packet_row(row)
        require(all(raw[start:end]==raw_old[start:end] for start,end in ((2,30),(30,61),(90,92),(101,104),(108,110),(114,116))),
                'Recalled immutable raw fields changed')


def idle(state, allow_confirmed=False):
    require(state.get('pet_revive_service') == dict(service=None,pending=None,uncertain=False,quotes=[]), 'NPC revive flow exists')
    require(state.get('pet_revive_operation') is None and state.get('pet_revive_scroll_operation') is None
            and state.get('pet_revive_scroll_operations') == [], 'Unexpected economic receipt')
    world=state['world'];player=world['player']
    require(type(player.get('hp')) is int and 0<player['hp']<=player['max_hp'] and player.get('status')!=1
            and not world.get('combat',{}).get('target') and not world.get('pickup_pending')
            and all(world.get(k) is None for k in ('inventory_operation','skill_operation','shop_operation')),
            'Concurrent action or dead owner')
    require(world.get('pet_operation') is None or allow_confirmed and world['pet_operation'].get('status')=='confirmed', 'Pet operation not idle')
    for key in ('npc_session','shop_session'):
        require(state.get(key,{}).get('pending') is None and state.get(key,{}).get('uncertain') is False, 'Other service active')
    rows=state.get('latest')
    require(type(rows) is list and len(rows) in (1,2) and {r.get('slot') for r in rows} == ({0,1} if len(rows)==2 else {0})
            and state.get('pending') is None, 'Unexpected motion actors')
    for row in rows:
        require(row.get('position_valid') is True and not row.get('position_requires_resync')
                and row.get('cell')==row.get('target'), 'Stationary authoritative actors required')


def audit(state, summoned=False, recalled=False, selected=True, complete=False):
    counts=selection.counters(state)
    for opcode,used in ((141,summoned),(140,recalled)):
        n=counts.get(f'zone:send:{opcode}',0)
        require(n<=int(used) and (not complete or n==int(used)), 'Single summon/recall budget differs')
    reentry.audit_packets(dict(state,packet_counts={k:v for k,v in counts.items() if k not in ('zone:send:141','zone:send:140')}),selected=selected,complete=complete)
    for opcode,maximum in ((102,1),(103,6+int(recalled)),(104,1),(143,int(summoned)),(144,int(summoned)),(142,int(recalled)),(83,int(recalled))):
        require(counts.get(f'zone:receive:{opcode}',0)<=maximum, 'Unexpected owner control count')
    require(all(counts.get(f'zone:receive:{op}',0)==0 for op in (145,164,133)), 'Unexpected deletion/revive/item update')
    if complete and selected:
        require(all(counts.get(f'zone:receive:{op}',0)==n for op,n in ((102,1),(103,6+int(recalled)),(104,1))), 'Complete entry required')
    return counts


def intent(path,body,epoch,public):
    require(type(body) is dict and type(body.get('request_id')) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
            and body['request_id']!=base.REWARD_ID,'Fresh request ID required')
    key='1:1' if path==SUMMON else '0:0'
    expected=dict(epoch=epoch,request_id=body['request_id'],active_slot=0,expected_source=public['pets'][key])
    if path==SUMMON:expected.update(pocket_slot=1,expected_target=None)
    require(path in (SUMMON,RECALL) and digest(body)==digest(expected),'Exact current management intent required')
    return copy(expected)


def receipt(state,body,path,status):
    expected=dict(kind='pet_summon' if path==SUMMON else 'pet_recall',request_id=body['request_id'],
                  active_slot=0,pocket_slot=1 if path==SUMMON else 0,source_generation=body['expected_source']['generation'],
                  epoch=body['epoch'],status=status)
    require(digest(state['world'].get('pet_operation'))==digest(expected),'Exact authoritative management receipt required')
    return expected


def confirmation(state,before,body,path,counts_before,rejected=False):
    base.owner(state,body['epoch']);after=current_assets(state,body['epoch'])
    require(not rejected or path==SUMMON,'Recall has no level rejection')
    phase='initial' if rejected else 'summoned' if path==SUMMON else 'recalled'
    compare_assets(before,after,phase)
    result=receipt(state,body,path,'rejected' if rejected else 'confirmed')
    counts=audit(state,True,path==RECALL,complete=True)
    deltas={k:counts.get(k,0)-counts_before.get(k,0) for k in set(counts)|set(counts_before)}
    required=({'zone:send:141':1,'zone:receive:144':1,'zone:receive:143':0,'zone:receive:188':0,'zone:receive:103':0}
              if rejected else {'zone:send:141':1,'zone:receive:143':1,'zone:receive:144':0,'zone:receive:103':0}
              if path==SUMMON else {'zone:send:140':1,'zone:receive:83':1,'zone:receive:142':1,'zone:receive:103':1,'zone:receive:144':0})
    require(all(deltas.get(k,0)==n for k,n in required.items()),'Actual management packet evidence absent')
    if not rejected and path==SUMMON:require(deltas.get('zone:receive:188',0)>=1,'Actual complete BC absent')
    if path==RECALL:require(after['pets']['1:0']['generation']>body['expected_source']['generation'],
                           'Recall complete packet must advance active generation')
    return dict(receipt=result,packet_counts_before=copy(counts_before),packet_counts_after=counts,
                ordering_source='Frozen T205/T278 owner observer; aggregate counters alone do not prove sequence',
                raw_wire_capture=False,persistence_verified=False)


class Budget(scroll.Budget):
    def claim(self,path):
        require(path in POSTS,'Forbidden POST')
        key='close' if path in ('/api/logout','/api/characters/cancel') else path
        require(key not in self.used,'Already attempted; never resend')
        self.used.add(key)


def permitted(method,url,static,stage,owned,body=None,identity=None,public=None):
    path=urlsplit(url).path
    if method!='POST' or path not in (SUMMON,RECALL):
        return reentry.permitted_request(method,url,static,stage,owned,body,identity)
    if url!=ORIGIN+path or stage!=('summon' if path==SUMMON else 'recall') or not owned or not selection.cancel_body(identity) or public is None:return False
    try:intent(path,body,identity['epoch'],public);return True
    except (AssertionError,KeyError,TypeError,ValueError):return False


UI_VIEW = '''()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 same_world:petUI.world===gameplay.world,busy:petUI.busy,pets:petUI.world?.pets,
 operation:petUI.world?.pet_operation,source:document.getElementById('pet-summon-source').value,
 target:document.getElementById('pet-summon-target').value,recall:document.getElementById('pet-recall-source').value,
 confirm_disabled:document.getElementById('pet-summon-confirm').disabled,
 cancel_disabled:document.getElementById('pet-summon-cancel').disabled,
 recall_disabled:document.getElementById('pet-recall-confirm').disabled,
 preview:document.getElementById('pet-recall-preview').textContent,
 status:document.getElementById('pet-summon-status').textContent})'''


def observe_online_quiet(run, *, clock=None, wait=None):
    """T366: bounded GET-only online observation, not a fabricated silence test.

    Clock/wait injection is for offline tests. Real execution uses monotonic
    time and normal Playwright waits of at most five seconds. Public packet
    counters distinguish quiet intervals from continued traffic; private
    connection last_rx is neither read nor inferred as an exact timestamp.
    """
    clock = time.monotonic if clock is None else clock
    wait = (lambda seconds:run.page.wait_for_timeout(seconds*1000)) if wait is None else wait
    request_start=clock();start=None;previous_time=request_start;quiet_since=None
    posts=copy([r for r in run.report['requests'] if r['method']=='POST'])
    proof=dict(target_seconds=105,minimum_seconds=100,poll_seconds_max=5,
               status='observing',read_endpoint='/api/state',elapsed_seconds=0,samples=[],zero_post=False,
               request_start_monotonic=request_start,first_sample_monotonic=None,preflight_delay_seconds=None,
               sustained_online_verified=False,pure_zone_silence_verified=False,
               last_zone_receive_available=False,last_zone_receive=None,
               limits='Public per-opcode receive counters only; no public exact last Zone receive timestamp. '
                      'Incoming traffic does not invalidate online continuity but cannot prove pure silence.')
    run.report['online_quiet_observation']=proof;run.save()
    first_counts=previous_counts=initial_ops=None
    def operations(state):
        return dict(world={k:copy(state['world'].get(k)) for k in
                    ('pet_operation','inventory_operation','skill_operation','shop_operation')},
                    service={k:copy(state.get(k)) for k in ('pet_revive_operation','pet_revive_operations',
                    'pet_revive_scroll_operation','pet_revive_scroll_operations','npc_session','shop_session')})
    for _ in range(32):
        run.check_time()
        state=run.state()
        now=clock()  # Timestamp completion of this full GET, before report I/O.
        # Save final own state before any validation, including recovery/ready=false.
        run.capture_owned_observation(state)
        counts=selection.counters(state)
        if start is None:
            # No counters were observed while the first request was in flight.
            # Begin the evidence interval only once its complete GET arrived.
            start=quiet_since=now
            proof.update(first_sample_monotonic=now,preflight_delay_seconds=now-request_start)
        elapsed=now-start
        require(now>=previous_time and 0<=elapsed<=150, 'Quiet observation clock/bound differs')
        received={k:v for k,v in counts.items() if ':receive:' in k}
        delta={k:counts.get(k,0)-(first_counts or counts).get(k,0)
               for k in set(counts)|set(first_counts or counts) if ':receive:' in k}
        sample=dict(elapsed_seconds=elapsed,epoch=state.get('epoch'),retry=state.get('retry'),
                    phase=state.get('phase'),connected=state.get('connected'),ready=state.get('ready'),
                    receive_counts=received,receive_delta=delta)
        proof['samples'].append(sample);proof['elapsed_seconds']=elapsed;run.save()
        run.inspect(state)
        require(state.get('epoch')==run.epoch and type(state.get('retry')) is int and state['retry']==0
                and state.get('connected') is True and state.get('ready') is True and state.get('phase')=='online',
                'Quiet observation lost current ready connection')
        require(digest(current_assets(state,run.epoch))==digest(run.report['after_public']), 'Quiet full assets changed')
        current_ops=operations(state)
        if first_counts is None:
            first_counts=copy(counts);initial_ops=current_ops
            proof['packet_counts_before']=copy(counts)
        else:
            require(digest(current_ops)==digest(initial_ops), 'Quiet operations changed')
            require(all(counts.get(k,0)>=previous_counts.get(k,0) for k in set(counts)|set(previous_counts)),
                    'Quiet packet counters regressed')
            # Protocol keepalives have opcode None; they are not UI/game actions.
            require(all(counts.get(k,0)==first_counts.get(k,0) for k in set(counts)|set(first_counts)
                        if ':send:' in k and k!='zone:send:None'), 'Quiet unexpected game/control send')
            if any(counts.get(k,0)!=previous_counts.get(k,0) for k in set(counts)|set(previous_counts)
                   if k.startswith('zone:receive:')):
                quiet_since=now
        proof['sampled_zone_quiet_seconds']=now-quiet_since
        require([r for r in run.report['requests'] if r['method']=='POST']==posts and not run.report['errors'],
                'Quiet observation emitted POST/browser error')
        proof['packet_counts_after']=copy(counts);run.save()
        if elapsed>=105:
            require(elapsed>=100, 'Insufficient actual monotonic observation')
            zone_delta=sum(counts.get(k,0)-first_counts.get(k,0) for k in set(counts)|set(first_counts)
                           if k.startswith('zone:receive:'))
            proof.update(status='observed',zero_post=True,sustained_online_verified=True,
                         zone_receive_delta=zone_delta,pure_zone_silence_verified=zone_delta==0,
                         observed_condition='pure_zone_silence_over_100s' if zone_delta==0 else 'online_with_incoming_traffic')
            run.save();return proof
        previous_counts=copy(counts);previous_time=now
        wait(min(5,105-elapsed))
    raise AssertionError('Quiet observation sample budget exhausted')


class Run(base.Run):
    def __init__(self,*args,prior,prior_path,prior_sha,continuation_path=None,continuation_sha=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.prior,self.prior_path,self.prior_sha=copy(prior),prior_path,prior_sha
        self.continuation_path,self.continuation_sha=continuation_path,continuation_sha
        self.budget=Budget();self.intents={};self.counts={};self.refreshes=0
        self.opener.end += 120  # T366 fixed extra observation allowance; total bound 360s.
        self.report.update(tool='T359',read_only_service=False,first_grant=False,revived=False,summoned=False,recalled=False,
            prior_report=prior_path,prior_report_sha256=prior_sha,prior_original_status=prior['status'],
            continuation_report=continuation_path,continuation_sha256=continuation_sha,
            prior_after_public=copy(prior['after_public']),prior_browser_refresh_verified=False if continuation_path else True,
            expected_uid=1,uid_is_root_attestation=True,persistence_verified=False,
            actual_loaded_static_sha256=self.report['assets'],
            limits=['One normal login/slot1; cancel zero POST; one 8D and, only after confirmed, one 8C; normal logout.',
                    'Exact 90 can end as level_rejected, never as a successful management cycle.',
                    'No consumption, movement, battle, retry, reward, SQL, fault injection, automatic reentry or pocket restoration.',
                    'Root attests lease/loaded process. Actual T354 consumption plus fixed T361 closure when original failed.',
                    'One optional normal browser reload; counters plus frozen authoritative observer, no raw capture or save claim.'])
        for key in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):self.report.pop(key,None)

    def capture_owned_observation(self,s):
        world=s.get('world')
        if (self.owned is True and selection.owned_context(s,self.epoch,0) and type(world) is dict
                and world.get('map')=='057' and world.get('player',{}).get('name')=='1707120701'
                and type(world['player'].get('type')) is int and world['player']['type']==0):
            self.report['last_owned_observation']=dict(epoch=s['epoch'],phase=s.get('phase'),ready=s.get('ready'),
                public={key:copy(world.get(key)) for key in reward.FIELDS if key!='epoch'},
                operation=copy(world.get('pet_operation')),scroll_operation=copy(s.get('pet_revive_scroll_operation')),
                packet_counts=selection.counters(s))
            self.save()

    def inspect(self,s):
        self.capture_owned_observation(s);base.owner(s,self.epoch)
        audit(s,SUMMON in self.budget.used,RECALL in self.budget.used,selected=self.stage!='login')
        if s.get('phase')=='online' and s.get('ready') is True:
            current=current_assets(s,self.epoch);self.report['last_public']=current;self.save()
            if self.baseline is not None:
                compare_assets(self.baseline,current,'recall_pending' if RECALL in self.budget.used else 'summon_pending' if SUMMON in self.budget.used else 'initial')
                if 'after_public' in self.report:require(digest(current)==digest(self.report['after_public']),'Final assets changed')
            if hasattr(self,'initial_receipt'):
                self.report['original_receipt_last']=base.original_receipt(s)
                require(digest(self.report['original_receipt_last'])==digest(self.initial_receipt),'Original reward receipt changed')
            op=s['world'].get('pet_operation')
            if op is not None:
                path=RECALL if RECALL in self.budget.used else SUMMON
                require(path in self.intents and op.get('status') in ('pending','confirmed','rejected')
                        and (op['status']!='rejected' or path==SUMMON),'Unknown operation; never retry')
                receipt(s,self.intents[path],path,op['status'])
        return s

    def guard(self,route):
        req=route.request
        try:
            self.check_time();self.http_count+=1
            require(self.http_count<=1200,'Browser request budget exhausted')
            body=req.post_data_json if req.method=='POST' else None;path=urlsplit(req.url).path
            public=self.report.get('summoned_public') if path==RECALL else self.baseline
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,self.identity,public),'Request outside allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Previous browser error');unchanged(self.source,self.head)
                s=self.state()
                if path=='/api/login':
                    self.offline_preflight(s)
                    op,_=self.journal(self.offline_epoch)
                    require(digest(op)==digest(self.initial_operation),'Original operation changed')
                else:self.inspect(s)
                if path=='/api/characters/select':require(reentry.lobby(s,self.epoch,self.old_hash)==self.identity,'Lobby changed')
                if path in (SUMMON,RECALL):
                    idle(s,allow_confirmed=path==RECALL)
                    current=current_assets(s,self.epoch)
                    require(digest(current)==digest(public),'Current selection changed')
                    require(self.report.get('cancel_zero_post') is True,'Cancel proof absent')
                    if path==RECALL:
                        confirmation(s,self.baseline,self.intents[SUMMON],SUMMON,self.counts[SUMMON])
                        require(self.report.get('summoned') is True,'Confirmed summon prerequisite absent')
                    captured=intent(path,body,self.epoch,current)
                    require(captured['request_id'] not in {self.prior['scroll_intent']['request_id'],*(v['request_id'] for v in self.intents.values())},'Request ID reused')
                    self.intents[path]=captured;self.counts[path]=audit(s,SUMMON in self.budget.used)
                    self.report['intents']=copy(self.intents);self.report['counts_before']=copy(self.counts)
                if path=='/api/logout':self.capture_close(s)
                self.budget.claim(path)
                if path=='/api/login':self.owned,self.report['ended_offline'],self.closed_epoch=True,False,None
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)));self.save()
            elif path in reentry.READ_API:self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            route.continue_()
        except Exception as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (SUMMON,RECALL):self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def shot(self,name,action='summon'):
        require(action in ('summon','recall'),'Own management panel only')
        path=self.out/name
        self.page.locator('#pet-'+action+'-panel').screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='own_pet_'+action+'_panel'))

    def select_pair(self):
        self.page.locator('#pet-summon-source').select_option('1')
        self.page.locator('#pet-summon-target').select_option('0')
        view=self.page.evaluate(UI_VIEW)
        require(view['epoch']==self.epoch and view['ready'] is True and view['same_world'] is True
                and view['busy'] is False and view['source']=='1' and view['target']=='0'
                and view['confirm_disabled'] is False and view['cancel_disabled'] is False
                and digest(view['pets'])==digest(self.baseline['pets']),'Normal summon selection differs')
        return view

    def check_ui(self,s,status,action):
        operation=s['world']['pet_operation']
        self.page.wait_for_function('v=>JSON.stringify(petUI.world?.pet_operation)===JSON.stringify(v)&&!petUI.busy',arg=operation)
        view=self.page.evaluate(UI_VIEW)
        require(view['epoch']==self.epoch and view['ready'] is True and view['same_world'] is True
                and view['busy'] is False and view['operation']==operation
                and digest(view['pets'])==digest(s['world']['pets'])
                and ('服务器拒绝了本次召唤' if status=='rejected' else '服务器已确认'+action) in view['status'],'UI authoritative receipt differs')
        return view

    def normal(self):
        before=self.state()
        self.report['offline_preflight'],self.report['prior_close']=self.offline_preflight(before)
        self.epoch=self.offline_epoch+1
        require(self.epoch>self.prior['after_public']['epoch'],'Must enter after actual revival')
        self.report['ended_offline']=True;self.closed_epoch=self.offline_epoch
        self.initial_operation,raw_hash=self.journal(self.offline_epoch)
        require(digest(self.initial_operation)==OPERATION_SHA,'Original reward operation differs')
        base.unselected_receipts(before)
        self.report.update(original_reward_operation_sha256=digest(self.initial_operation),journal_sha256_before=raw_hash)
        self.record('offline_before',before)
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser']=dict(version=self.browser.version)
        self.page=context.new_page();self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',**safe_error(e))))
        self.page.on('response',self.response);self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.petUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay')
        self.stage='login';self.click('#character-login','/api/login')
        waiting=self.wait(lambda s:s.get('phase')=='selecting' and s.get('character_selection') is not None)
        base.unselected_receipts(waiting)
        self.identity=reentry.lobby(waiting,self.epoch,self.old_hash);self.capture_close(waiting)
        self.record('actual02_protected_identity',waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path=='/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection HTTP failed')
        s=self.wait(lambda s:s.get('phase')=='online' and s.get('ready') is True)
        self.capture_close(s);idle(s);audit(s,complete=True)
        self.baseline=current_assets(s,self.epoch)
        self.report['reentry_evidence']=compare_reentry(self.prior['after_public'],self.baseline)
        self.report['before_public']=self.baseline
        self.initial_receipt=base.original_receipt(s)
        require(digest(self.initial_receipt)==digest(self.prior['original_receipt_before']),'T354 reward receipt changed')
        self.report['original_receipt_before']=self.initial_receipt;self.save()
        self.page.wait_for_function('e=>petUI.world===gameplay.world&&worldPreview.live.epoch===e&&worldPreview.live.ready&&!document.getElementById("pet-summon-source").disabled',arg=self.epoch)
        self.stage='ui_navigation';self.page.locator('[data-panel-target="pets-panel"]').click()
        self.page.wait_for_function('()=>document.getElementById("pets-panel").hidden===false')
        self.stage='cancel_preview';posts_before=len([r for r in self.report['requests'] if r['method']=='POST'])
        self.report['cancel_preview']=self.select_pair();self.page.locator('#pet-summon-cancel').click()
        view=self.page.evaluate(UI_VIEW)
        require(view['confirm_disabled'] is True and view['cancel_disabled'] is True and view['operation'] is None
                and '已取消选择，未发送请求' in view['status'],'Local cancel differs')
        self.inspect(self.state())
        require(len([r for r in self.report['requests'] if r['method']=='POST'])==posts_before
                and SUMMON not in self.budget.used and not self.report['errors'],'Cancel submitted action')
        self.report.update(cancel_zero_post=True,cancel_view=view);self.shot('01-cancel.png')
        self.stage='preview';self.report['summon_preview']=self.select_pair();self.shot('02-preview.png')
        self.stage='summon';self.click('#pet-summon-confirm',SUMMON)
        s=self.wait(lambda s:(s.get('world') or {}).get('pet_operation',{}).get('status') in ('confirmed','rejected'))
        rejected=s['world']['pet_operation']['status']=='rejected'
        self.report['summon_evidence']=confirmation(s,self.baseline,self.intents[SUMMON],SUMMON,self.counts[SUMMON],rejected)
        self.report['summon_view']=self.check_ui(s,'rejected' if rejected else 'confirmed','召唤')
        self.shot('03-summon.png')
        if rejected:
            self.report.update(outcome='level_rejected',bounded_management_confirmed=False,level_rejected=True)
        else:
            self.report.update(summoned=True,summoned_public=current_assets(s,self.epoch))
            self.stage='recall_preview';self.page.locator('#pet-recall-source').select_option('0')
            view=self.page.evaluate(UI_VIEW)
            require(view['recall']=='0' and view['recall_disabled'] is False and view['same_world'] is True
                    and view['busy'] is False and '当前首空口袋槽 0' in view['preview']
                    and digest(view['pets'])==digest(self.report['summoned_public']['pets']),'Recall first-empty preview differs')
            self.report['recall_preview']=view;self.shot('04-recall-preview.png','recall')
            self.stage='recall';self.click('#pet-recall-confirm',RECALL)
            s=self.wait(lambda s:(s.get('world') or {}).get('pet_operation',{}).get('kind')=='pet_recall'
                        and s['world']['pet_operation'].get('status')=='confirmed')
            self.report['recall_evidence']=confirmation(s,self.baseline,self.intents[RECALL],RECALL,self.counts[RECALL])
            self.report['recall_view']=self.check_ui(s,'confirmed','收回');self.shot('05-recalled.png','recall')
            self.report.update(recalled=True,outcome='summoned_then_recalled',bounded_management_confirmed=True)
        self.report['after_public']=current_assets(s,self.epoch)
        self.inspect(self.state())
        require(REQUIRED_STATIC<=self.report['assets'].keys(),'Required actual static responses absent')
        # A normal reload is initially detached; the documented UI refresh
        # button opens the existing connection via GET/SSE, never login/resync.
        self.stage='refresh';require(self.refreshes==0,'One browser reload only');self.refreshes+=1
        control_before=selection.counters(s)
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.petUI&&!!window.worldPreview')
        self.page.locator('#live-refresh').click()
        self.page.wait_for_function('()=>worldPreview.live.ready&&petUI.world===gameplay.world')
        self.page.locator('[data-panel-target="pets-panel"]').click()
        refreshed=self.inspect(self.state())
        path=SUMMON if rejected else RECALL
        self.report['refresh_evidence']=confirmation(refreshed,self.baseline,self.intents[path],path,self.counts[path],rejected)
        self.report['refresh_view']=self.check_ui(refreshed,'rejected' if rejected else 'confirmed','召唤' if rejected else '收回')
        after_counts=selection.counters(refreshed)
        require(all(after_counts.get(k,0)==control_before.get(k,0) for k in
                    ('zone:send:141','zone:send:140','zone:receive:143','zone:receive:144','zone:receive:142','zone:receive:83','zone:receive:103')),
                'Management packets changed across normal refresh')
        self.report['refresh_zero_action']=True;self.shot('06-refreshed.png','summon' if rejected else 'recall')
        self.stage='online_quiet_observation';observe_online_quiet(self)
        self.stage='logout';self.click('#live-disconnect','/api/logout')
        ended=self.state();self.report['closes'].append(reward.validate_closed(ended,*self.close_observation))
        self.owned,self.report['ended_offline'],self.closed_epoch=False,True,ended['epoch']
        audit(ended,True,not rejected,complete=True);base.unselected_receipts(ended);self.record('normally_closed',ended)
        final,raw_hash=self.journal(ended['epoch'])
        self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash)
        require(digest(final)==digest(self.initial_operation),'Original reward changed')
        expected=['/api/login','/api/characters/select',SUMMON]+([] if rejected else [RECALL])+['/api/logout']
        require([r['path'] for r in self.report['requests'] if r['method']=='POST']==expected,'POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE absent')
        self.report.update(status='observed',other_assets_unchanged=True,original_reward_unchanged=True)
    def cleanup(self):
        self.opener.end,self.opener.remaining = time.monotonic()+35,8
        current = self.state()
        # A response wait can fail after a management request was handled. Preserve this final
        # same-owner GET before logout clears world, even without ready/ACK.
        self.capture_owned_observation(current)
        if not helper.is_offline(current):
            # Only extend the captured same login attempt; never adopt new ownership.
            require(selection.owned_context(current,self.epoch,0), 'Cleanup ownership changed')
            world = current.get('world')
            if world:
                require(world.get('map') == '057' and world.get('player',{}).get('name') == '1707120701'
                        and type(world['player'].get('type')) is int and world['player']['type'] == 0,
                        'Cleanup fixed owner changed')
            if self.close_observation is None:
                require(self.owned and '/api/login' in self.budget.used, 'No owned login attempt')
            zones = reward.current_close_identity(current,self.epoch,self.epoch)
            require(zones in (0,1) and (self.close_observation is None or zones >= self.close_observation[2]), 'Captured close ownership regressed')
            if current.get('character_selection') is not None and self.identity is not None:
                require(all(current['character_selection'].get(k) == v for k,v in self.identity.items()), 'Captured selection changed')
            self.capture_close(current)
        require(self.close_observation is not None, 'No captured owned close identity')
        def record(path):
            self.report['requests'].append(dict(method='POST',path=path,stage='cleanup'))
            self.save()
        def owned_read():
            state=self.state()
            self.capture_owned_observation(state)
            if not helper.is_offline(state):
                require(selection.owned_context(state,self.epoch,0), 'Cleanup epoch/retry replaced')
                world=state.get('world')
                if world:
                    require(world.get('map')=='057' and world.get('player',{}).get('name')=='1707120701'
                            and type(world['player'].get('type')) is int and world['player']['type']==0,
                            'Cleanup owner/map replaced before dispatch')
            return state
        close = reward.cleanup_owned(self.opener,owned_read,*self.close_observation,self.budget,record)
        self.report['closes'].append(close)
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,self.epoch+1

    def execute(self):
        try:
            self.normal()
        except BaseException as error:
            self.report.update(status='failed', failed_stage=self.stage, error=safe_error(error))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try:
                    self.cleanup()
                except BaseException as error:
                    self.report.update(cleanup_error=safe_error(error), root_action_required=True)
            for obj, method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:
                        getattr(obj,method)()
                    except BaseException as error:
                        self.report['errors'].append(dict(source='browser_cleanup', **safe_error(error)))
            if self.closed_epoch is not None and hasattr(self, 'initial_operation'):
                try:
                    final, raw_hash = self.journal(self.closed_epoch)
                    self.report.update(original_reward_operation_sha256_after=digest(final), journal_sha256_after=raw_hash)
                    require(digest(final) == digest(self.initial_operation), 'Original reward operation changed')
                    self.report['original_reward_unchanged'] = True
                except BaseException as error:
                    self.report.update(status='failed', reward_integrity_error=safe_error(error))
            try:
                unchanged(self.source, self.head)
                read_report(self.prior_path,self.prior_sha)
                if self.continuation_path:read_report(self.continuation_path,self.continuation_sha)
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')),128*1024*1024)).hexdigest() == h
                            for p,h in self.report['assets'].items()), 'Loaded static bytes changed')
                self.report.update(source_hashes_stable=True, assets_stable=True, source_sha256_end=self.source, commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed', source_hashes_stable=False, source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path=ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch(r't359-pet-management-[A-Za-z0-9_-]+',out.name)
            and not out.exists(),'Fresh dedicated output required')
    return out


def parser():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','print-source-digest','fresh-start'):p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output','revive-report','revive-report-sha256','continuation-report','continuation-sha256'):
        p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections'):p.add_argument('--'+name,type=int)
    return p


def main(argv=None):
    import sys
    argv=list(sys.argv[1:] if argv is None else argv)
    flags=[s.split('=',1)[0] for s in argv if s.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused')
    args=parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes()));return 0
    require(args.exclusive_root_lease and args.output and args.revive_report and args.revive_report_sha256
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch>0
                     and args.expected_zone_connections==1)), 'Explicit root lease/prior report/offline closure required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest),'Frozen tool identity required')
    if not args.fresh_start:reward.close_identity(args.expected_close_epoch,args.expected_offline_epoch-1,1)
    source,head=hashes(),selection.commit()
    require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=tool_tree_sources(source,head)
    loaded=observe.loaded_gateway_sources(args.loaded_gateway_commit)
    require({name for name in PRODUCTION if name.startswith('gateway/')}<=loaded.keys(),'Loaded management integration absent')
    prior=prior_report(args.revive_report,args.revive_report_sha256,args.continuation_report,args.continuation_sha256)
    require(args.expected_offline_epoch>prior['after_public']['epoch'],'Prior revival must precede current offline')
    if args.continuation_report:
        require(args.fresh_start and args.expected_offline_epoch>=40,
                'Fixed retry4 T361 closure requires root fresh retry0 process, epoch40 or later')
    old_hash=reentry.pinned_creation()
    out=fresh_output(args.output);out.mkdir(exist_ok=False)
    run=Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,args.expected_zone_connections,
            args.loaded_gateway_commit,loaded,fresh_start=args.fresh_start,
            prior=prior,prior_path=args.revive_report,prior_sha=args.revive_report_sha256,
            continuation_path=args.continuation_report,continuation_sha=args.continuation_sha256)
    run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
