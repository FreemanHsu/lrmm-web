"""Read only nine S's three public offers, purchase events and selected checkpoints."""
import json
import re

from check_travel_art import check, table
from review_client_saves import ROOT, snapshot
from review_tree_contacts import LOG_ROOT

OFFERS = {80: (19,'超级摆摊证',100), 386: (20,'摆摊用地毯',250), 8019: (21,'解除诅咒药水',500000)}


def offers():
    rows = table('research/s0/c/npc_sale.csv')
    items = table('research/s0/c/item.csv')
    for item, (_,label,price) in OFFERS.items():
        row, = [r for r in rows if r['npc_idx']=='57' and r['sale_idx']==str(item)]
        ref, = [r for r in items if r['idx']==str(item)]
        check(row['status']==ref['status']=='verified' and row['sale_type']=='2' and
              row['offer_occurrences']=='1' and ref['name']==label and
              int(row['buy_ratio'])*int(ref['price'])==price*100, 'sale table mismatch')


def shop_events():
    path = LOG_ROOT/'expansion/account/runtime/standalone-events.ndjson'
    with path.open('rb') as stream:
        for line in stream:
            if not re.match(rb'^\{"id":[0-9]+,"type":"shop(_session|_operation)",',line):
                continue
            event = json.loads(line)
            if event['epoch'] not in (606,608,610):
                continue
            state = event.get('state') or {}
            if (event['type']=='shop_operation' or state.get('pending') or state.get('catalog') or
                    (event['epoch']==606 and event['id']==238)):
                yield event


def check_offers(items):
    check(len(items)==66 and [i['slot'] for i in items]==list(range(66)), 'catalog slots')
    for item,(slot,_,price) in OFFERS.items():
        check([i for i in items if i['resource']==item]==[
            dict(slot=slot,kind=2,resource=item,base_price=price)], 'offer identity or price')


def review(events, states, actions):
    check(actions==[(kind,'api/shop/'+act,status) for act in ('open','buy','close')
                    for kind,status in [('request',None),('response',200)]], 'shop requests')
    check([r['id'] for r in events]==[229,230,231,233,236,238] and
          all(r['epoch']==606 for r in events), 'shop sequence')
    first, reply, *updates, closed = events
    draft, catalog = first['state']['pending'],reply['state']['catalog']
    check(first['result']['status']=='pending' and reply['result']['status']=='received' and
          all(draft[k]==catalog[k]==reply['result'][k] for k in ('request_id','npc','resource','mode')) and
          catalog['resource']==57 and catalog['mode']==0 and catalog['tax_ratio']==100 and
          catalog['revision']==1 and not any(closed['state'].values()), 'catalog binding')
    check_offers(catalog['items'])
    before, cancel, paid, spent, relog = states
    check([s['epoch'] for s in states]==[606,606,606,608,610] and
          [s['last_event_id'] for s in states]==[230,230,237,439,572] and
          all(s['world']['map']=='057' for s in states), 'snapshot sequence')
    for s in states[:3]:
        npc = s['world']['entities']['5:'+str(catalog['npc'])]
        check(s['entry_generation']==4 and npc['kind']==5 and npc['resource']==57 and
              npc['cell']==[97,104], 'merchant identity')
    ops = [r['operation'] for r in updates]
    check(all(o['npc_key']=='5:'+str(catalog['npc']) and o['epoch']==606 and
              o['gold_before']==281971722 and o['expected_gold_after']==281471722 for o in ops),
          'shop owner or balance binding')
    check(len({o['request_id'] for o in ops})==1 and all(
        (o['npc_resource'],o['catalog_revision'],o['catalog_slot'],o['item'],o['quantity'],
         o['unit_price'],o['total_price'])==(57,1,21,8019,1,500000,500000) for o in ops), 'paid offer')
    check([(o['status'],o['inventory_observed'],o['gold_observed'],o['slot']) for o in ops]==[
        ('pending',False,False,None),('pending',True,False,42),('confirmed',True,True,42)], 'receipts')
    check(spent['world']['inventory']==relog['world']['inventory'], 'saved inventory')
    check(before['world']['inventory']==cancel['world']['inventory'] and
          [s['world']['player']['gold'] for s in states]==[281971722]*2+[281471722]*3, 'balance')
    for s,expected in zip(states,[[],[],[(42,8019,1)],[],[]]):
        pocket = s['world']['inventory']['pocket']
        check([(r['slot'],r['item'],r['count']) for r in pocket.values() if r['item'] in OFFERS]==expected,
              'pocket offers')
    for s in (spent,relog):
        q = s['world']['quests']
        check(q['169']==2 and q['170']==1, 'quest stage')


def evidence():
    path = ROOT/'multi-9s-01/timeline.ndjson'
    actions = []
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            if row['kind'] in ('request','response') and row['seat']=='B' and row['path'].startswith('api/shop/'):
                actions.append((row['kind'],row['path'],row.get('status')))
    return list(shop_events()),[snapshot('9s-01/B-'+name) for name in
                                ('merchant','discarded','bought','spent','relog')],actions


if __name__=='__main__':
    offers()
    review(*evidence())
    print('9s-01: 66 offers, 2 market rows observed only, 1 separate potion, 5 checkpoints verified')
