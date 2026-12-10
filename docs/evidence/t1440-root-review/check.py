"""T1440 static source + safe metadata only; never reads ownjournal body."""
from pathlib import Path
import ast,hashlib,json
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1440';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=R/'var/t1438_reanchor.py';s=p.read_text();tree=ast.parse(s)
fn=next(v for v in tree.body if isinstance(v,ast.FunctionDef)and v.name=='predecessor');body=ast.get_source_segment(s,fn)
meta_path=R/'var/t1438-metadata-preflight01.json';m=json.loads(meta_path.read_text())
expected=[{'epoch':866,'name':'arlen1707','map':'057'},{'epoch':868,'name':'1707120702','map':'111'},{'epoch':869,'name':'1707120702','map':'057'},{'epoch':871,'name':'1707120702','map':'057'},{'epoch':872,'name':'1707120702','map':'057'}]
checks={
 'metadata_full_snapshot_identities':m['complete_snapshot_identities']==expected,
 'metadata_bounded_trueint_offsets':type(m['offset'])is int and type(m['end'])is int and 0<=m['offset']<m['end']and 0<m['end']-m['offset']<=16*1024*1024,
 'metadata_exclusion_true':m['no_intervening_local_slot0_entry_observed']is True,
 'metadata_entry_epochs_match':[(q['epoch'],q['map'])for q in m['entries_and_names']if q['type']=='entry']==[(q['epoch'],q['map'])for q in expected],
 'metadata_sha_shape':type(m['sha256'])is str and len(m['sha256'])==64 and all(c in '0123456789abcdef'for c in m['sha256']),
 'source_pins_before_metadata':body.index("pins=read(PINS)")<body.index("metadata=read(ROOT/'var/t1438-metadata-preflight01.json')"),
 'source_interval_seek_read_hash':all(x in body for x in ("f.seek(metadata['offset'])","f.read(metadata['end']-metadata['offset'])","hashlib.sha256(data).hexdigest()==metadata['sha256']")),
 'source_tail_limit_and_complete_lines':all(x in body for x in ("tail=f.read(1024*1024+1)","len(tail)<=1024*1024","tail.endswith(b'\\n')")),
 'source_tail_no_entry_snapshot':"not any(json.loads(line).get('type')in('entry','snapshot')for line in tail.splitlines())"in body,
}
required_node=next(n.value for n in fn.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='required'for t in n.targets))
expected_required={'var/t1422-learning01/report.json','var/t1427/audit.json','var/t1428-selected-save01.json','var/t1428-selected-save01-lease.json','var/t1438-metadata-preflight01.json','var/t1422-lease01.json','var/t1411-resume_pets02-lease.json','var/t1411-native01/lease.json'}
checks['required_eight_pins_before_any_metadata_use']=ast.literal_eval(required_node)==expected_required and "required<=set(pins) and all(sha(ROOT/p)==h for p,h in pins.items())"in body and body.index('required<=set(pins)')<body.index("metadata=read(")
leases=['var/t1422-lease01.json','var/t1411-resume_pets02-lease.json','var/t1411-native01/lease.json']
lease_evidence={}
for name in leases:
 v=json.loads((R/name).read_text());checks['released_'+name]=v['status']=='released'and repr(name)in body
 lease_evidence[name]={'status':v['status'],'sha256':sha(R/name)}
assert all(checks.values())
required=['var/t1438-metadata-preflight01.json',*leases];pins_path=R/'var/t1438-pins.json'
pin_result={'exists':pins_path.exists(),'required_paths':required,'checked':False}
if pins_path.exists():
 pins=json.loads(pins_path.read_text());pin_result.update(checked=True,all_required_present_and_matching=all(name in pins and sha(R/name)==pins[name]for name in required),sha256=sha(pins_path));assert pin_result['all_required_present_and_matching']
result={'status':'limited_static_metadata_checks_passed','checks':checks,'wrapper_sha256':sha(p),'predecessor_source_lines':[fn.lineno,fn.end_lineno],'metadata_sha256':sha(meta_path),'interval_bytes':m['end']-m['offset'],'safe_snapshot_identities':expected,'leases':lease_evidence,'final_pins':pin_result,'journal_body_read':False,'journal_hash_recomputed':False,'wrapper_imported':False,'live_checks':False}
(O/'checks.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'checks':len(checks),'status':result['status'],'wrapper_sha256':result['wrapper_sha256'],'pins_exists':pin_result['exists']}))
