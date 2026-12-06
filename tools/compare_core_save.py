"""Compare read-only pet serial snapshots around one verified natural acquisition."""
import argparse,hashlib,json
from pathlib import Path
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--live',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 b,c,r=[json.loads(x.read_text()) for x in (a.before,a.after,a.live)]
 assert b['read_only'] and c['read_only'] and b['matches_live_pet_slots_and_species'] and c['matches_live_pet_slots_and_species']
 assert r['status']=='passed' and r['ended_offline']
 old={row[5]:row for row in b['pet_rows']};new={row[5]:row for row in c['pet_rows']}
 assert len(old)==len(b['pet_rows']) and len(new)==len(c['pet_rows'])
 assert all(new.get(k)==v for k,v in old.items()),'Existing pet identity/position changed'
 added=[v for k,v in new.items() if k not in old];assert len(added)==1
 key=r['new_pet_key'];pet=next(s['pets'][key] for s in reversed(r['steps']) if s.get('pets') and key in s['pets'])
 assert added[0][2:5]==[pet['storage'],pet['slot'],pet['resource']] and pet['storage']==1
 inv=[s['inventory'] for s in r['steps'] if s.get('inventory')]
 stable=lambda x:{k:{s:{f:v for f,v in item.items() if f!='duration'} for s,item in rows.items()} for k,rows in x.items()}
 assert all(stable(x)==stable(inv[0]) for x in inv),'Inventory changed during core acquisition'
 result={'status':'passed','existing_pet_serials_preserved':len(old),'added_pet_row':added[0],'new_pet_key':key,'inventory_quantities_and_slots_unchanged':True,'input_sha256':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (a.before,a.after,a.live)}}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','existing_pet_serials_preserved','new_pet_key','inventory_quantities_and_slots_unchanged')}))
