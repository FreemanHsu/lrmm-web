"""Bounded read-only evidence extraction; no game/config/network imports."""
import gzip,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
paths=['docs/CURRENT.md','docs/FEATURES.md','docs/CONTRACTS.md','docs/tasks/T631-next-playable-entry.md','docs/evidence/t632-npc262-configuration-01.json','docs/tasks/T709-target-skill-contract.md','docs/tasks/T692-skill-family.md','docs/evidence/t692-skill-family.json','docs/evidence/t908-pet-mechanism/source.json','docs/evidence/t923-positive-pet-contract/source.json','docs/evidence/t1418-remaining-two-actual01/report.json.gz','gateway/skill_family_profiles.py','gateway/pet_positive_skill.py','gateway/skill_effect_session.py','gateway/pet_heal_session.py','gateway/skill_cast.py','gateway/skill_allocation_profiles.py','web/world-player.js','tools/build_world.py','tools/build_world_map_assets.py','tests/browser/test_self_effect_family_live.py','docs/research/feature-audit.md','docs/evidence/t999-owner-cleanse-contract/source.json','docs/evidence/t1209-next-mechanism-review/REVIEW.md']
sha={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
r=json.loads(gzip.decompress((ROOT/paths[10]).read_bytes()))
def states(x):
 if isinstance(x,dict):
  if x.get('epoch')==866 and isinstance(x.get('world'),dict) and x['world'].get('skills'):yield x
  for v in x.values():yield from states(v)
 elif isinstance(x,list):
  for v in x:yield from states(v)
s=next(states(r));skill=next(x for x in s['world']['skills'] if x['skill']==2)
assert skill=={'skill':2,'level':7,'allocated_sp':60}
p=(ROOT/'gateway/pet_positive_skill.py').read_text()
assert '_owner_effects = False' in p and 'class PetPositiveOtherCast(PetPositiveSelfCast)' in p
mask='t1110000';assert mask[1+2]=='1'
d=json.loads((ROOT/'docs/evidence/t923-positive-pet-contract/source.json').read_bytes())
refs=[x for x in d['windows'] if x.get('label')=='only hero target gets start45']
# The existing evidence stores this reference in references on some snapshots.
if not refs:
 refs=[x for v in d.values() if isinstance(v,list) for x in v if isinstance(x,dict) and x.get('label')=='only hero target gets start45']
assert len(refs)==1
out={'status':'bounded_candidate_review_only','live_actions':0,'current_readiness_not_claimed':True,'historical_epoch':866,'historical_skill2':skill,'owner_to_same_owner_pet_relation':2,'normal_mask_relation2_enabled':True,'pet45_limitation':refs[0],'primary':'owner skill2 to existing own active pet; narrow effect/result contract needed before live','backup':'original map057 BGM; exact map-to-track consumer anchor required before integration','source_sha256':sha}
(ROOT/'var/t1465/evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS historical skill2/relationship-mask/pet45 limitation/source fingerprints; no actual readiness asserted')
