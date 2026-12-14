"""Entirely synthetic page and SQL response. No browser, fixture files or database."""
from copy import deepcopy
import hashlib
import json
import unittest
import web_audit as a


def scene():
    stats=dict(str=6,dex=5,aim=5,luck=5,hp=100,mp=50)
    hero=dict(name='private-name',id='9876543210',level=1,gold='100',experience='0',cell=[91,110],map='057',
              stats=stats,slot=0,type=0,head=8569,entry_layer=254,content_version=2)
    curve=[100*i for i in range(200)]+[0]
    gear={}
    items={}
    for kind,part in enumerate(('helmet','armor','boots'),101):
        gear[part]=dict(id='private-item-'+part,kind=kind,slot=-1,qty=1,upgrade=7,misses=4)
        items[str(kind)]=dict(name='工装',level=1,part=part,limit=1,stats=[2,2,0,0,0,0],set='ruby')
    active=dict(id='ruby',name='宝石',pieces=3,stats=[0,0,4,0,0,0])
    market=dict(items=items,sets={'ruby':active})
    book=dict(pets={'2':['甲',1,0],'85':['乙',1,0],'99':['丙',9,0]},cores={'2':[5,100]},recipes=[[2,85,99,1,0,100]])
    catalog=dict(catalog=dict(market=market,companions=book))
    econ=dict(gear=gear,bank='0',bound_bank=0,bound_gold=0,vault=[],sets=[active],effective=dict(stats,str=33,dex=11,aim=9))
    roster=[]
    for i,k in enumerate((2,85)):
        p=dict(id=f'private-pet-{i}',kind=k,place='pocket',slot=i,level=9,xp=0,hp=30,mp=1,
               max_hp=98,max_mp=36,bonus=0,gear=dict(id='',kind=0,qty=0,slot=0),
               role='突击',affinity='焰息',power_bonus=0,core_rate=0,core_pity=0,effective_level=3,
               effective_max_hp=62,effective_max_mp=24,effective_hp=19,effective_mp=1,next_xp=90)
        if i==0:
            # IV -8, truncation toward zero. Actual max 93/35. Effective max 59/23.
            p.update(iv=-8,max_hp=93,max_mp=35,core_rate=5,core_pity=100,
                     effective_max_hp=59,effective_max_mp=23,effective_hp=20)
        roster.append(p)
    recipes=[dict(main=2,sub=85,kind=99,main_level=3,sub_level=1,cost=100)]
    dex=dict(total=3,recipes_total=1,pets=[a.profile(k,book,a.DEFAULT) for k in (2,85)],recipes=recipes,hints=[])
    previews=[dict(main=roster[0]['id'],sub=roster[1]['id'],kind=99,level=9,effective_level=3,cost=100,chance=100,
                   allowed=True,bonus=1,bound=True,prior_bound=True,misses=2,guaranteed=True,
                   main_required_level=3,sub_required_level=1,reason='')]
    books=[dict(title=t,quest=q,ready=q==0,read=q==0) for t,q,_ in a.VOLUMES]
    pets=dict(list=roster,pity={},mix_skill=0,granted=False,near=True,revive_cost=30,previews=previews,dex=dex,
              names={'2':'甲','85':'乙','99':'丙'},books=books)
    bag=[dict(id='private-loot',kind=101,qty=1,slot=0,name='工装',upgrade=8,misses=3,bound=True)]
    game=dict(bag=bag,grants={},version=12,points=0,auto=False,weapon=0,armor=102,skills=dict(levels={},points=2),
              quests=dict(states={},flags={}),pets=pets,economy=econ,max_hp=100,max_mp=50,next_xp=100)
    return dict(world=dict(player=hero,game=game)),catalog,curve


