"""Finite offline153 payload audit; no SQL, sockets, processes or original writes."""
from pathlib import Path
import hashlib
import json
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_quest_entry import IMAGE, PINS, row
from research_core_save import Ext3Snapshot, SOURCES
from ordinary_pickup import OrdinaryPickup
from inventory_ops import InventoryMove
from inventory_transfer_profiles import ordinary_stack
from shop_sale_price import profile

digest = lambda raw: hashlib.sha256(raw).hexdigest()
names = ['s_mob.frm','s_mob.MYD','s_mobitem.frm','s_mobitem.MYD','s_item.frm','s_item.MYD','s_monster.frm','s_monster.MYD']
snapshot = Ext3Snapshot(IMAGE)
try:
    tables = {}
    for name in names:
        path = '/var/lib/mysql/S_Data/' + name
        raw = snapshot.file(path)
        expected = PINS[name] if name in PINS else SOURCES[path]['sha256']
        assert digest(raw) == expected
        tables[name] = raw
finally:
    snapshot.handle.close()

def fields(name, count, first='idx'):
    symbols = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables[name+'.frm'])
    at = max(i for i,v in enumerate(symbols) if v == first.encode())
    return [v.decode() for v in symbols[at:at+count]]

mob = row(tables['s_mob.MYD'],19024,61,47)
mob['named_fields'] = dict(zip(fields('s_mob',61),mob['fields']))
assert mob['end_exclusive'] == 19158 and mob['fields'][1:2] == ['23'] and mob['fields'][14] == '153' and mob['fields'][18] == '43'
drop = row(tables['s_mobitem.MYD'],3681,33,43)
assert drop['end_exclusive'] == 3760
v = list(map(int,drop['fields']))
drop['base_money'],drop['bonus_money'] = v[1:3]
drop['nonzero_slots'] = [dict(slot=i,item=v[3+i],percent_raw=v[13+i],count=v[23+i]) for i in range(10) if v[3+i]]
monster = row(tables['s_monster.MYD'],9284,12,153)
monster['named_fields'] = dict(zip(fields('s_monster',31,'type')[:12],monster['fields']))
assert monster['end_exclusive'] == 9335
item = row(tables['s_item.MYD'],22363,50,170)
item['named_fields'] = dict(zip(fields('s_item',50),item['fields']))
assert item['end_exclusive'] == 22482
catalog = json.loads((ROOT/'web/game-catalog.json').read_text())
state_path = ROOT/'var/daily-loop/practice-entry04/state.json'
state = json.loads(state_path.read_text())
observed = [{k:e.get(k) for k in ('kind','resource','level','hp','max_hp','status')}
            for e in state['world']['entities'].values() if e.get('kind') == 4 and e.get('resource') == 153]

rec = dict(slot=3,item=170,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
op = OrdinaryPickup('synthetic153drop',dict(id=9,kind=0,item=170,count=1,cell=[1,1],generation=1),{},100,sequence=0)
assert op.observe_inventory({'3':rec},3,sequence=1) is None
assert op.observe_pickup(3,100,9,sequence=2) == 'confirmed'
move = InventoryMove('synthetic153move',3,79,rec)
after = {'79':dict(rec,slot=79)}
assert move.observe(after,3) is None and move.observe(after,79) == 'confirmed'
assert ordinary_stack(rec,3) is False and profile(170) is None
result = dict(scope='offline fixed original payloads and synthetic pure probes; not active-row enumeration/current deployment/drop guarantee',
 image=str(IMAGE),original_member_sha256={n:digest(b) for n,b in tables.items()},mob153_map023=mob,drop43=drop,
 monster153_prefix12=monster,item170=item,catalog_display_only={k:catalog['items'].get(k) for k in ['170','9999']},
 frozen_entry=dict(source=str(state_path.relative_to(ROOT)),sha256=digest(state_path.read_bytes()),epoch=state['epoch'],map=state['map'],ordinary153=observed,
  drops_present=len(state['world']['drops']),active208=[p for p in state['world']['pets'].values() if p.get('resource')==208 and p.get('storage')==0]),
 pure_checks=['170 kind0 new-slot pickup requires85+own87: passed','170 whole-item move to empty slot needs both slots: passed',
  '170 manual stack profile absent','170 trusted sale profile absent'],
 limitations=['Raw percent/core_rate fields are not current probabilities','9999 semantics not established here',
  'No153 kill/drop/pickup/sale/storage/save performed','Historical/frozen entities never become new request preimages'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'drop43':drop['nonzero_slots'],'item170':{k:item['named_fields'].get(k) for k in ['price','type','maxCnt','duration','duration_type','restrict_type']},'checks':result['pure_checks']},ensure_ascii=False))
