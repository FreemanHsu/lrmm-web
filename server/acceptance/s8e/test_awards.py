"""Synthetic S8-E replay and rejection tests. No services or test identities."""
import copy
import unittest
if __package__:
    from . import awards
else:
    import awards


def gp(v,reason,delta,bound=0,after=None,wallet=0):
    return dict(version=v,reason=reason,delta=delta,bound_before=bound,
                bound_after=bound if after is None else after,balance_before=wallet,
                bound_bank_before=0,bound_bank_after=0,bank_delta=0)


def sample():
    ledger = {cid:dict(id=cid,experience='0',level=1,state=dict(pets=[],pity={},version=0,quests={}),
                       pets=[],items=[],pet_progress=[],gp=[],trades=[],rewards=[]) for cid in '123'}
    a,b,c = ledger.values()
    for row in ledger.values():
        row.update(kills=0,picks=0)
    a.update(kills=5,picks=2)
    c['state']['version'] = 1
    c['rewards'] = [[1,'gold']]
    c['gp'] = [gp(1,'grant',1000,0,1000)]
    kills = []
    team = []
    def kill(v,members,seq,pet_awards,pc,share,party=''):
        key = 'owl-'+str(v)
        shares = [dict(kill_id=key,character_id=int(cid),version=v,ordinal=0,forfeit_gp=0,
                       forfeit_xp=0,team_id=party,team_version=int(bool(party)),mode='round',
                       members=list(members),species=197,share_cursor=seq,base_xp=48,base_gp=40,
                       settled_at=100*v,pet_cursor=pc,hero_xp=share,pet_xp=pet_awards,
                       gp=40//len(members)) for cid in members]
        for s in shares:
            ledger[str(s['character_id'])]['gp'].append(gp(v,'combat',s['gp']))
        kills.append(dict(id=key,shares=shares,killer='1',version=v,drops=[]))
    def edit(v,old,new):
        a['pets'].append(dict(version=v,pet_id=new['id'],prior=old,current_state=new))
    a['gp'].append(gp(1,'grant',1000,0,1000))
    for n in range(2):
        v = n*2+2
        kill(v,'12',n,{},0,36,'group')
        key = kills[-1]['id']
        kills[-1]['drops'].append(dict(owner='1',kind=100197,id='d'+str(n),qty=1,zone='023',
            picked_by='1',picked_kill=key,picked_kind=100197,picked_qty=1,picked_at=v*100+1,
            expires=v*100+120000,on_ground=False,picked_version=v+1))
        core = dict(id='wild'+str(n),kind=197,place='pocket',hp=0,level=11,xp=0,slot=n)
        edit(v+1,None,core)
        live = dict(core,hp=110,bound=bool(n))
        edit(6+n,core,live)
        a['gp'].append(gp(6+n,'pet_revive',-30,1000,1000-n*30,1040-n*30))
        team.append(dict(live,place='team',slot=n+1))
        edit(8+n,live,team[-1])
        b['pet_progress'].append(dict(version=v,pity_before={} if not n else {'197':1},pity_after={'197':n+1}))
    b.update(experience='72',level=3)
    b['state'].update(version=4,pity={'197':2})
    pet = dict(id='starter',kind=2,place='pocket',hp=50,level=1,xp=0,slot=0,bound=True)
    edit(10,None,pet)
    a['rewards'] = [[1,'gold'],[10,'pet']]
    team.append(dict(pet,place='team'))
    edit(11,pet,team[-1])
    for n in range(3):
        v = 12+n
        kill(v,'1',0,{p['id']:4 for p in team},n,36)
        a['pet_progress'].append(dict(version=v,pity_before={} if not n else {'197':n},pity_after={'197':n+1}))
        for i,p in enumerate(team):
            new = dict(p,xp=p['xp']+4)
            if i==2 and n==2:
                new.update(level=2,xp=2,hp=56)
            edit(v,p,new)
            team[i] = new
    a.update(experience='180',level=4)
    a['state'].update(pets=team,version=14,pet_cursor=3,pity={'197':3})
    return ledger,list(reversed(kills))


class AwardTests(unittest.TestCase):
    def test_replay(self):
        ledger,kills = sample()
        pristine = copy.deepcopy((ledger,kills))
        result = awards.check(ledger,kills)
        self.assertEqual((ledger,kills),pristine)
        self.assertEqual((result['xp'],result['hero_xp'],result['pet_xp'],result['gp']),(288,252,36,200))
        self.assertEqual((result['shared'],result['three_pet_shares'],result['versioned_picks']),(2,3,2))

    def test_shares(self):
        for field,bad in [('team_version',0),('share_cursor',1),('pet_cursor',2),('species',1),
                          ('base_xp',40),('hero_xp',35),('gp',21),('forfeit_xp',1),('forfeit_gp',1),
                          ('ordinal',1),('kill_id','other'),('members',['2','1'])]:
            with self.subTest(field=field),self.assertRaises(AssertionError):
                ledger,kills = sample()
                kills[-1]['shares'][0][field] = bad
                awards.check(ledger,kills)

    def test_colluding_totals(self):
        ledger,kills = sample()
        for s in kills[-1]['shares']:
            s.update(base_xp=52,hero_xp=39)
            ledger[str(s['character_id'])]['experience'] = str(int(ledger[str(s['character_id'])]['experience'])+3)
        with self.assertRaises(AssertionError):
            awards.check(ledger,kills)

    def test_pets(self):
        for field in ('rotate','progress','pity','release','slot','starter','receipt','cursor','wallet','pickup'):
            with self.subTest(field=field),self.assertRaises(AssertionError):
                ledger,kills = sample()
                a = ledger['1']
                if field=='rotate':
                    kills[0]['shares'][0]['pet_xp'].update(starter=3,wild0=5)
                if field=='progress': a['pets'][-1]['current_state']['xp'] += 1
                if field=='pity': a['pet_progress'][-1]['pity_after']['197'] = 4
                if field=='release': a['pets'][4]['current_state']['bound'] = False
                if field=='slot': a['pets'][2]['current_state']['place'] = 'pocket'
                if field=='starter': a['pets'][6]['current_state']['bound'] = False
                if field=='receipt': ledger['3']['gp'][0]['bound_after'] = 0
                if field=='cursor': a['state']['pet_cursor'] = 4
                if field=='wallet': a['gp'][-1]['delta'] = 41
                if field=='pickup': kills[-1]['drops'][0]['picked_version'] = 4
                awards.check(ledger,kills)

    def test_shop_and_bank(self):
        buy = gp(2,'buy',-100,900,800,950)
        self.assertTrue(awards.cash(buy,{(8344,True):5},None,{}))
        with self.assertRaises(AssertionError):
            awards.cash(buy,{(8344,False):5},None,{})
        bank = dict(gp(3,'bank_in',-200,800,600,850),bank_delta=200,bound_bank_after=200)
        awards.cash(bank,{},None,{})
        with self.assertRaises(AssertionError):
            awards.cash(dict(bank,bound_bank_after=100,bound_after=700),{},None,{})
        with self.assertRaises(AssertionError):
            awards.item_changes([dict(prior=None,current_state=dict(kind=8624,qty=1))])

    def test_bound_mix_direction(self):
        c,_ = awards.rules()
        book = c['companions']
        main = dict(place='pocket',kind=2,hp=50,level=12,bonus=1,slot=4,bound=True)
        sub = dict(place='pocket',kind=85,hp=50,level=10,bonus=1,slot=1)
        result = dict(place='pocket',kind=53,level=11,xp=0,bonus=2,slot=4,bound=True)
        fee = gp(8,'pet_mix',-100)
        awards.fusion([sub,main],[result],fee,False,book)
        for diff in ({'slot':1},{'bound':False},{'level':12},{'bonus':3}):
            with self.subTest(diff=diff),self.assertRaises(AssertionError):
                awards.fusion([sub,main],[dict(result,**diff)],fee,False,book)

    def test_gp_trade_and_bound_sale(self):
        e = gp(1,'trade',-2,1000,1000,1003)
        trade = dict(moves=[],gp=3,other=1)
        awards.cash(e,{},trade,{})
        with self.assertRaises(AssertionError):
            awards.cash(dict(e,balance_before=1002),{},trade,{})
        market = awards.rules()[0]['market']['items']
        sale = gp(2,'sell',10,0,5)
        items = {(8344,True):-1,(8344,False):-1}
        awards.cash(sale,items,None,market)
        with self.assertRaises(AssertionError):
            awards.cash(dict(sale,bound_after=0),items,None,market)

    def test_remainders_and_levels(self):
        self.assertEqual(awards.split(11,3,2),[4,3,4])
        _,t = awards.rules()
        self.assertEqual(awards.advance(t,1,0,32),(3,2))
        self.assertEqual(awards.advance(t,199,0,t[-1]),(200,0))
        for n in range(1,7):
            for total in range(32):
                for cursor in range(n):
                    shares = awards.split(total,n,cursor)
                    self.assertEqual((sum(shares),len(shares)),(total,n))
                    self.assertLessEqual(max(shares)-min(shares),1)


if __name__=='__main__':
    unittest.main()
