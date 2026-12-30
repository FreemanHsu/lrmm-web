"""Adversarial offline receipts, independent of Playwright, services and accounts."""
from copy import deepcopy
import unittest

from tests.e2e.items import checks
from tests.e2e.items.read_ledger import settlements_sql


def proof():
    item = dict(place='bag', id='ticket', kind=8178, qty=1, slot=7, bound=True,
                expires_at=86421000)
    event = dict(action='claimed', cid='2', version=9, kind=8178, kill='mob',
                 drop='ticket-drop', item='ticket', race=False)
    changes = {i:dict(level=3, xp=x, gp=13, pet='') for i,x in [('1',26), ('2',25)]}
    fight = dict(action='quarry', kill='mob', zone='023', kind=125, group='team',
                 revision=4, mode='random', changes=changes, ground={})
    death = dict(id='mob', killer='2', version=8, shares=[], drops=[], picks=1,
                 unclaimed=1, read_at=30000)
    ledger = {}
    for i, e in changes.items():
        ledger[i] = dict(rewards=[[1,'gold'],[2,'equipment'],[3,'supplies'],[4,'expedition']],
                         gp=[dict(version=1, delta=1000, bound_before=0, bound_after=1000),
                             dict(version=8, delta=13, bound_before=1000, bound_after=1000)],
                         wallet='1013', experience=str(e['xp']), picks=int(i=='2'),
                         kills=int(i=='2'), items=[], pets=[])
        death['shares'].append(dict(character_id=int(i), members=['1','2'], version=8,
            team_id='team', team_version=4, mode='random', settled_at=20000,
            species=125, kill_id='mob', base_xp=34, base_gp=26, share_cursor=0,
            gp=13, hero_xp=e['xp'], pet_xp={}, forfeit_gp=0, forfeit_xp=0))
    ledger['2']['items'].append(dict(item_id='ticket', version=9, prior=None, current_state=item))
    for key, cid, kind in [('ticket-drop','2',8178), ('bottle','1',4367)]:
        pick = None
        if key == 'ticket-drop':
            pick = dict(picked_by=2, picked_at=21000, version=9, drop_id=key, kill_id='mob',
                        kind=kind, qty=1)
        death['drops'].append(dict(kind=kind, qty=1, zone='023', owner_id=int(cid),
            x=123, y=176, drop_id=key, kill_id='mob', protected_until=50000,
            expires=140000, ground=not pick, picked=pick))
        fight['ground'][key] = dict(kind=kind, owner=cid, qty=1, cell=[123,176],
                                    protected=50000, expires=140000)
    return [fight,event], [death], ledger


