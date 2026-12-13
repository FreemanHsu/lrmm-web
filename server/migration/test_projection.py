"""Offline projection exercise. No live connection or actual save reader."""
import copy
import json
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

SAMPLE=json.loads(Path(__file__).with_name('synthetic.json').read_text())
class Hold(ValueError):
    """Reject the entire projection and withhold publication."""

def check(condition, reason):
    if not condition:
        raise Hold(reason)

def shape(value, template):
    if isinstance(template,dict):
        check(type(value) is dict and value.keys()==template.keys(),'fields')
        for key,sub in template.items():
            shape(value[key],sub)
    elif isinstance(template,list):
        check(type(value) is list,'rows')
        for row in value:
            shape(row,template[0])
    else:
        check(type(value) is type(template),'type')

def uint(value,bits,minimum=0):
    check(type(value) is int and minimum<=value<2**bits,'range')
    return value

def exact(value,minimum=0):
    check(re.fullmatch('0|[1-9][0-9]{0,19}',value),'decimal')
    uint(int(value),64,minimum)
    return value

def project(source):
    shape(source,SAMPLE)
    check(source['scope']==SAMPLE['scope'],'scope')
    h=source['hero']
    account=uint(h['id_idx'],32,1)
    slot=uint(h['hero_order'],8)
    check(slot<3 and source['accounts']==[dict(id_idx=account)],'account')
    check(h['name'] and len(h['name'])<=12 and all(32<=ord(ch)<65536 and
          not 0xd800<=ord(ch)<=0xdfff for ch in h['name']),'name')
    point=[h[k] for k in ('now_zone_idx','now_zone_x','now_zone_y')]
    check(point==[57,91,110],'unreviewed spawn')
    check(source['store']['id_idx']==account,'vault')
    serials=set()
    addresses=set()
    def claim(row,container,cell,limit,stack=False):
        serial=exact(row['serial'],0 if stack else 1)
        if not stack:
            check(serial not in serials,'serial')
            serials.add(serial)
        check(0<=cell<limit and (container,cell) not in addresses,'address')
        addresses.add((container,cell))
        return dict(legacy_serial=serial,container=container,slot=cell)
    hero=claim(h,'roster',slot,3)
    hero.update(account_id=account,name=h['name'],point=point,xp=exact(h['exp']),
                wallet=uint(h['gold'],32))
    out=dict(character=hero,vault=uint(source['store']['store_gold'],32),
             items=[],pets=[],progress={},switches={})
    for key in ('items','pets','stored_pets','quests','switches'):
        for row in source[key]:
            check(row['id_idx']==account and (key=='stored_pets' or row['hero_order']==slot),'owner')
    for r in source['items']:
        check(r['socket_type'] in (0,2),'socket')
        equip=r['socket_type']==2
        check(not equip or r['count']==1,'equipment count')
        stack=r['item_idx']==3704 and not equip
        check(stack or (equip and r['item_idx']==9004),'definition review')
        obj=claim(r,'equipment' if equip else 'bag',r['socket_num'],15 if equip else 80,stack)
        if stack:
            obj['source_key']=[account,slot,'bag',r['socket_num']]
        obj.update(definition=uint(r['item_idx'],32,1),quantity=uint(r['count'],16,1))
        out['items'].append(obj)
    for key in ('pets','stored_pets'):
        for r in source[key]:
            stored=key=='stored_pets'
            prefix='u_store_hench_' if stored else 'u_hench_'
            check(r['table']==prefix+str(account%10),'shard')
            pos=2 if stored else r['position']
            check(stored or pos in (0,1),'position')
            pet=claim(r,('active','pocket','vault')[pos],r['hench_order'],(3,20,60)[pos])
            pet.update(species=uint(r['monster_type'],16,1),xp=exact(r['exp']))
            out['pets'].append(pet)
    for q in source['quests']:
        i=str(uint(q['quest_index'],16,1))
        check(i not in out['progress'],'duplicate quest')
        out['progress'][i]=[uint(q['quest_state'],8),uint(q['end_count'],16)]
    for s in source['switches']:
        i=str(uint(s['switch_number'],16))
        check(i not in out['switches'],'duplicate switch')
        out['switches'][i]=uint(s['success_count'],16)
    check(out['progress']=={'1':[2,1]} and out['switches']=={'7':1,'8':1,'1000':1},'quest review')
    return out

