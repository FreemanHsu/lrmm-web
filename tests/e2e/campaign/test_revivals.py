import json
import unittest
from unittest.mock import patch

from tests.e2e.campaign import revivals


def record(wallet=100,kill=0):
    gross=wallet+kill
    fee=min(30,gross//2)
    balance=gross-fee
    result=f'已在马吉利塔复活，支付 {fee} GP，经验、物品与宠物保留'
    if kill:result=f'击败怪物 · 获得 10 经验，宠物合计 5，{kill} GP · '+result
    r=dict(id='2',operations=[[3,result]],gp=[])
    if wallet:r['gp'].append(dict(version=1,reason='grant',balance_before=0,balance_after=wallet))
    if wallet!=balance:
        r['gp'].append(dict(version=3,reason='revival',delta=balance-wallet,
                            balance_before=wallet,balance_after=balance))
    observed=[dict(origin='031',version=3,gold=balance,fee=fee,result=result)]
    book=dict(id='2',fees=[dict(version=3,fee=fee,wallet_before=gross,wallet_after=balance)],
              kills=[[3,kill]] if kill else [])
    return r,observed,book


class Revivals(unittest.TestCase):
    def test_read_scope(self):
        for ids in (['2'],['2','2'],['0','1'],['1','a'],['1','２'],['1','-2'],['1','2,3']):
            with self.assertRaises(AssertionError):revivals.query(ids)
        with patch.object(revivals.subprocess,'run') as execute:
            execute.return_value.stdout='\n'.join(json.dumps(dict(id=i,fees=[],kills=[])) for i in ('1','2'))
            self.assertEqual(set(revivals.read(['1','2'])),{'1','2'})
            argv=execute.call_args.args[0]
            self.assertEqual(argv[argv.index('-h')+1],str(revivals.audit.SOCKET))
            self.assertEqual(argv[argv.index('-d')+1],'lrmm_s1_e2e')
            self.assertEqual(execute.call_args.kwargs['env']['PGOPTIONS'],'-c default_transaction_read_only=on')
            self.assertIn("current_database()='lrmm_s1_e2e' AND c.id IN (1,2)",argv[-1])
            self.assertIn('SUM(gp-forfeit_gp)',argv[-1])

    def test_fee_is_post_kill_while_gp_is_net(self):
        for wallet,kill in ((100,0),(9,0),(0,0),(1,0),(100,30),(50,10),(2,4),(300,40)):
            with self.subTest(wallet=wallet,kill=kill):
                revivals.verify_revivals(*record(wallet,kill))

    def test_same_tick_multiple_kills(self):
        r,events,book=record(70,30)
        result=events[0]['result'].replace('30 GP · 已在','10 GP · 获得 2 经验，宠物合计 1，20 GP · 已在')
        r['operations'][0][1]=events[0]['result']=result
        revivals.verify_revivals(r,events,book)
        book['kills'][0][1]=20
        with self.assertRaises(AssertionError):revivals.verify_revivals(r,events,book)

    def test_ordinary_map_has_no_missing_or_duplicate_sources(self):
        for field in ('events','operations','gp','fees'):
            for extra in (False,True):
                r,events,book=record()
                rows=events if field=='events' else book['fees'] if field=='fees' else r[field]
                if extra:rows.append(rows[-1])
                else:rows.pop()
                with self.assertRaises(AssertionError):revivals.verify_revivals(r,events,book)

    def test_zero_net_does_not_allow_even_a_zero_gp_entry(self):
        for args in ((0,0),(100,30)):
            r,events,book=record(*args)
            r['gp'].append(dict(version=3,reason='revival',delta=0))
            with self.assertRaises(AssertionError):revivals.verify_revivals(r,events,book)

    def test_fees_credits_and_ui_must_match(self):
        for field in ('version','fee','wallet_before','wallet_after'):
            r,events,book=record(70,10)
            book['fees'][0][field]+=1
            with self.assertRaises(AssertionError):revivals.verify_revivals(r,events,book)
        r,events,book=record(70,10)
        events[0]['gold']+=1
        with self.assertRaises(AssertionError):revivals.verify_revivals(r,events,book)
        r,events,book=record(70,10)
        r['gp'][-1]['delta']=-30
        with self.assertRaises(AssertionError):revivals.verify_revivals(r,events,book)
