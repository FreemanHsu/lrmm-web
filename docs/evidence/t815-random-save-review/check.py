"""Offline only: never invoke main/offline/credentials/transport."""
import copy, hashlib, json, re, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'))
import check_enchant_result_save as m
root=m.ROOT
random_path=root/'var/t811-random-enchant-actual01/report.json'
fixed_path=root/'var/t800-enchant-actual02/report.json'
r=json.loads(random_path.read_bytes());fixed=json.loads(fixed_path.read_bytes())
expected=m.random_expectation(r);old=m.expectation(fixed)
assert old==[1,2,0,783712,1,1,4196989900,1,201,1,1,1,0,0,0,None,0,0]
assert len(expected)==len(m.RANDOM_COLUMNS)==75
assert expected[:8]==[1,2,0,771212,1,1,4196989900,1] and expected[-4:]==[1,1,5,5]
assert m.RANDOM_SERIAL_COLUMNS==[16,34,43,52,61]
for query,n in ((m.QUERY,18),(m.RANDOM_QUERY,75)):
 assert query.startswith('SELECT ') and query.count(';')==1 and query.endswith(';') and len(query.encode())<=12000
 assert not re.search(r'\b(UPDATE|INSERT|DELETE|REPLACE|DROP|ALTER|CREATE|CALL|INTO|UNION)\b',query,re.I)
 assert "WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;" in query
 depth=0;cols=1
 for i,c in enumerate(query):
  if c=='(':depth+=1
  elif c==')':depth-=1
  elif c==',' and depth==0:cols+=1
  elif query[i:].startswith(' FROM ') and depth==0:break
 assert cols==n
# Fake integers exist only in this pure matcher unit check, never in SQL evidence.
row=[1 if x is None else x for x in expected]
assert m.matching_rows([row],expected,m.RANDOM_SERIAL_COLUMNS)
for column in (3,6,16,25,61,62,73):
 bad=row[:];bad[column]=0 if row[column]!=0 else 1
 assert not m.matching_rows([bad],expected,m.RANDOM_SERIAL_COLUMNS)
assert not m.matching_rows([row,row],expected,m.RANDOM_SERIAL_COLUMNS)
assert not m.matching_rows([row[:-1]],expected,m.RANDOM_SERIAL_COLUMNS)
rejected=[]
for name,mutate in (
 ('incomplete',lambda x:x.update(status='failed')),
 ('material_delta',lambda x:x['random_attempts'][4]['material_after'].update(count=2)),
 ('receipt_unconfirmed',lambda x:x['receipts']['random_5_result'].update(status='pending')),
 ('gold_disagreement',lambda x:next(s for s in x['steps']if s['step']=='final_assets')['state']['world']['player'].update(gold=771213)),
 ('destroyed_slot_returns',lambda x:next(s for s in x['steps']if s['step']=='final_assets')['state']['world']['inventory']['pocket'].update({'18':x['random_attempts'][4]['target_before']})),
 ('wrong_owner',lambda x:x['initial_assets']['player'].update(name='another')),
 ('offline_missing',lambda x:x['terminal_state'].update(phase='world')),
):
 altered=copy.deepcopy(r);mutate(altered)
 try:m.random_expectation(altered)
 except (ValueError,KeyError,TypeError):rejected.append(name)
 else:raise AssertionError(name+' accepted')
result=dict(offline_only=True,executed_query=False,actual_report_sha256=hashlib.sha256(random_path.read_bytes()).hexdigest(),fixed_report_sha256=hashlib.sha256(fixed_path.read_bytes()).hexdigest(),tool_sha256=hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest(),fixed875_expected=old,random311_expected=expected,columns=m.RANDOM_COLUMNS,serial_columns=m.RANDOM_SERIAL_COLUMNS,query_bytes=len(m.RANDOM_QUERY.encode()),query_sha256=hashlib.sha256(m.RANDOM_QUERY.encode()).hexdigest(),rejected_corrupt_reports=rejected,passed=True)
(root/'docs/evidence/t815-random-save-review/offline-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(root/'docs/evidence/t815-random-save-review/query.sql').write_text(m.RANDOM_QUERY+'\n')
print(json.dumps({k:result[k]for k in ('offline_only','executed_query','query_bytes','rejected_corrupt_reports','passed')}))