class ItemReceipts(unittest.TestCase):
    def test_scope(self):
        self.assertIn("current_database()='lrmm_s1_e2e'", settlements_sql(['1']))
        self.assertIn('IN (1,2)', settlements_sql(['1','2']))
        for invalid in ([], ['1','1'], ['1','2','3'], ['９'], ['1 OR TRUE'], ['0'], [1]):
            with self.subTest(ids=invalid), self.assertRaises(AssertionError):
                settlements_sql(invalid)

    def test_spawns_include_exact_old_prefix_and_ordered_new_slots(self):
        sites = []
        for (zone,kind), (n,l,xp,gp,old,extra) in checks.SOURCES.items():
            for i in range(n):
                sites.append(dict(Zone=zone, Kind=kind, Level=l, XP=xp, GP=gp//2,
                                  Cell=[i,i], Drops=old+list(extra.items())))
        catalog = dict(encounters=sites)
        self.assertEqual(len(checks.check_sources(catalog)), 6)
        for k in ('cell','order','map','weight','old'):
            changed = deepcopy(catalog)
            row = changed['encounters'][0]
            if k == 'cell':
                row['Cell'] = [1,1]
            elif k == 'map':
                row['Zone'] = '006'
            elif k == 'order':
                row['Drops'][-2:] = reversed(row['Drops'][-2:])
            elif k == 'weight':
                row['Drops'][-1] = (4375, 5)
            else:
                row['Drops'].pop(0)
            with self.subTest(k=k), self.assertRaises(AssertionError):
                checks.check_sources(changed)

    def test_xp_caps_and_rounding(self):
        for z,k,l,v in [('003',85,1,2),('017',244,2,10),('017',244,4,4),('006',249,3,90),
                        ('006',249,4,8),('023',125,3,34),('023',125,4,8),('023',197,3,50)]:
            self.assertEqual(checks.base_xp(z,k,l), v)
        self.assertEqual(checks.portion(51,['1','2'],7,'2'), 26)

    def test_field_strikes_match_both_hp_observations(self):
        f = proof()[0][0]
        f.update(n=2,initial={'1':41,'2':41},eligible=['1','2'],orders={'1':4,'2':3},
                 hits={'1':[(5,12),(7,10)],'2':[(4,9),(6,10)]})
        checks.verify_strikes(f)
        for why in ('overcount','missing','stale','repeated','zero','wrong_hp','no_order','bad_credit'):
            bad = deepcopy(f)
            if why=='overcount':
                bad['hits']['1'][1] = (7,11)
            elif why=='missing':
                bad['hits']['1'].pop()
            elif why=='stale':
                bad['hits']['2'][0] = (3,9)
            elif why=='repeated':
                bad['hits']['1'][1] = (5,10)
            elif why=='zero':
                bad['hits']['1'] = [(5,0),(7,22)]
            elif why=='wrong_hp':
                bad['initial']['2'] = 42
            elif why=='no_order':
                del bad['orders']['2']
            else:
                bad['eligible'].pop()
            with self.subTest(why=why), self.assertRaises(AssertionError):
                checks.verify_strikes(bad)
        f['changes']['2'].update(gp=0, xp=0)
        f['eligible'] = ['1']
        with self.assertRaises(AssertionError):
            checks.verify_strikes(f)
        f.update(n=1)
        del f['orders']['2']
        f['hits'] = {'1':[(5,15),(6,10),(8,16)],'2':[]}
        checks.verify_strikes(f)
        f.update(group='',kind=197,initial={'1':52,'2':52})
        f['orders']['2'] = 3
        f['hits']['2'] = [(4,11)]
        checks.verify_strikes(f)

    def test_round_splits_and_exact_picked_unit(self):
        stats = checks.verify_run(*proof())
        self.assertEqual((stats['shared'],stats['picks'],stats['generated']), (1,1,{8178:1,4367:1}))
        for k in ('owner','ttl','missing','ground','protection','double','cursor',
                  'paid','bound','wrong_actor','wrong_kind','credit','wrong_slot'):
            events, deaths, rows = proof()
            d = deaths[0]
            unit, other = d['drops']
            if k == 'owner':
                # Even if the client and SQL agree, the ordinary rotation can still be wrong.
                other['owner_id'] = 2
                events[0]['ground']['bottle']['owner'] = '2'
            elif k == 'ttl':
                rows['2']['items'][0]['current_state']['expires_at'] += 1
            elif k == 'missing':
                del events[0]['ground']['bottle']
            elif k == 'ground':
                unit['ground'] = True
            elif k == 'protection':
                unit['protected_until'] -= 1
            elif k == 'double':
                d['drops'].append(deepcopy(unit))
            elif k == 'cursor':
                for row in d['shares']:
                    row['share_cursor'] = 2
            elif k == 'paid':
                d['shares'][1]['hero_xp'] += 1
            elif k == 'bound':
                rows['2']['gp'][1]['bound_after'] += 1
            elif k == 'wrong_actor':
                unit['picked']['picked_by'] = 1
            elif k == 'wrong_kind':
                unit['picked']['kind'] = 8226
            elif k == 'credit':
                rows['1']['gp'][1]['delta'] += 1
            else:
                events[1]['item'] = 'other'
            with self.subTest(k=k), self.assertRaises((AssertionError, ValueError)):
                checks.verify_run(events, deaths, rows)

    def test_transfer_requires_provenance_and_recipient_prestate(self):
        rows, moves = {}, []
        order = dict(action='barter', actors=['1','2'], versions=[8,9], receipt='deal',
                     split=['part','minted'], old_stack='existing', forward='whole', back='back')
        for cid,peer,v,other_v,gp,other in [('1','2',8,9,3,1),('2','1',9,8,1,3)]:
            side = dict(id='deal', version=v, peer=peer, peer_version=other_v,
                        gp=gp, other=other, moves=moves)
            rows[cid] = dict(items=[],pets=[],trades=[side],
                             gp=[dict(reason='trade',version=v,delta=other-gp)])
        rows['2']['items'].append(dict(item_id='existing',version=5,prior=None,
            current_state=dict(id='existing',kind=4368,qty=1,slot=2,place='bag')))
        for a,b,s,t,k in [('1','2','part','minted',4368),('1','2','whole','whole',4367),
                          ('2','1','back','back',4376)]:
            moves.append(dict(trade_id='deal',category='item',qty=1,kind=k,source_id=s,destination_id=t,
                              sender=int(a),recipient=int(b)))
            item = dict(id=s,kind=k,place='bag',slot=10+k%2,qty=1 if t==s else 2)
            marker = dict(item,transfer_from=a,trade_id='deal') if t==s else None
            rows[a]['items'].append(dict(item_id=s,version=7+int(a),prior=item,
                current_state=None if t==s else dict(item,qty=1)))
            rows[b]['items'].append(dict(item_id=t,version=7+int(b),prior=marker,
                current_state=dict(item,id=t,qty=1,slot=20+k%2)))
        checks.verify_barter([order],rows)
        for key in ('bound','marker','moved','copied','slot'):
            bad = deepcopy(rows)
            if key == 'bound':
                bad['2']['items'][0]['current_state']['bound'] = True
            elif key == 'marker':
                bad['2']['items'][2]['prior']['transfer_from'] = '2'
            elif key == 'moved':
                bad['2']['trades'][0]['moves'][0]['destination_id'] = 'existing'
            elif key == 'copied':
                bad['1']['items'][0]['current_state']['qty'] = 2
            else:
                bad['2']['items'].append(dict(version=9,item_id='existing'))
            with self.subTest(key=key), self.assertRaises(AssertionError):
                checks.verify_barter([order], bad)

    def test_consumption_follows_instance_not_total(self):
        old = dict(id='a', kind=4368, place='bag', bound=True, qty=2, slot=17)
        e = dict(cid='1', item='a', kind=4368, prior=2, version=8)
        change = dict(item_id='a', version=8, prior=old, current_state=dict(old,qty=1))
        ledger = {'1':dict(items=[change])}
        checks.verify_consumed(ledger, e)
        for key, value in [('id','other'), ('bound',False), ('qty',0), ('slot',4)]:
            change['current_state'] = dict(old,qty=1)
            change['current_state'][key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                checks.verify_consumed(ledger,e)


if __name__ == '__main__':
    unittest.main()
