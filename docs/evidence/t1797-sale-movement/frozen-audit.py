"""Read frozen public motion/flags only; isolated adapter proof flags are explicit."""
from pathlib import Path
import base64
from copy import deepcopy
import hashlib
import json
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'gateway'))
from movement_guard import reported_near
from shop_sale_session import ShopSaleSession

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows = []
for name in ('shop-catalog03', 'hp-buy03', 'mp-buy03', 'purchase-refresh03', 'sale-stop03'):
    folder = ROOT / 'var/daily-loop' / name
    state = json.loads((folder / 'state.json').read_bytes())
    world = deepcopy(state['world']); motion = deepcopy(state['latest'][0])
    npc = next(e for e in world['entities'].values() if e.get('kind') == 5 and e.get('resource') == 90)
    flags = base64.b64decode(world['map_collision']['flags_b64'])
    b = SimpleNamespace(world=world, latest={0: motion}, motion_proof=True,
                        motion_attack_tainted=False, flags=flags, width=256, height=256)
    before = deepcopy((world, motion))
    try:
        ShopSaleSession._sale_entity(b, npc['key']); result = 'accepted'
    except ValueError as error:
        result = str(error)
    rows.append(dict(source=name, state_sha256=sha(folder/'state.json'), packets_sha256=sha(folder/'packets.ndjson'),
        packet_lines=len((folder/'packets.ndjson').read_bytes().splitlines()), epoch=state['epoch'],
        C=motion['cell'], T=motion['target'], motion_revision=motion.get('motion_revision'),
        position_valid=motion.get('position_valid'), npc_cell=npc['cell'],
        shared_reported_near=reported_near(motion,npc['cell'],16,flags,256,256), sale_entity=result,
        unchanged=(world,motion)==before, zone75_count=state['packet_counts'].get('zone:receive:117')))
print(json.dumps(dict(scope='offline public frozen geometry; internal proof=True and tainted=False are explicit isolated test inputs, not inferred live state',
    module_sha256=sha(ROOT/'gateway/shop_sale_session.py'), rows=rows),ensure_ascii=False,indent=2))
