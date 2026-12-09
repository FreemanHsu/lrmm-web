import sys,json,copy,tempfile,hashlib,importlib.util
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('r',ROOT/'var/t1060_root_runner.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.CHARACTER='arlen1707';r.SLOT=0;r.CHARACTER_PROFILE='slot0-pocket8'
read=lambda p:json.loads((ROOT/p).read_text());original=read('var/t1068-preparation01/report.json');oa=read('var/t1068-preparation01/root-partial-audit.json');loaded=read('var/t1068-preparation02/report.json')
class Base:
 def save(self):pass
Owned=r.make_session(Base,None,None,None,None,{},dict(phase='preparation'))
results=[]
with tempfile.TemporaryDirectory(dir='/private/tmp/t1068-preparation02-review') as directory:
 root=Path(directory)
 def write(report):
  folder=root/'var/t1068-preparation01';folder.mkdir(parents=True,exist_ok=True);(folder/'report.json').write_text(json.dumps(original));(folder/'root-partial-audit.json').write_text(json.dumps(oa))
  folder2=root/'var/t1068-preparation02';folder2.mkdir(parents=True,exist_ok=True);(folder2/'report.json').write_text(json.dumps(report))
  state=next(q['state'] for q in report['steps'] if q['step']=='root_failed_current')
  review=dict(status='root_zero_business_loading_verified',report_sha256=r.sha(folder2/'report.json'),raw_sha256=report['raw_sha256'],source_report_sha256=r.sha(folder/'report.json'),no_business=True,unclassified_economic_changes=[],normal_close_verified=True,vital_persistence_verified=False,raw_replayed_last_pet_stats={k:p['stats'] for k,p in state['world']['pets'].items()})
  audit=copy.deepcopy(oa);audit['report_sha256']=review['source_report_sha256'];(folder/'root-partial-audit.json').write_text(json.dumps(audit));(folder2/'root-audit.json').write_text(json.dumps(review))
  def ref(folder,auditname):return dict(report_path=str((folder/'report.json').relative_to(root)),report_sha256=r.sha(folder/'report.json'),audit_path=str((folder/auditname).relative_to(root)),audit_sha256=r.sha(folder/auditname))
  return dict(ref(folder,'root-partial-audit.json'),loading=ref(folder2,'root-audit.json'))
 def state(report):return next(q['state'] for q in report['steps'] if q['step']=='root_failed_current')
 def rawmut(s,offset):
  p=s['world']['pets']['1:0'];b=bytearray.fromhex(p['record_hex']);b[offset]^=1;p['record_hex']=b.hex();p['raw_hash']=hashlib.sha256(b).hexdigest();p['origin'].update(record_hex=p['record_hex'],raw_hash=p['raw_hash'])
 def case(name,change=lambda q:None,reference=lambda q:None,freshchange=None):
  report=copy.deepcopy(loaded);change(report);ref=write(report);reference(ref)
  try:
   s,audit=r.partial_preparation_baseline(ref,loaded['terminal_state'])
   assert s==state(report) and audit['raw_replayed_last_pet_stats']=={k:p['stats'] for k,p in s['world']['pets'].items()}
   if freshchange is not None:
    nextstate=copy.deepcopy(s);nextstate.update(epoch=748,entry_generation=s['entry_generation']+1,bridge_ms=s['bridge_ms']+10000,transport=dict(s['transport'],last_close=copy.deepcopy(loaded['terminal_state']['transport']['last_close'])))
    o=Owned.__new__(Owned);o.root_offline=loaded['terminal_state'];o.resume=ref;o.context=None;o.report=dict(requests=[dict(path='/api/characters/select')]);o.selections=[dict(context=dict(epoch=748,retry=0,last_close=nextstate['transport']['last_close']))];freshchange(nextstate)
    o.npc300_boundary('fresh',None,nextstate);assert o.report['partial_preparation_entry_mapping']['prior_epoch']==746
   result=dict(case=name,accepted=True)
  except Exception as e:result=dict(case=name,accepted=False,error=type(e).__name__,message=str(e))
  results.append(result)
 with patch.object(r,'ROOT',root):
  case('actual_01_to_02_wire96_exception')
  case('bad_loading_report_sha',reference=lambda q:q['loading'].update(report_sha256='0'*64))
  case('bad_loading_audit_sha',reference=lambda q:q['loading'].update(audit_sha256='0'*64))
  case('nonzero_business',lambda q:q['requests'].insert(2,dict(path='/api/pets/recall',body={})))
  case('nonadjacent_entry',lambda q:state(q).update(epoch=748))
  case('wrong_prior_close',lambda q:state(q)['transport'].update(last_close=dict(epoch=999,complete=True,roles=['login','manager','zone'])))
  case('nonadjacent_final_close',lambda q:q['terminal_state'].update(epoch=749))
  case('loading_record92_change',lambda q:rawmut(state(q),92))
  case('loading_address_change',lambda q:rawmut(state(q),1))
  case('next_fresh_wire96_exception',freshchange=lambda s:rawmut(s,96))
  case('next_fresh_record92_change',freshchange=lambda s:rawmut(s,92))
  case('next_fresh_address_change',freshchange=lambda s:rawmut(s,1))
assert [x['case'] for x in results if x['accepted']]==['actual_01_to_02_wire96_exception','next_fresh_wire96_exception']
print(json.dumps(results,indent=2))
