"""Finite read-only T811 archive review. No service, credential, or browser calls."""
import json
import sys
from pathlib import Path
from copy import deepcopy
from collections import Counter
import uuid

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway'), str(ROOT / 'tests/browser')]
from verify_enchant_live import require, sha, source_review, terminal, record
from gameplay import inventory_delta, inventory_entry
from entry import map_entry, pet_entry
from shop import shop_catalog, buy_request, gold_update
from equipment_enchant import enchant_result, enchant_request
from test_dye_item_live import assets
from test_fireball_live import differences
from test_pet_heal_live import complete, writes

directory = ROOT / 'var/t811-random-enchant-actual01'
data = (directory / 'report.json').read_bytes()
d = json.loads(data)
raw = (directory / 'packets.ndjson').read_bytes()
rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
require(sha(raw) == d['raw_sha256'], 'Raw hash mismatch')
source = source_review(d)
require(d['actual_game_server'] and not d['synthetic_events'] and not d['errors']
        and d['ended_offline'] and d['normal_close_verified'] and d['source_hashes_stable']
        and d['status'] == 'observed_random_confirmed_requires_root_asset_review', 'Run flags')
steps = {x['step']: x['state'] for x in d['steps'] if not x['step'].startswith('actual_move_')}
require(len(steps) == len([x for x in d['steps'] if not x['step'].startswith('actual_move_')]), 'Duplicate non-move label')
initial = deepcopy(d['initial_assets'])
require(assets(steps['fresh_entry']['world']) == initial and initial['player']['gold'] == 783712, 'Initial assets')
require(initial['inventory']['pocket']['12'] == record(12,201,True), 'Old protected201')
requests = d['requests']
counts = Counter(r['path'] for r in requests)
require(counts == d['action_budget'] == {'/api/login':2,'/api/characters/select':2,'/api/logout':2,
    '/api/move':10,'/api/shop/open':8,'/api/shop/close':8,'/api/shop/buy':6,
    '/api/inventory/enchant':5,'/api/resync':1}, 'Request budget')
require(all(r['http_status'] == 200 for r in requests), 'HTTP status')
ids = [r['body']['request_id'] for r in requests if 'request_id' in r['body'] and r['path'] != '/api/shop/close']
require(len(ids) == len(set(ids)) and all(str(uuid.UUID(x)) == x for x in ids), 'Canonical unique IDs')
require(all(r['body']['slot'] == 2 and r['body']['name'] == '1707120702' for r in requests
            if r['path'] == '/api/characters/select'), 'Owner selection')
require(d['historical_bank_reference']['freshly_observed'] is False and not any('/storage/' in r['path'] for r in requests), 'Bank scope')

# Decode every archived economic packet, preserving its global receive order.
economic = []
for i,r in enumerate(rows):
    b = bytes.fromhex(r['data'])
    if b[0] not in (0x85,0xbe,0xc4): continue
    require(r['epoch'] == 424, 'Economic event after recovery')
    value = inventory_delta(b) if b[0] == 0x85 else gold_update(b) if b[0] == 0xbe else enchant_result(b)
    economic.append((i,r,b[0],value))
expected_events = []
mutations = {}
operations = []
attempts = d['random_attempts']
require([a['branch'] for a in attempts] == [1,2,2,2,3] and d['stop_reason'] == 'all_three_branches_observed'
        and d['observed_random_branches'] == [1,2,3] and not d['missing_random_branches']
        and d['fully_accepted'] is False, 'Finite branch claims')
