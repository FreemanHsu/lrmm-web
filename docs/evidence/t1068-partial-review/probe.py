import sys,json,copy,hashlib,importlib.util,tempfile
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('r',ROOT/'var/t1060_root_runner.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.CHARACTER='arlen1707';r.SLOT=0;r.CHARACTER_PROFILE='slot0-pocket8'
original=json.loads((ROOT/'var/t1068-preparation01/report.json').read_text());tail=json.loads(Path('/private/tmp/t1068-preparation01-review/audit.json').read_text())['raw_replayed_last_pet_stats']
class Base:
 def save(self):pass
Owned=r.make_session(Base,None,None,None,None,{},dict(phase='preparation'))
results=[]
with tempfile.TemporaryDirectory(dir='/private/tmp/t1068-partial-review') as tmp:
 root=Path(tmp);folder=root/'var/t1068-preparation01';folder.mkdir(parents=True)
 def material(report=None):
  report=copy.deepcopy(original if report is None else report);(folder/'report.json').write_text(json.dumps(report));h=r.sha(folder/'report.json')
  audit=dict(status='root_partial_preparation_verified',report_sha256=h,raw_sha256=report['raw_sha256'],confirmed_active_slots=[0],unclassified_economic_changes=[],normal_close_verified=True,all_recalls_verified=False,vital_persistence_verified=False,raw_replayed_last_pet_stats=tail)
  (folder/'root-partial-audit.json').write_text(json.dumps(audit));return dict(report_path='var/t1068-preparation01/report.json',report_sha256=h,audit_path='var/t1068-preparation01/root-partial-audit.json',audit_sha256=r.sha(folder/'root-partial-audit.json'))
 def trial(name,mutate=lambda s:None,refchange=lambda ref:None,report=None):
  ref=material(report);refchange(ref);o=Owned.__new__(Owned);o.resume=ref;o.root_offline=copy.deepcopy(original['terminal_state']);o.context=None;o.report=dict(requests=[dict(path='/api/characters/select')])
  prior=next(x['state'] for x in original['steps'] if x['step']=='root_failed_current');fresh=copy.deepcopy(prior)
  fresh.update(epoch=746,entry_generation=19,bridge_ms=prior['bridge_ms']+10000,transport=dict(prior['transport'],last_close=copy.deepcopy(o.root_offline['transport']['last_close'])))
  o.selections=[dict(context=dict(epoch=746,retry=fresh['retry'],last_close=fresh['transport']['last_close']))];mutate(fresh)
  try:
   o.npc300_boundary('fresh',None,fresh);out=dict(case=name,accepted=True,tail_vitals=o.report['partial_preparation_entry_mapping']['raw_tail_cross_entry_vitals'])
  except Exception as e:out=dict(case=name,accepted=False,error=type(e).__name__,message=str(e))
  results.append(out)
 with patch.object(r,'ROOT',root):
  trial('correct_unchanged')
  trial('bad_report_sha',refchange=lambda q:q.update(report_sha256='0'*64))
  trial('bad_audit_sha',refchange=lambda q:q.update(audit_sha256='0'*64))
  bad=copy.deepcopy(original);next(x['state'] for x in bad['steps'] if x['step']=='root_failed_current')['world']['pet_operation']['status']='unconfirmed';trial('unconfirmed_material',report=bad)
  def repeat(s):s['world']['pets']['0:0']=copy.deepcopy(original['recall_preparation']['initial']['world']['pets']['0:0'])
  trial('source0_reappears',repeat)
  def rawchange(s):
   p=s['world']['pets']['1:0'];raw=bytearray.fromhex(p['record_hex']);raw[96]^=1;p['record_hex']=raw.hex();p['raw_hash']=hashlib.sha256(raw).hexdigest();p['origin'].update(record_hex=p['record_hex'],raw_hash=p['raw_hash'])
  trial('pocket0_opaque_time_change',rawchange)
  trial('gold_change',lambda s:s['world']['player'].update(gold=s['world']['player']['gold']+1))
  trial('inventory_count_change',lambda s:s['world']['inventory']['pocket']['18'].update(count=s['world']['inventory']['pocket']['18']['count']-1))
  trial('permitted_inventory_timer',lambda s:s['world']['inventory']['pocket']['0'].update(duration=s['world']['inventory']['pocket']['0']['duration']-1))
assert [q['case'] for q in results if q['accepted']]==['correct_unchanged','permitted_inventory_timer']
for result in (results[0],results[-1]):
 for key in ('0:1','0:2'):
  row=next(q for q in result['tail_vitals'] if q['actor']==key);assert row['before_tail'][1]==750 and row['fresh'][1]==731 and row['decreased'] is True
print(json.dumps(results,ensure_ascii=False,indent=2))
