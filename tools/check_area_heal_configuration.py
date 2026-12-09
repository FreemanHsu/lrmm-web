"""Bounded read-only reviewed skill12/13 or owned-pet20 configuration."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
QUERY="SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(p.maxLevel,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t1111000' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t1111010' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=12 AND dc.level=d.level),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=12) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=12 AND d.level IN (1,2) ORDER BY d.level LIMIT 3;"
EXPECTED=[[12,1,70,8,4,15,0,6000,12,1,1,0,10,2,8,1,8,1,1,1],
          [12,2,100,8,4,45,0,5000,12,1,1,0,10,2,8,1,8,1,1,1]]

# Two explicit reviewed families only; no user-controlled SQL identifiers/values.
DAMAGE_QUERY=QUERY.replace('=12','=13').replace("'t1111000'","'t0000001'").replace("'t1111010'","'t0000111'")
DAMAGE_EXPECTED=[[13,1,70,8,4,15,0,6000,13,1,0,0,10,2,8,1,8,1,1,1],
                 [13,2,100,8,4,45,0,4500,13,1,0,0,10,2,8,1,8,1,1,1]]

# One additional fixed family. Extra columns pin the original pet qualification;
# no report/CLI value is interpolated into the SQL.
PET20_QUERY=QUERY.replace('=12','=20').replace("'t1111000'","'t0000001'").replace("'t1111010'","'t0001111'").replace('d.level IN (1,2)','d.level=2')
PET20_QUERY=PET20_QUERY.replace(' FROM S_Data.s_SkillData d JOIN',
 ",COALESCE(HEX(p.name)='E8999AE5BCB1E69CAF',-1),COALESCE(p.upgradeType,-1),COALESCE(p.rquireUpdateType,-1),COALESCE(p.learningGold,-1),COALESCE(p.learningSP,-1)"
 +",COALESCE((SELECT m.race FROM S_Data.s_monster m WHERE m.type=269 LIMIT 1),-1),(SELECT COUNT(*) FROM S_Data.s_monster m WHERE m.type=269)"
 +",COALESCE((SELECT m.race FROM S_Data.s_monster m WHERE m.type=208 LIMIT 1),-1),(SELECT COUNT(*) FROM S_Data.s_monster m WHERE m.type=208)"
 +' FROM S_Data.s_SkillData d JOIN')
PET20_EXPECTED=[[20,2,10,8,0,14,0,5000,20,0,0,6,10,7,8,1,8,1,1,1,1,1,0,10,0,1,1,1,1]]

# T908: two bounded current owned-pet negative-target families. No positive18.
PET_DEBUFF_QUERY=QUERY.replace('dc.skill_index=12','dc.skill_index=d.skill_index').replace('pc.skillIndex=12','pc.skillIndex=p.skillIndex').replace("'t1111000'","'t0000001'").replace("'t1111010'","'t0001111'").replace('d.skill_index=12 AND d.level IN (1,2)','d.skill_index IN (15,21) AND d.level=3').replace('ORDER BY d.level','ORDER BY d.skill_index')
PET_DEBUFF_QUERY=PET_DEBUFF_QUERY.replace(' FROM S_Data.s_SkillData d JOIN',
 ",COALESCE(HEX(p.name)=CASE p.skillIndex WHEN 15 THEN 'E6988FE8BFB7E69CAF' WHEN 21 THEN 'E5A4A7E59CB0E4B98BE58A9B' END,-1),COALESCE(p.upgradeType,-1),COALESCE(p.rquireUpdateType,-1),COALESCE(p.learningGold,-1),COALESCE(p.learningSP,-1)"
 +",COALESCE((SELECT m.race FROM S_Data.s_monster m WHERE m.type=CASE p.skillIndex WHEN 15 THEN 327 WHEN 21 THEN 341 END LIMIT 1),-1),(SELECT COUNT(*) FROM S_Data.s_monster m WHERE m.type=CASE p.skillIndex WHEN 15 THEN 327 WHEN 21 THEN 341 END)"
 +' FROM S_Data.s_SkillData d JOIN')
PET_DEBUFF_EXPECTED=[[15,3,16,8,0,16,3000,5000,15,0,0,4,0,7,8,1,8,1,1,1,1,1,0,10,0,7,1],
                     [21,3,16,8,0,16,0,5000,21,0,0,7,10,7,8,1,8,1,1,1,1,1,0,10,0,6,1]]

# T918 exact existing high-level active pets; the 15/7 cooldown differs from 3.
PET_ACTIVE_QUERY=PET_DEBUFF_QUERY.replace('d.level=3','d.level=7').replace('THEN 327','THEN 2035').replace('THEN 341','THEN 2034')
PET_ACTIVE_EXPECTED=[[15,7,50,8,0,24,5000,5500,15,0,0,4,0,7,8,1,8,1,1,1,1,1,0,10,0,7,1],
                     [21,7,50,8,0,24,0,5000,21,0,0,7,10,7,8,1,8,1,1,1,1,1,0,10,0,6,1]]

# T923 exact existing pocket543/Lv200: negative pet fireball, not positive18.
PET19_QUERY=QUERY.replace('=12','=19').replace("'t1111000'","'t0000001'").replace("'t1111010'","'t0001111'").replace('d.level IN (1,2)','d.level=7')
PET19_QUERY=PET19_QUERY.replace(' FROM S_Data.s_SkillData d JOIN',
 ",COALESCE(HEX(p.name)='E781ABE79083E69CAF',-1),COALESCE(p.upgradeType,-1),COALESCE(p.rquireUpdateType,-1),COALESCE(p.learningGold,-1),COALESCE(p.learningSP,-1)"
 +",COALESCE((SELECT m.race FROM S_Data.s_monster m WHERE m.type=543 LIMIT 1),-1),(SELECT COUNT(*) FROM S_Data.s_monster m WHERE m.type=543)"
 +' FROM S_Data.s_SkillData d JOIN')
PET19_EXPECTED=[[19,7,50,8,0,24,0,5000,19,0,0,0,10,7,8,1,8,1,1,1,1,1,0,10,0,0,1]]

def family_spec(family):
    if family=='pet19':return PET19_QUERY,PET19_EXPECTED,'docs/research/t923-positive-pet-contract.md'
    if family=='pet-active':return PET_ACTIVE_QUERY,PET_ACTIVE_EXPECTED,'docs/tasks/T918-current-active-pet-family.md'
    if family=='heal':return QUERY,EXPECTED,'docs/tasks/T859-area-heal-scope.md'
    if family=='damage':return DAMAGE_QUERY,DAMAGE_EXPECTED,'docs/tasks/T875-area-damage-scope.md'
    if family=='pet20':return PET20_QUERY,PET20_EXPECTED,'docs/tasks/T894-pet-skill-entry.md'
    if family=='pet-debuff':return PET_DEBUFF_QUERY,PET_DEBUFF_EXPECTED,'docs/research/t908-next-pet-mechanism.md'
    raise ValueError('Unsupported fixed skill family')

def classify(rows, family="heal"):
    _,expected,_=family_spec(family)
    return (type(rows) is list and len(rows)==len(expected) and all(type(r) is list and len(r)==len(expected[0])
            and all(type(v) is int for v in r) for r in rows) and rows==expected)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--family',choices=('heal','damage','pet20','pet-debuff','pet-active','pet19'),default='heal');p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
    if not out.is_relative_to(ROOT/'var')or out.exists():p.error('Fresh var output required')
    query,expected,task=family_spec(a.family)
    paths=('tools/check_area_heal_configuration.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py',task)
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r={'read_only':True,'actual_game_server':False,'family':a.family,'query':query,'expected_original':expected,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':hashes,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'complete':False,'console_logged_out':False,'limits':['Current DB observation, not runtime memory or a successful cast.','Area membership, relationship and recovery remain server-authoritative; no actual cast claim.']}
    try:
        result=run_fixed_query(load_credentials(a.setup_doc),query,allowed_queries=(query,))
        r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
        r['complete']=r['console_logged_out']is True and classify(r['rows'],a.family)
    except Exception as e:r['error_type']=type(e).__name__
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r['complete']=r['complete']and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
