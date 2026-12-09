from pathlib import Path
exec(compile(Path('/private/tmp/t1052-actual-review/analyze.py').read_text().split('summary=')[0],'read-only-analysis-definitions','exec'),globals())
timers={('pocket',x) for x in (940,1411,1412,1050,4225,1051)}|{('equipment',x) for x in (9315,9001,9485)}
classes=[];unclassified=[]
for label,s in [('result',result),('reload',reload),('pre_resync',pre),('recovered',recovered),('last',last)]:
 for d in asset_diffs[label]:
  parts=d['path'].strip('/').split('/');kind=None
  if d['path']=='/inventory/pocket/18/count' and (d['before'],d['after'])==(983,982):kind='one_consumed_source'
  elif parts[0]=='inventory' and parts[-1]=='duration':
   group,slot=parts[1:3];old=fresh['world']['inventory'][group][slot]
   assert (group,old['item']) in timers and 0<d['after']<=d['before'] and d['before']-d['after']<=(s['bridge_ms']-fresh['bridge_ms'])/1000+5;kind='previously_evidenced_inventory_timer'
  elif parts[:3]==['pets','0:0','equipment_durations']:
   old=fresh['world']['pets']['0:0'];now=s['world']['pets']['0:0'];raw=bytes.fromhex(now['record_hex']);slot=int(parts[3]);assert s['epoch']!=fresh['epoch'] and old['resource']==now['resource']==543 and old['equipment_slots']==now['equipment_slots']==3 and old['equipment_items']==now['equipment_items']==[3709]*3 and 0<d['after']<=d['before'] and d['before']-d['after']<=(s['bridge_ms']-fresh['bridge_ms'])/1000+5 and int.from_bytes(raw[104+slot*6:108+slot*6],'little')==d['after'];kind='T930_bounded_active543_three3709_timer_observation'
  elif parts[0]=='pets' and parts[1] in ('0:0','0:1','0:2') and parts[2]=='stats' and parts[3] in ('10','11'):kind='raw_replayed_vital_observation_not_save_proof'
  if kind:classes.append({'label':label,**d,'classification':kind})
  else:unclassified.append({'label':label,**d})
assert not unclassified and all(not x['unclassified_offsets'] for x in raw_diffs)
# Original authentication evidence stored in the report, no external journal read.
g={'require':lambda ok,msg:None if ok else (_ for _ in ()).throw(AssertionError(msg)),'deepcopy':deepcopy};auth=extract_fn('docs/evidence/t1033-subset-actual03/execution-script.py','auth_boundary',g)
proof=r['authentication_boundaries'][-1];again=auth(steps['login_gateway'],steps['login_roster'],[r['requests'][0]],proof['events']);assert again==proof
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/inventory/use-stat','/api/resync','/api/logout'] and all(q['http_status']==200 for q in r['requests'])
assert len(r['http_dispatch_windows'])==5 and all(x['requests_before']==i and x['requests_after']==i+1 for i,x in enumerate(r['http_dispatch_windows']))
assert result['world']['inventory_operation']==reload['world']['inventory_operation']==pre['world']['inventory_operation']
assert recovered['transport']['last_close']=={'epoch':732,'complete':True,'roles':['login','manager','zone']}
t=r['terminal_state'];assert t['epoch']==734 and t['retry']==1 and t['phase']=='offline' and not t['connected'] and not t['ready'] and t['world'] is None and t['latest']==[] and t['pending'] is None and t['transport']['zone_connections']==0 and t['transport']['handoffs']==[] and t['transport']['last_close']=={'epoch':733,'complete':True,'roles':['login','manager','zone']}
assert r['status']=='failed' and r['failure']=={'type':'AssertionError','message':'Non-vital opaque pet bytes changed'} and not r['errors'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
output={'classifications':classes,'unclassified_protected_assets':unclassified,'unclassified_pet_raw':[],'initial_auth_recomputed':True,'normal_close_independently_checked':True,'report_unchanged_sha256':hashlib.sha256(rp.read_bytes()).hexdigest(),'packets_unchanged_sha256':hashlib.sha256(pp.read_bytes()).hexdigest()};(OUT/'classification.json').write_text(json.dumps(output,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in output.items() if k!='classifications'},indent=2))