econ_requests = [r for r in requests if r['path'] in ('/api/shop/buy','/api/inventory/enchant')]
trial = 0
for r in econ_requests:
    body = r['body']; require(body['epoch'] == 424, 'Economic epoch')
    if r['path'] == '/api/shop/buy':
        item = body['expected']['resource']
        if item == 201: trial += 1
        label = '311_batch6' if item == 311 else '201_trial_' + str(trial)
        before,after = steps['before_buy_' + label],steps['buy_result_' + label]
        op = d['receipts']['buy_result_' + label]
        quantity,price,resource = (6,0,77) if item == 311 else (1,2500,33)
        require(item in (311,201), 'Unexpected purchase')
        quote = dict(kind=2,resource=item,base_price=price,tax_ratio=100,quantity=quantity,total=price*quantity,profile_id=f'ordinary-{item}-v1')
        cat = before['shop_session']['catalog']; row = cat['items'][body['slot']]
        require(body == dict(epoch=424,request_id=op['request_id'],npc_key='5:'+str(cat['npc']),
            expected_resource=resource,revision=cat['revision'],slot=row['slot'],expected=quote), 'Exact buy intent')
        require(cat['resource'] == resource and cat['tax_ratio'] == 100 and cat['mode'] == 0
            and row == dict(slot=body['slot'],kind=2,resource=item,base_price=price), 'Fresh catalog binding')
        old = steps['initial_quote_' + str(item)]['shop_session']['catalog']
        require(all(cat[k] == old[k] for k in ('npc','resource','mode','tax_ratio','items')), 'Reopened full catalog')
        slot = next(i for i in range(80) if str(i) not in before['world']['inventory']['pocket'])
        item_after = dict(record(slot,item),count=quantity)
        gp = before['world']['player']['gold'] - price*quantity
        require(op['slot'] == slot and op['item'] == item and op['quantity'] == quantity
            and op['unit_price'] == price and op['total_price'] == price*quantity
            and op['gold_before'] == before['world']['player']['gold'] and op['expected_gold_after'] == gp
            and all(op[k] for k in ('inventory_observed','gold_observed','gold_received')), 'Purchase receipt')
        expected_events += [(0x85,(slot,item_after)),(0xbe,gp)]
        mutations['buy_result_' + label] = ('buy',item_after,price*quantity)
        wire,opcode = buy_request(cat['npc'],100,row['slot'],quantity),157
    else:
        a = attempts[trial-1]; label = 'random_' + str(trial)
        before,after = steps['before_' + label],steps[label + '_result']; op = d['receipts'][label + '_result']
        target = record(13+trial,201); material = dict(record(13,311),count=7-trial)
        branch = a['branch']; target_after = {1:record(13+trial,201,True),2:target,3:None}[branch]
        material_after = dict(material,count=material['count']-1)
        result = dict(result=branch,target_slot=target['slot'] if branch == 1 else None)
        require(body == dict(epoch=424,request_id=op['request_id'],material_slot=13,expected_material=material,
            target_slot=target['slot'],expected_target=target), 'Exact enchant intent')
        require(op['profile_id'] == 'ordinary-hit-stone-311-v1' and op['material'] == material and op['target'] == target
            and op['expected_after'] == dict(material=material_after,target=target_after)
            and op['observed'] == dict(material=True,target=True,result=result), 'Three-proof receipt')
        require(a['request_id'] == op['request_id'] and a['target_before'] == target and a['target_after'] == target_after
            and a['material_before'] == material and a['material_after'] == material_after, 'Attempt summary')
        if branch == 3: expected_events.append((0x85,(target['slot'],None)))
        expected_events += [(0x85,(13,material_after)),(0xc4,result),(0x85,(target['slot'],target_after))]
        mutations[label + '_result'] = ('enchant',(material_after,target['slot'],target_after),0)
        wire,opcode = enchant_request(target['slot'],13),195
    require(op['status'] == 'confirmed' and not op.get('prior_session') and op['request_id'] == body['request_id'], 'Receipt attribution')
    expected_writes = writes(before); key='zone:send:'+str(opcode); expected_writes[key]=expected_writes.get(key,0)+1
    require(writes(after) == expected_writes and before['epoch'] == after['epoch'] == 424, 'Single command')
    operations.append(dict(label=label,request_id=op['request_id'],intent_codec_hex=wire.hex()))
require([(code,v) for _,_,code,v in economic] == expected_events, 'Exact economic packet sequence differs')

expected = deepcopy(initial); phases=[]; spent=0
for step in d['steps']:
    label,s = step['step'],step['state']; w=s['world']
    if w is None: continue
    if label in mutations:
        kind,value,cost=mutations[label]; spent+=cost; expected['player']['gold']-=cost
        if kind == 'buy': expected['inventory']['pocket'][str(value['slot'])] = deepcopy(value)
        else:
            m,slot,t=value; expected['inventory']['pocket']['13']=deepcopy(m)
            if t is None: del expected['inventory']['pocket'][str(slot)]
            else: expected['inventory']['pocket'][str(slot)] = deepcopy(t)
    require(complete(s) and w['synthesis_techniques_complete'] and w['map']=='057'
        and w['player']['name']=='1707120702' and w['player']['type']==0, 'Incomplete owner '+label)
    actual=assets(w)
    require(actual == expected, 'Full stable assets '+label+': '+str(differences(expected,actual)))
    require(w['pets'] == steps['fresh_entry']['world']['pets'], 'Full pet provenance '+label)
    if label in d['asset_differences']: require(d['asset_differences'][label] == differences(initial,actual), 'Reported diff '+label)
    phases.append(dict(phase=label,epoch=s['epoch'],gold=actual['player']['gold'],purchase_cost=spent,pocket_count=len(actual['inventory']['pocket'])))