class WebAudit(unittest.TestCase):
    def setUp(self):
        self.args=scene()
        self.game=self.args[0]['world']['game']
        self.proof=a.capture(*self.args)
        self.rows=[dict(collection=True,errors=[],saved='a'*64)]

    def test_canonical_jsonb(self):
        text='{"b": true, "aa": 2, "乙": "值", "bbba": [false, null, 0]}'
        self.assertEqual(a.digest(dict(bbba=[False,None,0],aa=2,b=True,乙='值')),hashlib.sha256(text.encode()).hexdigest())
        self.assertNotEqual(a.digest(1),a.digest(True))

    def test_sql_minimal(self):
        sql=a.query_sql(self.proof)
        self.assertIn('public.collection_ledger',sql)
        self.assertIn('transaction_read_only',sql)
        self.assertNotRegex(sql,r'@[A-Z]+@')
        self.assertNotRegex(sql,r'(?i)\b(insert|update|delete|create|copy|truncate|drop|accounts|password_hash)\b')
        for hidden in ('private-', '9876543210','宝石','工装'):
            self.assertNotIn(hidden,sql)
            self.assertNotIn(hidden,json.dumps(a.verify(self.proof,self.rows),ensure_ascii=False))
        self.assertEqual(self.proof['fields']['mix_bound'],a.digest({'2+85':True}))
        self.assertEqual(self.proof['fields']['mix_miss'],a.digest({'2+85':2}))

    def test_injection_denied(self):
        for field,value in [('actor',"';SELECT 1;--"),('directions',[[1,'2)']]),('directions',[[1,True]])]:
            with self.assertRaises(a.Mismatch):
                a.query_sql(dict(self.proof,**{field:value}))

    def test_no_assert_bypass(self):
        self.assertRaises(a.Mismatch,a.verify,self.proof,[])
        self.assertRaises(a.Mismatch,a.verify,self.proof,self.rows*2)
        self.assertRaises(a.Mismatch,a.verify,self.proof,[dict(self.rows[0],collection=False)])
        for key in a.FIELDS:
            self.assertRaisesRegex(a.Mismatch,'persisted.'+key,a.verify,self.proof,[dict(self.rows[0],errors=[key])])

    def test_hidden_change_survives_restart_check(self):
        report=a.verify(self.proof,self.rows)
        self.assertTrue(a.compare(report,deepcopy(report)))
        self.rows[0]['saved']='b'*64
        self.assertRaisesRegex(a.Mismatch,'restored',a.compare,report,a.verify(self.proof,self.rows))

    def test_gear_delta_and_sets(self):
        self.game['bag'][0]['misses']=1
        self.assertNotEqual(a.capture(*self.args)['fields']['bag'],self.proof['fields']['bag'])
        self.game['bag'][0]['misses']=5
        self.assertRaisesRegex(a.Mismatch,'misses',a.capture,*self.args)
        self.game['bag'][0]['misses']=3
        self.game['economy']['sets']=[]
        self.assertRaisesRegex(a.Mismatch,'sets',a.capture,*self.args)
        self.game['economy']['sets']=[self.args[1]['catalog']['market']['sets']['ruby']]
        self.game['economy']['effective']['str']-=1
        self.assertRaisesRegex(a.Mismatch,'effective',a.capture,*self.args)

    def test_derived_pet_fields(self):
        p=self.game['pets']['list'][0]
        for key in ('role','affinity','power_bonus','core_rate','core_pity','effective_level','effective_max_hp',
                    'effective_max_mp','effective_hp','effective_mp','next_xp'):
            old=p[key]
            p[key]=None
            self.assertRaises(a.Mismatch,a.capture,*self.args)
            p[key]=old
        p['iv']=-9
        self.assertRaisesRegex(a.Mismatch,'iv',a.capture,*self.args)

    def test_guarantee_binding_dex(self):
        pets=self.game['pets']
        p=pets['previews'][0]
        for k,v in [('guaranteed',False),('bound',False),('chance',80),('sub','private-pet-0'),('misses',1)]:
            old=p[k]
            p[k]=v
            self.assertRaises(a.Mismatch,a.capture,*self.args)
            p[k]=old
        pets['dex']['recipes'][0]['cost']=1
        self.assertRaisesRegex(a.Mismatch,'recipe_dex',a.capture,*self.args)

    def test_projection_leak(self):
        self.game['pets']['names']['500']='hidden'
        self.assertRaisesRegex(a.Mismatch,'names',a.capture,*self.args)

    def test_power_truncation(self):
        self.assertEqual(a.adjust(62,-8,75),-3)
        self.assertEqual(a.adjust(62,8,75),3)


if __name__=='__main__':
    unittest.main()
