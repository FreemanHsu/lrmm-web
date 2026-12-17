import unittest
from copy import deepcopy
from .checks import group_name, split_source, deposited
from .checks import HP, MP, bank, buy, refill, ready, items, game, split_check, audit


def row(i,qty,bound=True,kind=MP):
    return dict(slot=i,id=str(i),qty=qty,kind=kind,bound=bound)


def snap(bag, wallet=(1400,900,0,0)):
    g,b,t,u = wallet
    return dict(world=dict(player=dict(gold=str(g)),game=dict(points=4,bag=bag,
                economy=dict(bound_gold=b,bank=str(t),bound_bank=u,vault=[]))))


class TestShop(unittest.TestCase):
    def test_exact_free_and_mixed_order(self):
        lines,total,bound,result = buy((965,900,0,0),{3:1,1:1,0:1})
        self.assertEqual((total,bound,result),(65,False,(900,900,0,0)))
        self.assertEqual([r['price'] for r in lines],['20','20','25'])
        self.assertEqual(buy((964,900,0,0),{3:1,1:1,0:1})[2:],(True,(899,835,0,0)))
        with self.assertRaises(AssertionError):
            buy((64,0,0,0),{3:1,1:1,0:1})

    def test_bound_first(self):
        self.assertEqual(bank((1345,905,0,0),'in',906),(439,0,906,905))
        self.assertEqual(bank((439,0,906,905),'out',902),(1341,902,4,3))
        self.assertEqual(bank((161,0,4,3),'out',4),(165,3,0,0))
        with self.assertRaises(AssertionError):
            bank((439,0,906,905),'out',907)

    def test_refill_with_healing(self):
        for hp in range(11):
            bag = [row(0,10)] + ([row(1,hp,True,HP)] if hp else [])
            wallet = 1000
            while not ready(snap(bag,(wallet,900,0,0))):
                wallet += 12
                self.assertLess(wallet,2000)
            bag[0]['qty']-=1
            bag.append(row(2,2,False,HP))
            f = (wallet-59,902,4,3)
            order = refill(snap(bag,f))
            _,total,bound,remaining = buy(f,order)
            self.assertTrue(bound and total>902 and remaining[1]==0 and remaining[0]>=110)
            self.assertGreaterEqual(sum(order.values())+9+hp+2,80)

    def test_split_exact(self):
        old = snap([row(1,10)])
        new = snap([row(1,8),row(79,2)])
        self.assertEqual(split_check(old,new,row(1,10),79,2),row(79,2))
        game(new)['bag'][1]['bound']=False
        with self.assertRaises(AssertionError):
            split_check(old,new,row(1,10),79,2)
        with self.assertRaises(AssertionError):
            items(snap([row(1,1),row(1,1)]))

    def test_audit_exact_binding_and_rejection(self):
        rows = [dict(id='a',v=8,result='存入',old=[1345,905,0,0],new=[439,0,906,905]),
                dict(id='b',v=9,result='拆分',old=[None]*4,new=[None]*4)]
        events = [dict(id='a',v=8,result='存入',before=rows[0]['old'],after=rows[0]['new']),
                  dict(id='b',v=9,result='拆分',before=rows[0]['new'],after=rows[0]['new']),
                  dict(id='c',code='FULL')]
        audit(rows,events)
        wrong = deepcopy(rows)
        wrong[0]['new'][3]-=1
        for corrupt in (wrong,rows[:1],rows+[dict(id='c')],rows+rows):
            with self.assertRaises(AssertionError):
                audit(corrupt,events)

    def test_groups(self):
        for value in ('shops','shops2','shops10'):
            self.assertEqual(group_name(value),value)
        for bad in ('shops0','shops02','shops-2','shops2/','other','shops２'):
            with self.assertRaises(ValueError):
                group_name(bad)

    def test_78_slots_to_full_and_vault(self):
        for kind,bound in ((376,False),(HP,False),(MP,True)):
            bag = [row(i,1,True,MP if i<64 else HP) for i in range(75)]
            bag += [row(75,1,True,431),row(76,33,bound,kind),row(77,5,False,HP)]
            if not bound:
                del bag[76]['bound']
            s = snap(bag,(114,1,3,2))
            for slot in (78,79):
                source = split_source(s)
                self.assertEqual(source['kind'],kind)
                after = deepcopy(s)
                game(after)['bag'][76]['qty']-=1
                game(after)['bag'].append(dict(source,slot=slot,id=str(slot),qty=1))
                single = split_check(s,after,source,slot,1)
                s = after
            moved = deepcopy(s)
            game(moved)['economy']['vault']=[dict(game(moved)['bag'].pop(),slot=0)]
            self.assertEqual(deposited(s,moved,single)['id'],'79')
            game(moved)['economy']['vault'][0]['bound']=not bound
            with self.assertRaises(AssertionError):
                deposited(s,moved,single)
        with self.assertRaises(AssertionError):
            split_source(snap([row(0,79)]))
