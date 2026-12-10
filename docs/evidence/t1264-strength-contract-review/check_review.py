"""T1264 bounded original-source review. No transport, credentials or SQL execution."""
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'var/t1264'
sys.path[:0] = [str(ROOT / 'gateway'), str(ROOT / 'tools')]
from research_inventory import virtual_read
from enchant_profiles import enchant_capability, enchant_capabilities
from shop_purchase_profile import ordinary_purchase_profile

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

def read(relative):
    return json.loads((ROOT / relative).read_text())

source_path = 'docs/evidence/t1182-evasion-source/source-evidence.json'
check('fixed T1182 original evidence SHA', sha((ROOT / source_path).read_bytes()) ==
      '5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1')
s = read(source_path)
blobs = {}
for kind, source in s['sources'].items():
    blobs[kind] = Path(source['path']).read_bytes()
    check('original source ' + kind, sha(blobs[kind]) == source['sha256'])
for w in s['reused_t790_windows']:
    start, end = int(w['start'], 16), int(w['end_exclusive'], 16)
    raw = virtual_read(blobs[w['source']], start, end - start)
    check('original protocol window ' + w['start'],
          sha(raw) == w['bytes_sha256'] and raw.hex() == w['bytes_hex'])

rows = {row['item']: row for row in s['item_rows']}
f = rows[878]['fields']
nums = {k: int(v) for k, v in f.items() if k != 'name'}
check('878 complete 49 numeric fields', len(nums) == 49 and
      {k: v for k, v in nums.items() if v} == dict(idx=878, price=10000000,
       type=4, maxCnt=999, equip_type=1, ech_type0=3, ech_typenum0=1,
       ech_x0=3, restrict_type=326))
raw = bytes.fromhex(rows[878]['row_hex'])
decoded = []
pos = 0
while pos < len(raw):
    size = raw[pos]
    decoded.append(raw[pos + 1:pos + 1 + size].decode('gb18030'))
    pos += 1 + size
check('878 original raw record decodes all 50 fields', decoded == list(f.values()) and pos == len(raw))
check('878 actual source item offset', rows[878]['offset'] == 112139)
effect = s['effects']['878']
check('878 unique effect 3/1/3; fixed mask8 and level1', len(effect) == 1 and
      effect[0][0] == 36360 and effect[0][1][0:5:2] == ['878', '3', '3'] and
      effect[0][1][3] == '1' and nums['restrict_type'] & 64 and 1 << nums['ech_x0'] == 8)
check('878 only idx/name/effect differ from876',
      [k for k in f if f[k] != rows[876]['fields'][k]] == ['idx', 'name', 'ech_x0'])
for item in (201, 5910):
    r = rows[item]['fields']
    check(str(item) + ' target type1/parts within10', r['type'] == '1' and
          all(0 <= int(r['equip_part' + str(i)]) <= 10 for i in range(3)))
sales = [row for row in s['sale_rows'] if row['item'] == 878]
check('878 exact original sale57/77', [(r['offset'], r['npc'], r['kind'], r['buy_ratio'])
      for r in sales] == [(7840, 57, 2, 50), (11120, 77, 2, 50)])
for row in sales:
    check('sale raw row ' + str(row['offset']), struct.unpack('<BHBIH', bytes.fromhex(row['raw_hex'])) ==
          (255, row['npc'], 2, 878, 50))
g = read('docs/evidence/t1182-evasion-source/generation-and-catalog.json')
for w in g['windows']:
    start, end = int(w['start'], 16), int(w['end_exclusive'], 16)
    raw = virtual_read(blobs['server'], start, end - start)
    check('ordinary generation window ' + w['start'], sha(raw) == w['bytes_sha256'] and raw.hex() == w['raw_hex'])
historical = read('docs/evidence/t800-enchant-actual02/report.json')
check('T800 historical report exact SHA', sha((ROOT / 'docs/evidence/t800-enchant-actual02/report.json').read_bytes()) ==
      s['historical_catalog_matches']['sha256'])
for i in (4, 11):
    c = historical['steps'][i]['state']['shop_session']['catalog']
    check('T800 original captured catalog ' + str(i), c['resource'] == 57 and c['tax_ratio'] == 100 and
          c['items'][25] == dict(slot=25, kind=2, resource=878, base_price=5000000) and
          c == next(x['catalog'] for x in g['historical_catalogs'] if x['step_index'] == i))
check('current five profiles unchanged', [p['material_item'] for p in enchant_capabilities()['profiles']] == [875, 311, 319, 876, 877])
try:
    enchant_capability(878)
except ValueError:
    check('878 currently not enabled for enchant', True)
else:
    raise AssertionError('878 unexpectedly enabled')
check('878 currently no ordinary purchase provider', ordinary_purchase_profile(878) is None)

current_path = 'docs/evidence/t1191-current877-01/t1191-current877-01.json'
q = read(current_path)
check('T1191 report exact SHA', sha((ROOT / current_path).read_bytes()) ==
      '6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989')
check('T1191 only proves877 configuration', q['complete'] is True and q['console_logged_out'] is True and
      len(q['rows']) == 3 and all(len(row) == 54 and all(type(v) is int for v in row) for row in q['rows']) and
      {row[0]: row for row in q['rows']} == {row[0]: row for row in q['expected_original']} and
      {row[0] for row in q['rows']} == {201, 877, 5910})
fields = q['fields'][:49]
check('all proposed current rows use identical original field order',
      all([k for k in rows[item]['fields'] if k != 'name'] == fields for item in (201, 878, 5910)))
expected = [[int(rows[item]['fields'][key]) for key in fields] + [1, 1, 3, 1, 3]
            for item in (201, 878, 5910)]
query = q['query'].replace('e.item_idx=877', 'e.item_idx=878').replace('IN (201,877,5910)', 'IN (201,878,5910)')
check('fixed query is one bounded config SELECT, not executed', query.startswith('SELECT ') and query.endswith('LIMIT 4;') and
      query.count(';') == 1 and '877' not in query and len(expected) == 3 and all(len(row) == 54 for row in expected))
proposal = dict(status='original_expected_only_NOT_current_query_result', query=query,
                fields=fields + ['item_count', 'effect878_count', 'effect878_type', 'effect878_sub_type', 'effect878_value'],
                expected_original=expected, original_item_offset=112139, original_effect_offset=36360,
                capability=dict(profile_id='refined-strength-stone-878-v1', material_item=878,
                target_items=[201, 5910], quantity=1, option=8, option_level=1, random=False))
(OUT / 'fixed-query-proposal.json').write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + '\n')
(OUT / 'finite-checks.json').write_text(json.dumps(dict(status='passed', scope='offline_original_and_current_code_only',
      count=len(checks), checks=checks, no_current878_query=True), ensure_ascii=False, indent=2) + '\n')
print(f'{len(checks)} bounded checks passed. Original878 fixed8/1; current878 configuration still unverified. No live/SQL actions.')
