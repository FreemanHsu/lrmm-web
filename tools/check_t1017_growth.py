"""Archive-only T1017 checks; never imports or invokes a live driver."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry
from player_growth import player_growth_notice
sha=lambda b:hashlib.sha256(b).hexdigest()
s=json.loads((ROOT/'docs/evidence/t1017-growth/source.json').read_text())
# The T1017 manifest pins the driver and gateway versions at delivery.
delivery = '42649cc057c8bc8e7f796463ff9702f1fbd7f86d'
for name, pin in s['archive_pins'].items():
    if name.startswith('docs/'):
        data = (ROOT / name).read_bytes()
    else:
        data = subprocess.check_output(['git', 'show', f'{delivery}:{name}'], cwd=ROOT)
    assert sha(data) == pin, name
for w in s['windows']:
 b=bytes.fromhex(w['hex']);assert len(b)==int(w['end_exclusive'],16)-int(w['start'],16) and sha(b)==w['sha256']
rows=s['table']['rows'];values={r['Lv']:int(r['LvUpExp'])for r in rows}
assert list(values)==list(range(14,31)) and list(values.values())==sorted(values.values())
for r in rows:
 b=bytes.fromhex(r['hex']);assert len(b)==11 and b[0]==255 and struct.unpack('<HQ',b[1:])==(r['Lv'],int(r['LvUpExp'])) and r['offset']==(r['Lv']-1)*11
p=s['historical_t944_final'];assert (p['epoch'],p['map'],p['active_count'])==(562,'023',0)
assert (p['player']['name'],p['player']['level'],p['player']['cell'])==('1707120702',15,[166,39])
assert (int(p['player']['base_experience']),int(p['player']['next_experience']))==(values[14],values[15])
assert (p['pets']['1:5']['resource'],p['pets']['1:5']['level'],p['pets']['1:5']['variant'])==(278,35,1)
assert values[19]-23100==42036 and values[29]-23100==495426 and values[15]-23100==469
locale=json.loads((ROOT/'docs/evidence/t356-summon-locale-01.json').read_text())
assert locale['loaded_global_verified'] is False and [r['locale_mode']for r in locale['observations']]==['korea','korea']
for w in json.loads((ROOT/'docs/evidence/t912-pet21-prerequisite-failure/summon-level-source.json').read_text())['windows']:
 assert sha(bytes.fromhex(w['code_hex']))==w['sha256']
initial=None;current=None;levels=[]
for line in (ROOT/'docs/evidence/t618-pet-leaf-actual01/transition-packets.ndjson').read_text().splitlines():
 q=json.loads(line);b=bytes.fromhex(q['data'])
 if b[0]==0x66:
  assert initial is None;initial=map_entry(b,0)['player'];current=dict(initial)
 elif b[0] in (0xb6,0xb8) and b[1]==3:
  u=player_growth_notice(b);current.update(u)
  if b[0]==0xb8:levels.append(u['level'])
assert initial['experience']=='4300' and current['experience']=='9500' and levels==[11,12,13]
result=dict(status='PASS',offline_only=True,archive_pins=len(s['archive_pins']),source_windows=len(s['windows']),threshold_rows=len(rows),historical_t618_owner_xp_delta=5200,historical_t618_b8_levels=levels,current_queries_executed=0,current_game_actions=0,limits=['Original thresholds are not current loaded table proof','T356 disk korea is historical, not loaded global','Historical XP is not a current per-kill guarantee'])
print(json.dumps(result,ensure_ascii=False,indent=2))
