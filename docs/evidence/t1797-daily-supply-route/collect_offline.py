"""T1797 fixed offline excerpts; no sockets, subprocesses, SQL, or cache writes."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from research_quest_entry import RawExt, IMAGE, member, row, PINS

fs = RawExt(IMAGE)
try:
    tables = {name: member(fs, name) for name in ('s_mobitem.MYD', 's_mobitem.frm', 's_mob.MYD', 's_item.MYD')}
finally:
    fs.f.close()
drop = row(tables['s_mobitem.MYD'], 4460, 33, 52)
v = list(map(int, drop['fields']))
assert drop['end_exclusive'] == 4544
drop['nonzero_slots'] = [dict(slot=i, item=v[3+i], percent_raw=v[13+i], count=v[23+i])
                         for i in range(10) if v[3+i]]
drop['base_money'], drop['bonus_money'] = v[1:3]
catalog = json.loads((ROOT / 'web/game-catalog.json').read_text())
report_path = ROOT / 'docs/evidence/t1790-unsent-moving-target/report.json.gz'
report = json.loads(gzip.decompress(report_path.read_bytes()))
s = report['fresh_read_boundaries'][0]['state']
skills = s['world']['skills']
learned = {(r['skill'], r['level']) for r in skills if r['level'] > 0}
selected = [p for p in s['self_effect_capabilities']['profiles'] if (p['skill'], p['level']) in learned]
result = {
    'task': 'T1797', 'scope': 'offline_only_waiting_root_review',
    'baseline': '1dc5f096bd1f3801ac7511a0d4fea96c19d4b023',
    'original_image': str(IMAGE), 'original_members_sha256': {n: PINS[n] for n in tables},
    'drop52': drop,
    'mob197_source_excerpt': {'offset': 20048, 'end_exclusive': 20182,
        'hex': tables['s_mob.MYD'][20048:20182].hex(),
        'sha256': hashlib.sha256(tables['s_mob.MYD'][20048:20182]).hexdigest(),
        'interpretation_source': 'docs/tasks/T611-leaf-collection-constraints.md'},
    'catalog_display_only': {i: catalog['items'].get(i) for i in ('9999','5917','357','3704','3705','4376')},
    'historical_t1790_only': {
        'source': str(report_path.relative_to(ROOT)),
        'skills': skills, 'matching_self_effect_profiles': selected,
        'inventory_id_counts': [{k:r[k] for k in ('slot','item','count')} for r in s['world']['inventory']['pocket'].values()],
        'warning': 'Historical hints only, never a new operation before-image or authorization.'},
    'limits': ['No live connection including localhost', 'No SQL or process operations',
               'Raw percentages are not converted to probabilities', '9999 semantics unresolved',
               '023 to 006 reverse route not found as an accepted live sample',
               'No new combat, purchase, use, pickup, sale, storage, or persistence validation']}
(OUT / 'offline-excerpts.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
sources = '''README.md
docs/CURRENT.md
docs/FEATURES.md
docs/CONTRACTS.md
docs/research/t924-next-playable-map.md
docs/evidence/t924-map006-config/root-review.json
docs/evidence/t927-map006-actual01/root-review.json
docs/evidence/t944-map014-actual01/root-review.json
docs/evidence/t560-root-verification.json
docs/tasks/T691-mp-consumable-live.md
docs/tasks/T690-ordinary-purchase-family.md
docs/research/pet-stat-consumables.md
docs/tasks/T747-pet-stat-acceptance.md
docs/evidence/t857-root-acceptance.json
docs/tasks/T832-stack-family.md
docs/tasks/T598-next-quest-loop.md
docs/tasks/T611-leaf-collection-constraints.md
docs/evidence/t627-root-verification-01.json
docs/evidence/t1790-unsent-moving-target/report.json.gz
gateway/ordinary_pickup.py
gateway/ordinary_pickup_session.py
gateway/pet_stat_consumables.py
gateway/pet_stat_session.py
gateway/consumable_profiles.py
gateway/shop_purchase_profile.py
gateway/shop_sale_price.py
gateway/standalone.py
gateway/inventory_transfer_profiles.py
gateway/inventory_transfer.py
gateway/storage_item_session.py
gateway/self_effect_profiles.py
gateway/skill_family_profiles.py
gateway/self_evasion_session.py
web/index.html
web/gameplay-ui.js
web/pet-stat-item-ui.js
web/shop-ui.js
web/storage-ui.js
web/self-evasion-ui.js
web/game-catalog.json
tests/browser/test_map113_live.py
tests/browser/test_map003_live.py
tools/research_quest_entry.py
tools/research_hp_item.py'''.splitlines()
manifest = {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources}
manifest['collect_offline.py'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
manifest['offline-excerpts.json'] = hashlib.sha256((OUT/'offline-excerpts.json').read_bytes()).hexdigest()
(OUT/'source-sha256.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(json.dumps({'task':'T1797','fixed_original_row_fields':len(v),'nonzero_drop_slots':drop['nonzero_slots'],
                  'historical_mp_candidates':selected,'hashed_inputs':len(sources)}, ensure_ascii=False))
