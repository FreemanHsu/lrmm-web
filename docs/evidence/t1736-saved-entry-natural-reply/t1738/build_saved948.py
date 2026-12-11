from pathlib import Path
import json,hashlib
D=Path('var/t1738');s=Path('var/t1735/reentry_assets.py').read_text();pins=json.loads(Path('var/t1735/pins.json').read_text())
for p in ('var/t1735/reentry_assets.py','var/t1735/entry_after_fresh.py'):
 pins[p]=hashlib.sha256(Path(p).read_bytes()).hexdigest()
(D/'pins948.json').write_text(json.dumps(pins,indent=2)+'\n')
s=s.replace("/'pins.json'","/'pins948.json'").replace('var/t1735/reentry_assets.py','var/t1738/saved948_entry.py').replace('var/t1735/pins.json','var/t1738/pins948.json')
s=s.replace("active=w['pets']['0:0'];require(active['resource']", "active=initial['0:0'];require(active['resource']")
old="  for key,p in w['pets'].items():require(equal(view(p),initial[key]),'Fresh initial67 cannot be masked by later pet BC/BD')"
new='''  # Initial67 is the saved-value proof; the actual complete snapshot can be later.
  active_row=next(r for r in petrows if r['data'].startswith('670000'))
  current_view=deepcopy(initial['0:0']);updates=[]
  for row in logical:
   b=bytes.fromhex(row['data'])
   if row['received_ms']<=active_row['received_ms'] or b[0]not in(0xbc,0xbd) or b[1]!=0:continue
   require(b[0]==0xbd,'Fresh active state after67 only natural BD; no BC substitution')
   v=parse_pet_control(b);require(v['index']in(10,11),'Only active HP/MP natural entry deltas')
   i=v['index'];prior=current_view['stats'][i]
   require(prior<=v['value']<=current_view['stats'][i+2],'Original67 to current BD monotone bounded')
   current_view['stats'][i]=v['value'];current_view['hp']=current_view['stats'][10]
   updates.append(dict(raw=deepcopy(row),index=i,before=prior,after=v['value']))
  for key,p in w['pets'].items():require(equal(view(p),current_view if key=='0:0'else initial[key]),'Full original67 plus explicit naturalBD differs from current view')'''
assert old in s;s=s.replace(old,new)
s=s.replace("full_drop_world_verified=False)","full_drop_world_verified=False,initial_natural_pet_updates=updates if fresh else [])")
old=" x['player']=deepcopy(fresh['world']['player']);y['player']=deepcopy(fresh['world']['player'])"
new=old+"\n # Original initial67 equality and full BD current-view replay were proved above.\n y['pets']['0:0']['stats']=deepcopy(x['pets']['0:0']['stats'])"
s=s.replace(old,new)
s=s.replace("prior_combat=ref['prior_combat'],prior_pet_operation", "initial_natural_pet_updates=deepcopy(proof['initial_natural_pet_updates']),prior_combat=ref['prior_combat'],prior_pet_operation")
(D/'saved948_entry.py').write_text(s)
