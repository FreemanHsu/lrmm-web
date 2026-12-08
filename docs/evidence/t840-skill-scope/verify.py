"""T840 bounded offline source/configuration replay. No transport or credentials."""
import hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import virtual_read,HASHES
from skill_family_profiles import original_profile,classify_configuration
from research_skill_family import verify
sha=lambda b:hashlib.sha256(b).hexdigest()
b=(ROOT/'var/research-sources/ZoneServer').read_bytes()
a=(ROOT/'var/research-sources/ZoneServer.asm').read_bytes()
assert sha(b)==HASHES['server'] and sha(a)==HASHES['server_asm']
archive=json.loads((ROOT/'docs/evidence/t692-skill-family.json').read_text())
for w in archive['code']:
 raw=bytes.fromhex(w['hex']);assert virtual_read(b,int(w['va'],16),len(raw))==raw
result={'baseline':'2e7300c80eed0de73be0a2ad933bb6d093cb984b','actual_game_server':False,'production_changed':False,'archive_verification':verify(),'source_sha256':{'server':sha(b),'server_asm':sha(a)},'windows':[]}
windows=[('formula_dispatch',0x804d280,0x804d854),('counter_shield_strength',0x804e200,0x804e243),('effect_multiply',0x804e380,0x804e3b1),('effect_constants',0x8127b8c,0x8127ba4),('effect_expiry_dispatch',0x807ab00,0x807ab67),('counter_guard_damage_alarm',0x80ad580,0x80ad73a),('monster_counter_trigger',0x80c25d8,0x80c261d),('monster_attack_shield',0x80c277d,0x80c2855)]
for name,start,end in windows:
 raw=virtual_read(b,start,end-start)
 lines=[]
 for line in a.decode().splitlines():
  m=re.match(r'\s*([0-9a-f]{7,8})(?::| )',line)
  if m and start<=int(m[1],16)<end:lines.append(line)
 result['windows'].append({'name':name,'va':hex(start),'end':hex(end),'hex':raw.hex(),'sha256':sha(raw),'assembly':lines})
result['float32_constants']={hex(x):struct.unpack('<f',virtual_read(b,x,4))[0] for x in (0x8127b8c,0x8127b9c,0x8127ba0)}
cpath=ROOT/'docs/evidence/t697-current-config-02.json';c=json.loads(cpath.read_text())
assert sha(cpath.read_bytes())=='802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb'
assert len(c['rows'])==24 and c['console_logged_out'] is True
comp=[]
for row in c['rows']:
 data=dict(zip(('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime'),row[:8]))
 prop=dict(zip(('skillIndex','targetRangeClass','positiveEffect','effectIndex','effectingStat'),row[8:13]))
 for i,key in enumerate(('targetClass','pkTargetClass')):
  size,*codes=row[13+9*i:22+9*i];assert size==8;prop[key]=bytes(codes).decode('ascii')
 p=classify_configuration(data,prop,data_count=row[-2],property_count=row[-1]);assert p
 comp.append({'skill':p.skill,'level':p.level,'profile':p.session_parameters(),'required_sp':p.required_sp})
assert len({(x['skill'],x['level']) for x in comp})==24
result['configuration']={'path':str(cpath.relative_to(ROOT)),'sha256':sha(cpath.read_bytes()),'observed_at_utc':c['observed_at_utc'],'all24_match':True,'selected':[x for x in comp if x['skill'] in (3,7) and x['level'] in (1,5)],'not_runtime_memory':True}
result['historical_preconditions']=[]
for rel in ('docs/evidence/t810-map114-actual03/report.json','docs/evidence/t828-option-upgrade-actual01/report.json'):
 p=ROOT/rel;d=json.loads(p.read_text());s=next(x['state'] for x in d['steps'] if isinstance(x.get('state',{}).get('world'),dict));w=s['world']
 result['historical_preconditions'].append({'path':rel,'sha256':sha(p.read_bytes()),'source_commit':d['source_commit'],'epoch':s['epoch'],'name':w['player']['name'],'mp':w['player']['stats'][11],'sp':w['skill_points'],'skills':w['skills'],'fresh_required':True})
paths=['gateway/self_effect_profiles.py','gateway/skill_family_profiles.py','gateway/skill_learning_profiles.py','gateway/self_evasion_session.py','gateway/self_evasion_intent.py','gateway/skill_effects.py','gateway/skill_cast.py','gateway/client.py','gateway/standalone.py','web/self-evasion-ui.js','web/self-evasion-presentation.js','docs/evidence/t692-skill-family.json','docs/evidence/t703-learning-config-01.json','docs/evidence/t441-skill-effects.json']
result['repository_sha256']={p:sha((ROOT/p).read_bytes()) for p in paths}
assert result['repository_sha256']['docs/evidence/t703-learning-config-01.json']=='f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2'
output=Path(__file__).resolve().parent/'archived-path-replay.json';output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'passed_offline_only','archive_code_windows':len(archive['code']),'additional_windows':len(windows),'config_rows':len(comp),'evidence_sha256':sha(output.read_bytes())}))
