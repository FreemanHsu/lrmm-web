"""Actual860 read-only entry; explicitly synthetic return, real pure models."""
import copy,hashlib,importlib.util,json,struct,sys
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1419';sys.dont_write_bytecode=True
sys.path[:0]=[str(O),str(R/'tests/browser'),str(R/'gateway')]
import return_assets as a
spec=importlib.util.spec_from_file_location('t1419_existing_fixture',R/'tests/unit/test_dye807_assets.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
from return_scroll import ReturnScrollUse
report=json.loads((R/'var/t1400-dye808-actual01/report.json').read_text());rawpath=R/'var/t1400-dye808-actual01/packets.ndjson'
assert hashlib.sha256(rawpath.read_bytes()).hexdigest()==report['raw_sha256']
base=copy.deepcopy(next(q['state']for q in report['steps']if q['step']=='root_final808'))
rows=a.common.prefix(base,[json.loads(l)for l in rawpath.read_text().splitlines()if l])
assert a.fresh_proof(base,rows)['action']=='one_return'
assert base['world']['player']['gold']==7982624 and base['world']['player']['color']==22176
assert base['world']['inventory']['pocket']['1']['count']==98
# Build only synthetic business/entry using original fixture and real ReturnScrollUse.
out=copy.deepcopy(base);wire=copy.deepcopy(rows);item=copy.deepcopy(base['world']['inventory']['pocket']['1'])
out['world']['inventory']['pocket']['1']['count']-=1
out['packet_counts']['zone:send:132']=1
f.append(out,wire,b'\xb0');f.append(out,wire,b'\x85\x01\x01'+f.itemwire(out['world']['inventory']['pocket']['1']))
after,wire=f.new_entry(out,wire,gate=True)
after['world']['map']=after['map']='057'
for row in wire:
 if row['epoch']==after['epoch'] and row['data'].startswith('66'):
  b=bytearray.fromhex(row['data']);struct.pack_into('<H',b,21,57);row['data']=b.hex()
body=dict(epoch=base['epoch'],request_id='t1419-synthetic-return',source_slot=1,expected=item)
model=ReturnScrollUse(body['request_id'],base['epoch'],1,item,'1707120702','111',base['latest'][0]['cell'])
model.transition();model.observe_source(after['world']['inventory']['pocket']['1']);model.ready(after['epoch'],'057',after['world']['player']['cell'],after['world']['inventory']['pocket']['1'])
after['return_scroll_operation']=model.public()
proof=a.return_proof(base,after,body,wire)
assert proof['gold_before']==proof['gold_after']==7982624 and proof['source_after']['count']==97
with_heartbeat=copy.deepcopy(after);with_heartbeat['packet_counts']['zone:send:None']=base['packet_counts'].get('zone:send:None',0)+1
assert a.return_proof(base,with_heartbeat,body,wire)['writes']['heartbeat_after']==1
a.idle_proof(base,base,rows)
newfresh,newraw=f.new_entry(base,rows);assert a.prior_mapping(base,newfresh,newraw)['prior_epoch']==860
assert all(set(c['offsets'])<=set(range(96,100))for c in proof['pet_wire_changes'])
# Fresh057 zero-return: real synthetic completed entry with fresh reset counts,
# no additional business; full prior return remains independently sealed.
fresh057=copy.deepcopy(after);fresh057['packet_counts']={'zone:send:100':1,'zone:send:105':1}
assert a.fresh_proof(fresh057,wire)['action']=='already057'
def wrong_gp(s,rs):
 s['world']['player']['gold']-=1
 for row in rs:
  if row['epoch']==s['epoch'] and row['data'].startswith('66'):
   b=bytearray.fromhex(row['data']);struct.pack_into('<I',b,27,s['world']['player']['gold']);row['data']=b.hex()
def wrong8326(s,rs):
 s['world']['inventory']['pocket']['0']['duration']-=1
 for row in rs:
  if row['epoch']==s['epoch'] and row['data'].startswith('68'):row['data']=f.inventorywire(s['world']['inventory']).hex()
cases={
 '8326_raw_and_projection_changed':wrong8326,
 'GP_raw_and_projection_changed':wrong_gp,
 'non057':lambda s,rs:s['world'].update(map='003'),
 'unknown_send_key':lambda s,rs:s['packet_counts'].update({'zone:send:mystery':1}),
 'bool_send_count':lambda s,rs:s['packet_counts'].update({'zone:send:132':True}),
 'extra_write':lambda s,rs:s['packet_counts'].update({'zone:send:152':1}),
 'wrong85_counter':lambda s,rs:s['packet_counts'].update({'zone:receive:133':0}),
 'missing85':lambda s,rs:rs.__setitem__(slice(None),[r for r in rs if not r['data'].startswith('85')]),
 'duplicate85':lambda s,rs:rs.insert(next(i for i,r in enumerate(rs)if r['data'].startswith('85')),copy.deepcopy(next(r for r in rs if r['data'].startswith('85')))),
 'changed_pet':lambda s,rs:s['world']['pets']['1:0']['stats'].__setitem__(0,1),
 'changed_SP':lambda s,rs:s['world'].update(skill_points=7),
 'extra_skill7':lambda s,rs:s['world']['skills'].append(dict(skill=7,level=0,allocated_sp=0)),
 'prior_receipt':lambda s,rs:s['return_scroll_operation'].update(prior_session=True),
 'wrong_retry':lambda s,rs:s.update(retry=s['retry']+1),
}
for name,mutate in cases.items():
 s,rs=copy.deepcopy(after),copy.deepcopy(wire);mutate(s,rs)
 try:a.return_proof(base,s,body,rs)
 except (AssertionError,ValueError):pass
 else:raise AssertionError('Bad state accepted '+name)
# Failure with consumption is unconfirmed, never rollback/retry authorization.
failed=ReturnScrollUse('synthetic-consumed-unknown',base['epoch'],1,item,'1707120702','111',base['latest'][0]['cell'])
failed.observe_source(after['world']['inventory']['pocket']['1']);failed.finish('unconfirmed')
assert failed.public()['consumption_evidence']=='source85' and failed.status=='unconfirmed'
result={'status':'offline_passed','actual_entry_only':{'epoch':860,'report_sha256':hashlib.sha256((R/'var/t1400-dye808-actual01/report.json').read_bytes()).hexdigest(),'raw_sha256':report['raw_sha256']},'synthetic_return':{'source98_to97':True,'gold_unchanged':True,'real_model_confirmed':True,'six_raw_pets_only96_99_changes':True},'fresh057_zero_return':True,'bad_case_rejections':list(cases),'consumption_without_handoff':'actual pure model unconfirmed; no retry','no_game_SQL_network_UI':True}
(O/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