def save(db,source):
    result=project(source)
    hero=result['character']
    key=(hero['account_id'],hero['slot'])
    body=json.dumps(result,ensure_ascii=False,sort_keys=True)
    with db:
        db.execute('CREATE TABLE IF NOT EXISTS projection(account INTEGER,slot INTEGER,body TEXT,PRIMARY KEY(account,slot))')
        db.execute('INSERT OR IGNORE INTO projection VALUES(?,?,?)',(*key,body))
        check(db.execute('SELECT body FROM projection WHERE account=? AND slot=?',key).fetchone()==(body,),'conflict')
    return result

class Projection(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=sqlite3.connect(Path(tmp)/'fixture.db')
            result=save(db,SAMPLE)
            self.assertEqual(result,save(db,SAMPLE))
            conflict=copy.deepcopy(SAMPLE)
            conflict['hero']['gold']-=1
            with self.assertRaises(Hold):
                save(db,conflict)
            db.close()
            db=sqlite3.connect(Path(tmp)/'fixture.db')
            rows=db.execute('SELECT body FROM projection WHERE account=? AND slot=?',(4000000007,1)).fetchall()
            self.assertEqual(len(rows),1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM projection').fetchone(),(1,))
            db.close()
            loaded=json.loads(rows[0][0])
            self.assertEqual(loaded,result)
            hero=loaded['character']
            self.assertEqual((hero['name'],hero['legacy_serial'],hero['point'],hero['xp']),
                             ('合成旅人',str(2**64-1),[57,91,110],str(2**53+1)))
            self.assertEqual((hero['wallet'],loaded['vault']),(2**32-1,123))
            self.assertEqual([(i['container'],i['quantity']) for i in loaded['items']],[('bag',2),('equipment',1)])
            self.assertEqual([(p['container'],p['slot']) for p in loaded['pets']],[('active',0),('pocket',0),('vault',59)])
            self.assertEqual(loaded['progress'],{'1':[2,1]})
            self.assertEqual(loaded['switches'],{'7':1,'8':1,'1000':1})
    def test_stack_identity(self):
        source=copy.deepcopy(SAMPLE)
        source['items'].append(dict(source['items'][0],socket_num=1))
        for serial in ('0','91'):
            source['items'][0]['serial']=source['items'][2]['serial']=serial
            a,_,b=project(source)['items']
            self.assertNotEqual(a['source_key'],b['source_key'])
            self.assertEqual(a['legacy_serial'],b['legacy_serial'])
    def test_hold(self):
        for path,value in [
            (['accounts'],SAMPLE['accounts']*2),(['hero','exp'],1.0),(['hero','exp'],'01'),
            (['hero','serial'],str(2**64)),(['hero','gold'],-1),(['hero','gold'],True),
            (['hero','now_zone_idx'],3),(['hero','name'],'🙃'),(['hero','unknown'],0),
            (['pets',0,'position'],2),(['pets',0,'table'],'u_hench_8'),
            (['pets',1,'position'],0),(['stored_pets',0,'serial'],SAMPLE['pets'][0]['serial']),
            (['stored_pets',0,'hench_order'],60),(['items',0,'socket_type'],1),
            (['items',1,'count'],2),(['items',0,'count'],0),(['items',0,'hero_order'],2),
            (['switches',0,'success_count'],None),(['switches'],[]),(['quests'],SAMPLE['quests']*2)
        ]:
            with self.subTest(path=path,value=value),self.assertRaises(Hold):
                source=copy.deepcopy(SAMPLE)
                cursor=source
                for k in path[:-1]:
                    cursor=cursor[k]
                cursor[path[-1]]=value
                project(source)

if __name__=='__main__':
    unittest.main()
