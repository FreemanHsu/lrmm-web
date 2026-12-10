"""Prepare fixed1018 SQL/matcher DESIGN artifacts only. No transport imports/IO."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
source=ROOT/'var/t1213/source-evidence.json';assert sha(source.read_bytes())=='b09ce0a9f8ca235f7ffb6a3005fe2d92a1d37f2b7decdcef8ea1890997e0125d'
s=json.loads(source.read_text());rows=[r for r in s['item_rows']if r['item']==1018];assert len(rows)==1
r=rows[0];fields=tuple(k for k in r['fields']if k!='name');assert len(fields)==49 and r['offset']==130935 and r['effects']==[]
assert all(type(r['fields'][f])is str and r['fields'][f].isascii()and r['fields'][f].isdecimal()for f in fields)
expected=tuple(int(r['fields'][f])for f in fields)+(1,0)
assert dict(zip(fields,expected))['restrict_type']==2
query=('SELECT '+','.join('COALESCE(i.`'+f+'`,-1)'for f in fields)+',(SELECT COUNT(*) FROM S_Data.s_item d WHERE d.idx=1018),(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=1018) FROM S_Data.s_item i WHERE i.idx=1018 ORDER BY i.idx LIMIT 2;')
assert len(query.encode())<12000 and not any(c in query for c in '\n\r\0')and query.count(';')==1
result_fields=fields+('item_count','effect1018_count')
(OUT/'query.sql').write_text(query+'\n')
matcher='''"""T1216 fixed pure matcher candidate, not an executable query tool.
Only explicit passed rows are inspected. No imports, credentials, IO, network or CLI.
"""\n'''+f'FIELDS = {result_fields!r}\nEXPECTED_ROW = {expected!r}\nQUERY = {query!r}\n'+'''\ndef matches(rows):
    return (type(rows) is list and len(rows) == 1
            and type(rows[0]) is list and len(rows[0]) == len(FIELDS)
            and all(type(value) is int for value in rows[0])
            and tuple(rows[0]) == EXPECTED_ROW)
'''
(OUT/'matcher_design.py').write_text(matcher)
prior=ROOT/'docs/evidence/t387-equipment-configuration-01.json';assert sha(prior.read_bytes())=='1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd'
p=json.loads(prior.read_text());old=next(v for v in p['configuration']['items']if v['idx']==9004);original9004=next(v['fields']for v in s['item_rows']if v['item']==9004)
assert p['status']=='configuration_observed'and p['read_only']is True and p['console_logged_out']is True
assert p['configuration']['matches_static_expectation']is True and p['configuration']['differences']==[]
assert p['source_sha256_start']==p['source_sha256_end']
assert all(int(original9004[k])==v for k,v in old.items())
sys.path.insert(0,str(ROOT/'gateway'));from equipment_profiles import profile,hero_mask,EVIDENCE_SHA256
provider=profile(9004);assert provider.pop('configuration_profile')=='t387-'+EVIDENCE_SHA256
assert provider==old and hero_mask(0)==p['configuration']['hero']['equip_able']
obj=dict(task='T1216',status='design_only_not_executed',material=1018,query=query,query_sha256=sha(query.encode()),query_bytes=len(query.encode()),sql_file_transport_rule='Read exact QUERY constant or strip only final LF from query.sql; no arbitrary SQL/user field arguments',fields=list(result_fields),expected_rows=[list(expected)],expected_by_field=dict(zip(result_fields,expected)),source=dict(path=str(source.relative_to(ROOT)),sha256=sha(source.read_bytes()),item_offset=r['offset'],item_raw_sha256=sha(bytes.fromhex(r['hex'])),item_fields=r['fields'],effect_count=0,table_sha256=s['table_sha256'],binary_source_sha256=s['source_sha256']),reuse9004=dict(path=str(prior.relative_to(ROOT)),sha256=sha(prior.read_bytes()),observed_start_utc=p['observed_start_utc'],observed_end_utc=p['observed_end_utc'],fields=old,hero=p['configuration']['hero'],provider_matches=True,source_hashes_stable=True,console_logged_out=True,current_requeried=False,runtime_loaded_verified=False,persistence_verified=False,scope='Existing ordinary equipment provider and source-level1018 target type/parts gate only; fresh full owned target still required'),limits=['No query was run','No account/save table or credentials read','No current1018 match claimed','No new9004 current/loaded-memory claim','No target setup, equip/unequip, C3, probability edit or retries'])
(OUT/'query-design.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print('PASS only1018 fixed',len(result_fields),'columns; expected[49:]=',expected[49:],'query_bytes=',len(query.encode()),'query_sha256=',sha(query.encode()))
print('PASS T387 exact18-field9004 provider/source and hero mask reuse, prior evidence only')
