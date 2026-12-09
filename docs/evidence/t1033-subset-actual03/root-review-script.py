from pathlib import Path
import json,hashlib,importlib.util
R=Path.cwd();p=R/'var/t1033_subset_live.py';spec=importlib.util.spec_from_file_location('t1033review03',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);d,g=m.helpers();o=R/'var/t1033-subset-actual03';r=m.read(o/'report.json');s={x['step']:x['state']for x in r['steps']};rows=[json.loads(v)for v in(o/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_subset_requires_root_review'and r['ended_offline']and r['normal_close_verified']and r['exact_close_verified']and not r['errors']and not r.get('cleanup_error')
assert [v['path']for v in r['requests']]==list(m.PATHS)and all(v['http_status']==200 for v in r['requests'])
assert all(m.sha(R/path)==h for path,h in r['source_sha256'].items())and m.sha(p)==r['script_sha256']and m.sha(o/'packets.ndjson')==r['raw_sha256']
for name,summon in [('summon',True),('recall',False)]:
 b=s['before_'+name];a=s[name+'_result'];request=next(v['body']for v in r['requests']if v['path']=='/api/pets/'+name);life=d.preparation_lifecycle(b,[v for v in rows if v['received_ms']<=b['bridge_ms']]);m.lifecycle(d,b,a,request,request['request_id'],life,[v for v in rows if b['bridge_ms']<v['received_ms']<=a['bridge_ms']],summon=summon);assert a['world']['pet_operation']['status']=='confirmed'
for name,state in s.items():
 if d.ready(state):m.scope(d,state,active='0:0'in state['world']['pets']);m.original_owner(d,state,rows)
m.compare(d,g,s['fresh_entry'],s['summon_result'],transfer=True,after_key='0:0');m.compare(d,g,s['summon_result'],s['saved_group5_refreshed'],before_key='0:0',after_key='0:0');m.compare(d,g,s['before_subset'],s['after_subset'],before_key='0:0',after_key='0:0');m.compare(d,g,s['before_recall'],s['recall_result'],transfer=True,before_key='0:0');m.compare(d,g,s['recall_result'],s['final_assets'],cross=True)
from protocol import decode_update
b,a=s['before_subset'],s['after_subset'];move=r['movement'];actors=move['body']['actors'];assert len(actors)==2 and[a['slot']for a in actors]==[0,1]
assert actors[1]['target']==[actors[0]['target'][0]-1,actors[0]['target'][1]]
assert move['local_completion']and move['unselected_motion_unchanged']and move['reply']['atomic']is False and move['reply']['written_slots']==[0,1]
assert d.writes(b)==dict(m.BASE_COUNTS,**{'zone:send:141':1})
assert next(v for v in b['latest']if v['slot']==0)['cell']==next(v for v in b['latest']if v['slot']==0)['target']
updates=[(q,decode_update(bytes.fromhex(q['data'])))for q in rows if q['epoch']==b['epoch']and b['bridge_ms']<q['received_ms']<=a['bridge_ms']];updates=[(q,v)for q,v in updates if v is not None]
assert len(updates)==2 and sorted(bytes.fromhex(q['data'])[0]for q,v in updates)==[0x75,0x76]
for actor in actors:
 matches=[(q,v)for q,v in updates if v['slot']==actor['slot']and v['target']==actor['target']];assert len(matches)==1
 before=next(v for v in b['latest']if v['slot']==actor['slot']);after=next(v for v in a['latest']if v['slot']==actor['slot']);assert actor['generation']==before['generation']==after['generation']and after['request_id']==move['reply']['request_id']and after['motion_revision']>(before.get('motion_revision',0)if actor['slot']==0 else before['motion_revision'])and after['target']==actor['target']and after['cell']==matches[0][1]['cell']
for name in('candidates','dispatch_candidate_check'):
 assert any(q['safe']and q['plan']['actors']==actors for q in r[name]['rows'])
assert d.writes(s['recall_result'])==dict(m.BASE_COUNTS,**{'zone:send:141':1,'zone:send:140':1,'zone:send:115':1,'zone:send:116':1})and d.writes(s['recovered'])==m.BASE_COUNTS
assert not any(bytes.fromhex(v['data'])[0]in(0x99,0x7b,0x7c)for v in rows)
assert m.original_owner(d,s['final_assets'],rows)['entry_cell']==actors[0]['target']==r['saved_owner_cell']
t=r['terminal_state'];e=s['final_assets']['epoch'];assert e==s['fresh_entry']['epoch']+1 and t['epoch']==e+1 and t['phase']=='offline'and t['world']is None and t['pending']is None and t['transport']['zone_connections']==0 and t['transport']['last_close']==dict(epoch=e,complete=True,roles=['login','manager','zone'])
review=dict(status='verified_first_subset_move_and_recall_recovery',report_sha256=m.sha(o/'report.json'),raw_sha256=m.sha(o/'packets.ndjson'),script_sha256=m.sha(p),source_commit=r['source_commit'],source_unchanged=True,epoch=s['fresh_entry']['epoch'],recovery_epoch=e,offline_epoch=t['epoch'],summon208_once=True,recall208_pocket1_once=True,subset_move_count=1,raw75_76_unique=True,original_lifecycle_replayed=True,complete_assets_vitals_equal=True,owner_saved_cell=actors[0]['target'],pet_original_target=actors[1]['target'],protected278_mp=49,gold=8004676,scroll8115=7,normal_close_verified=True,limits=['One owner plus pet0 subset only; no 3/4-member or group attack sample','Default group5 persistence only; not custom-template live validation','Recalled pocket save only; global active-pet vital rollback unresolved','No Windows comparison or random mechanism claim'])
(o/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');print('Root verified actual subset73/74→75/76, same generations/request, full assets/vitals, original recovery66 saved target and normal close')
