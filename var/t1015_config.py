"""T1015 single fixed read-only pet18/3 plus278race configuration query; root only."""
import sys,json,hashlib,subprocess,urllib.request,datetime
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tools'))
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
QUERY="SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(p.maxLevel,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t1111110' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t1111111' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=18 AND dc.level=d.level),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=18),COALESCE(HEX(p.name)='E981AEE894BDE69CAF',-1),COALESCE(p.upgradeType,-1),COALESCE(p.rquireUpdateType,-1),COALESCE(p.learningGold,-1),COALESCE(p.learningSP,-1),COALESCE((SELECT m.race FROM S_Data.s_monster m WHERE m.type=278 LIMIT 1),-1),(SELECT COUNT(*) FROM S_Data.s_monster m WHERE m.type=278) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=18 AND d.level=3 ORDER BY d.level LIMIT 3;"
EXPECTED=[18, 3, 16, 8, 0, 16, 6000, 5000, 18, 0, 1, 5, 0, 7, 8, 1, 8, 1, 1, 1, 1, 1, 0, 10, 0, 5, 1]

def state():
 s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state'))
 assert s['phase']=='offline' and s['epoch']==663 and not s['connected'] and s['world']is None and s['pending']is None and s['transport']['zone_connections']==0
 return dict(phase=s['phase'],epoch=s['epoch'],zone_connections=0)
def main():
 assert sys.argv[1:]==['--execute']
 out=ROOT/'var/t1015-pet18-config01.json';assert not out.exists()
 paths=('var/t1015_config.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','docs/research/t923-positive-pet-contract.md','docs/evidence/t923-positive-pet-contract/source.json')
 pins=lambda:{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in paths}
 before=state();r=dict(read_only=True,actual_game_server=False,query=QUERY,expected_original=[EXPECTED],complete=False,console_logged_out=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=pins(),observed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),before=before,limits=['Current DB configuration only, not runtime memory or fresh caster qualification.','No login, revival, summon, growth or skill use; source/target prerequisites remain mandatory.'])
 try:
  result=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),QUERY,allowed_queries=(QUERY,))
  rows=result.get('tabular_rows',[]);r.update(rows=rows,console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
  r['complete']=r['console_logged_out']is True and type(rows)is list and len(rows)==1 and type(rows[0])is list and all(type(v)is int for v in rows[0])and rows[0]==EXPECTED
 except Exception as error:r['error_type']=type(error).__name__
 r['after']=state();r['source_hashes_stable']=r['source_sha256']==pins();r['complete']=r['complete']and r['source_hashes_stable']and r['after']==before
 out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in('complete','console_logged_out','source_hashes_stable','error_type')}));return int(not r['complete'])
if __name__=='__main__':raise SystemExit(main())