for line in d['carried_gold_ledger']:
    phase=next(p for p in phases if p['phase']==line['phase'])
    require(line['initial']==783712 and line['carried']==line['expected']==phase['gold']==783712-phase['purchase_cost']
        and line['purchase_cost']==phase['purchase_cost'], 'Carried ledger')

proof_indices=[]; catalogs=[]
for label,groups in d['raw_proofs'].items():
    for kind,proof in groups.items():
        require(len(proof)==(2 if label=='random_5' and kind=='slot85_18' else 1), 'Proof count')
        for r in proof:
            require(rows.count(r)==1 and r['epoch']==424, 'Proof not unique archive member')
            proof_indices.append(rows.index(r))
            if kind=='catalog9C':
                cat=steps[label]['shop_session']['catalog']
                require(shop_catalog(bytes.fromhex(r['data']))=={k:cat[k] for k in ('npc','mode','tax_ratio','items')}, 'Raw catalog')
                catalogs.append(dict(phase=label,npc_resource=cat['resource'],revision=cat['revision'],raw_index=rows.index(r)))
require(len(proof_indices)==len(set(proof_indices)) and set(proof_indices)=={i for i,r in enumerate(rows) if r['data'][:2] in ('9c','85','be','c4')}, 'Unexplained or reused economic/catalog proof')
for name in ('fresh_entry','recovered','relogged'):
    s=steps[name]; rr=[r for r in rows if r['epoch']==s['epoch']]
    for code in ('66','68'):
        selected=[r for r in rr if r['data'].startswith(code)]; require(len(selected)==1, 'Entry count')
        r=selected[0]; b=bytes.fromhex(r['data'])
        if code=='68': require(inventory_entry(b)==s['world']['inventory'], 'Raw inventory68')
        else:
            parsed=map_entry(b,r['received_ms'])
            require(parsed['map']==s['world']['map'] and all(s['world']['player'][k]==v for k,v in parsed['player'].items()), 'Raw owner66')
    pets=[pet_entry(bytes.fromhex(r['data'])) for r in rr if r['data'].startswith('67')]
    require(len(pets)==6 and all(any(all(p[k]==v for k,v in rawpet.items()) for p in s['world']['pets'].values()) for rawpet in pets), 'Raw pets67')
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1}, 'Entry action replay')
for step in d['steps']:
    if step['step'].endswith('_cancel'):
        index=d['steps'].index(step); before=d['steps'][index-1]['state']; after=step['state']
        require(writes(before)==writes(after) and assets(before['world'])==assets(after['world']), 'Cancel commands/assets')
endings=[terminal(s) for s in d['completed_logouts']]+[terminal(d['terminal_state'])]
require(endings==[{'closed_epoch':425,'offline_epoch':426},{'closed_epoch':427,'offline_epoch':428}], 'Normal closes')
require(expected['player']['gold']==771212 and spent==12500 and expected['inventory']['pocket']['13']==d['remaining311']==record(13,311), 'Final remainder')
result=dict(status='finite_archive_review_consistent',report_sha256=sha(data),raw_sha256=sha(raw),source=source,
    script_sha256=sha(Path(__file__).read_bytes()),http_count=len(requests),http_paths=dict(counts),
    branches=[a['branch'] for a in attempts],operations=operations,economic_packet_count=len(economic),
    economic_sequence=[dict(raw_index=i,epoch=r['epoch'],data=r['data']) for i,r,_,_ in economic],
    raw_catalogs=catalogs,phases=phases,normal_closes=endings,initial_assets=initial,final_assets=expected,
    unexplained_differences=[],limits=['RX archive plus HTTP/counters; encoded intents are reconstructed, not outbound capture.',
    'No probability estimation, refusal, pending cut, other target/recipe or Windows acceptance.',
    'No fresh bank balance or SQL query; selected SQL/screenshots remain root review.'])
(Path(__file__).parent/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','http_count','branches','economic_packet_count','normal_closes','unexplained_differences')},ensure_ascii=False))
