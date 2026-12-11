"""Read-only pure-model probes for 357/5917; outputs only in this evidence folder."""
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_quest_entry import RawExt, IMAGE, member, row
from research_hp_item import SCT, crypt, TABLE
from inventory_ops import InventoryMove
from ordinary_pickup import OrdinaryPickup
from inventory_transfer_profiles import ordinary_stack
from shop_sale_price import profile as sale_profile

archive = json.loads((ROOT/'docs/tasks/T372-npc-sale-semantics.md').read_text().split(
    '<!-- T372-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
fs = RawExt(IMAGE)
try:
    data = member(fs, 's_item.MYD')
finally:
    fs.f.close()
sct = SCT.read_bytes()
assert hashlib.sha256(sct).hexdigest() == '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323'
sct_rows = [line.split('\t') for line in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines()]
rows = {}
for item, offset in ((357,45487),(5917,338259)):
    r = row(data,offset,50,item)
    r['named_fields'] = dict(zip(archive['fields'],r['fields']))
    matches = [v for v in sct_rows if v and v[0] == str(item)]
    assert len(matches) == 1
    r['original_client_sct_columns'] = matches[0]
    rows[str(item)] = r

def record(item,count=1,option=0):
    return dict(slot=3,item=item,count=count,option=option,option_level=0,duration=0,synergy=0,synergy_level=0)

checks = []
for item,count,option in ((357,3,0),(5917,1,0),(5917,1,2)):
    r = record(item,count,option)
    op = InventoryMove('synthetic-move',3,79,r)
    after = {'79':dict(r,slot=79)}
    assert op.observe(after,3) is None
    assert op.observe(after,79) == 'confirmed'
    checks.append(f'whole-empty-move-{item}-count{count}-option{option}: dual-slot observation accepted')
    assert ordinary_stack(r,3) is False
    assert sale_profile(item) is None

drop = dict(id=9,kind=0,item=357,count=1,cell=[1,1],generation=1)
before = {'3':record(357,2)}
after = {'3':record(357,3)}
op = OrdinaryPickup('synthetic-pickup',drop,before,100,sequence=0)
assert op.observe_inventory(after,3,sequence=1) is None
assert op.observe_pickup(3,100,9,sequence=2) == 'confirmed'
checks.append('357 existing-stack pickup: count2->3 plus matching own87 accepted without stack-transfer profile')
op = OrdinaryPickup('synthetic-conflict',drop,before,100,sequence=0)
bad = copy.deepcopy(after); bad['3']['option'] = 1
assert op.observe_inventory(bad,3,sequence=1) == 'conflict'
checks.append('357 existing-stack attribute drift rejected')
op = OrdinaryPickup('synthetic-other',drop,before,100,sequence=0)
assert op.observe_pickup(3,101,9,sequence=1) == 'conflict'
checks.append('357 another-owner pickup rejected')

report = dict(task='T1797 cleanup supplement',synthetic=True,actual_game_server=False,
    original_rows=rows,checks=checks,
    existing_current_5917_configuration_found=False,
    candidate_activation='blocked: no current trusted item configuration evidence found; no production patch supplied',
    sources_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in (
        'gateway/inventory_ops.py','gateway/inventory_transfer_profiles.py','gateway/ordinary_pickup.py',
        'gateway/ordinary_pickup_session.py','gateway/shop_sale_price.py','gateway/shop_sale.py',
        'gateway/shop_sale_session.py','gateway/standalone.py','web/gameplay-ui.js','web/shop-sale-ui.js',
        'docs/tasks/T372-npc-sale-semantics.md','docs/tasks/T378-npc-sale-configuration.md')})
(OUT/'cleanup-probes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'passed':len(checks),'checks':checks,'production_changed':False},ensure_ascii=False))
