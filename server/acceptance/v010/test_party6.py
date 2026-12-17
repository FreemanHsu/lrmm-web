"""No browser, file-backed account or SQL. Run using python3 -B -m unittest."""
from copy import deepcopy
import json
import unittest
from party6_check import BOSS, HP, PLAN, verify


def case(n,active):
    ids = ['90','100','50','60','35','23'][:n]
    order = sorted(ids[:active])
    base = 180718518516
    total = base * {1:100,2:150,3:195,6:300}[active] // 100
    team = dict(id='team' if n>1 else '',version=5 if n>1 else 0,mode='round')
    death = dict(id='m',killer=ids[0],version=2,shares=[],drops=[],unclaimed=0,picks=active+1)
    before,after = {},{}
    opening,closing,offsets = [],[],[]
    for seat,cid in enumerate(ids):
        pets = [dict(id=f'p{i}',place='team',level=180,slot=i,xp=0,hp=400) for i in range(3)]
        a = dict(receipts=1,kills=0,picks=0,wallet='25000',experience='0',level=180,map='094',
                 gp=[],items=[],pets=[],adventure=[],operations=[],rewards=[],pet_progress=[],
                 state=dict(pets=pets,bound_gold=25000,bag=[],pet_cursor=1,pity={}))
        before[cid] = a
        b = after[cid] = deepcopy(a)
        opening.append([0,25000])
        if seat>=active:
            closing.append([0,25000])
            offsets.append(None)
            continue
        offsets.append(seat/10)
        def rotated(amount,size,first):
            out = [amount//size]*size
            for i in range(amount % size):
                out[(first+i)%size]+=1
            return out
        share = rotated(total,active,2)[order.index(cid)]
        gp = rotated(154,active,2)[order.index(cid)]
        xp = share-share//4
        px = rotated(share//4,3,1)
        for p,v in zip(b['state']['pets'],px):
            p['xp']=v
        death['shares'].append(dict(character_id=int(cid),version=2,settled_at=11,species=BOSS,
            kill_id='m',team_id=team['id'],team_version=team['version'],members=order,mode='round',
            base_xp=base,base_gp=154,forfeit_xp=0,forfeit_gp=0,hero_xp=xp,gp=gp,pet_cursor=1,
            share_cursor=2,pet_xp={p['id']:p['xp'] for p in b['state']['pets']}))
        hit = rotated(HP,active,0)[seat]
        b.update(receipts=4,kills=int(seat==0),experience=str(xp),wallet=str(25000+gp),
                 operations=[[2,f'宠1 · 沙耶少女受到暴击 -{hit}']],gp=[dict(version=2,delta=gp)])
        closing.append([xp,25000+gp])
        for kind in ([8633,6301] if seat==0 else [8633]):
            b['state']['bag'].append(dict(kind=kind,qty=1))
            b['picks']+=1
            death['drops'].append(dict(id=f'{seat}-{kind}',kind=kind,qty=1,owner=cid,picked_by=cid,
                zone='094',picked_kill='m',on_ground=False,picked_kind=kind,picked_qty=1,
                picked_at=20,expires=30,picked_version=3))
    return dict(death=death,ids=ids,active=active,team=team,before=before,after=after,
                opening=opening,closing=closing,base_xp=base,elapsed=14.5,offsets=offsets)


class ChromeChecks(unittest.TestCase):
    def test_all_sizes(self):
        for n,active in PLAN:
            out=verify(**case(n,active))
            self.assertEqual(out['eligible'],active)
            self.assertEqual(out['totals']['gp'],154)
            self.assertEqual(out['totals']['pickups'],active+1)
            self.assertNotIn('character_id',json.dumps(out))
            for seat in out['seats'][active:]:
                self.assertEqual(seat['total_xp']+seat['gp']+seat['pickups'],0)

    def test_invalid(self):
        for kind in ('idle','hit','shares','cursor','owner','xp','pet','bag','membership','picked'):
            with self.subTest(kind=kind):
                x=case(6,2)
                d=x['death']
                b=x['after']['90']
                if kind=='idle':
                    x['after']['23']['state']['pity']['1911']=1
                if kind=='hit':
                    b['operations'][0][1]='沙耶少女闪避'
                if kind=='shares':
                    d['shares'].pop()
                if kind=='cursor':
                    d['shares'][0]['pet_cursor']+=1
                if kind=='owner':
                    d['drops'][0]['owner']='23'
                if kind=='xp':
                    x['closing'][0][0]+=1
                if kind=='pet':
                    b['state']['pets'][1]['xp']+=1
                if kind=='bag':
                    b['state']['bag'].pop()
                if kind=='membership':
                    d['shares'][0]['members'].reverse()
                if kind=='picked':
                    d['drops'][0]['picked_by']='100'
                with self.assertRaises(AssertionError):
                    verify(**x)
