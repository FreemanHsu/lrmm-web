"""Opt-in fixed read-only pet save and monster-rate queries; no game operations."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
QUERIES=[
 'SELECT 101,id_idx,hero_order,position,hench_order,monster_type,serial FROM gamedata.u_hench_1 WHERE id_idx=1 AND hero_order=0 ORDER BY position,hench_order,serial;',
 'SELECT 102,type,start_base_level,core_rate FROM S_Data.s_monster WHERE type IN (372,373,374,419) ORDER BY type;',
 'SELECT 103,idx,mob_able,min_mob,max_mob,mob_peruser,min_level,max_level FROM S_Data.s_zone WHERE idx=112;']
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 p.add_argument('--audit-failed-offline',action='store_true',help='Inspect assets after a failed probe that ended offline; does not change its result')
 a=p.parse_args()
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state'))
 if state['phase']!='offline' or state['connected']:raise ValueError('Normal logout required before save inspection')
 source=json.loads(a.report.read_text())
 if not source.get('ended_offline') or not (source.get('status')=='passed' or a.audit_failed_offline and source.get('status')=='failed'):raise ValueError('Expected passed report or explicit failed-probe audit, always ending offline')
 r=run_console({**load_credentials(a.setup_doc),'query':' '.join(QUERIES)})
 pets=[row[1:] for row in r['tabular_rows'] if len(row)==7 and row[0]==101]
 monsters=[row[1:] for row in r['tabular_rows'] if len(row)==4 and row[0]==102]
 zones=[row[1:] for row in r['tabular_rows'] if len(row)==8 and row[0]==103]
 expected=next(s['pets'] for s in reversed(source['steps']) if s.get('pets'))
 wanted=sorted([1,0,p['storage'],p['slot'],p['resource']] for p in expected.values())
 match=sorted(row[:5] for row in pets)==wanted
 result={'read_only':True,'source_status':source.get('status'),'failed_probe_asset_audit':a.audit_failed_offline,'console_logged_out':r['console_logged_out'],'queries':QUERIES,'pet_columns':['id_idx','hero_order','position','hench_order','monster_type','serial_decimal_string'],
  'pet_rows':[row[:5]+[str(row[5])] for row in pets],'monster_columns':['type','start_base_level','core_rate'],'monster_rows':monsters,
  'zone_columns':['idx','mob_able','min_mob','max_mob','mob_peruser','min_level','max_level'],'zone_rows':zones,
  'matches_live_pet_slots_and_species':match,'live_report_sha256':hashlib.sha256(a.report.read_bytes()).hexdigest(),'probe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'read_only':True,'matches_live_pet_slots_and_species':match,'pets':len(pets),'monster_rows':monsters,'zone_rows':zones}))
 if not match or len(monsters)!=4 or len(zones)!=1:raise ValueError('Incomplete or differing save/configuration result; inspect sanitized output')
