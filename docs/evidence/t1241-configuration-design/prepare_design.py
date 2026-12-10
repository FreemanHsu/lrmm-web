"""Offline fixed-query design from pinned reviewed original evidence; never SQL."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1241'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=['var/t1240/REVIEW.md','var/t1240/configuration-fields.json','var/t1240/evidence.json',
'docs/evidence/t1233-next1027-source/source-index.json','docs/evidence/t1233-next1027-source/REVIEW.md',
'docs/evidence/t1216-current1018-design/matcher_design.py','docs/evidence/t1216-current1018-design/REVIEW.md',
 'tools/check_equipment_configuration.py','tools/owned_console_query.py']
pins={p:sha(ROOT/p)for p in inputs}
c=json.loads((ROOT/inputs[1]).read_text());e=json.loads((ROOT/inputs[2]).read_text());s=json.loads((ROOT/inputs[3]).read_text())
original1027=s['item_row'];raw1027={k:int(v)for k,v in original1027['fields'].items()if k!='name'}
assert raw1027==c['item1027']['expected_numeric_fields'] and len(raw1027)==49 and original1027['effects']==[]
assert {k:int(e['item9003']['fields'][k])for k in c['item9003']['fields']}==c['item9003']['expected']
assert c['hero0']=={'type':0,'equip_able':e['checks']['hero_mask'],'hero_count':1}
# Read only literal constants from existing sources; do not import executable tools.
def literal(path,name):
 for n in ast.parse((ROOT/path).read_text()).body:
  if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id==name for t in n.targets):return ast.literal_eval(n.value)
 raise AssertionError(name)
f1027=tuple(raw1027);f9003=tuple(c['item9003']['fields']);fhero=('type','equip_able')
assert f1027==literal(inputs[5],'FIELDS')[:49]
assert f9003==literal('tools/check_equipment_configuration.py','ITEM_FIELDS')
assert fhero==literal('tools/check_equipment_configuration.py','HERO_FIELDS')
width=52;markers=(12410,12411,12412)
fields=(f1027+('item_count','effect1027_count'),f9003+('item_count',),fhero+('hero_count',))
expected=(tuple(raw1027[k]for k in f1027)+(1,0),tuple(c['item9003']['expected'][k]for k in f9003)+(1,),tuple(c['hero0'][k]for k in fhero)+(1,))
count1027='(SELECT COUNT(*) FROM (SELECT idx FROM S_Data.s_item WHERE idx=1027 LIMIT 2) bounded1027)'
count9003='(SELECT COUNT(*) FROM (SELECT idx FROM S_Data.s_item WHERE idx=9003 LIMIT 2) bounded9003)'
counthero='(SELECT COUNT(*) FROM (SELECT type FROM S_Data.s_hero WHERE type=0 LIMIT 2) boundedhero0)'
effects='(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData WHERE item_idx=1027)'
expressions=([f'COALESCE(i.`{k}`,-1)'for k in f1027]+[count1027,effects],
 [f'COALESCE(i.`{k}`,-1)'for k in f9003]+[count9003],
 [f'COALESCE(h.`{k}`,-1)'for k in fhero]+[counthero])
froms=('S_Data.s_item i WHERE i.idx=1027 ORDER BY i.idx','S_Data.s_item i WHERE i.idx=9003 ORDER BY i.idx','S_Data.s_hero h WHERE h.type=0 ORDER BY h.type')
branches=[];fixed=[];mapping={}
for marker,fs,values,expr,source in zip(markers,fields,expected,expressions,froms):
 padding=width-1-len(values);fixed.append((marker,*values,*([0]*padding)))
 mapping[str(marker)]=['marker',*fs,*[f'padding{n}'for n in range(1,padding+1)]]
 cols=[str(marker)+' AS marker']+[x+f' AS v{n:02d}'for n,x in enumerate(expr+['0']*padding,1)]
 branches.append('SELECT * FROM (SELECT '+','.join(cols)+' FROM '+source+' LIMIT 2) row'+str(marker))
query='SELECT * FROM ('+' UNION ALL '.join(branches)+') configuration_rows ORDER BY marker LIMIT 4;'
assert query.startswith('SELECT ')and len(query.encode())<12000 and not any(ch in query for ch in '\n\r\0')
assert all(len(v)==width for v in fixed)and len(set(markers))==3
OUT.joinpath('query.sql').write_text(query+'\n')
module='''"""T1241 fixed1027/9003/hero0 configuration candidate. No I/O or CLI.
Static expectations are original evidence, never actual current query results.
"""\n'''
for name,value in [('QUERY',query),('ALLOWED_QUERIES',(query,)),('WIDTH',width),('MARKERS',markers),('BRANCH_COLUMNS',mapping),('EXPECTED_ROWS',tuple(fixed))]:module+=name+' = '+repr(value)+'\n'
module+='''

def matches(rows):
    """Exactly three distinct marked full rows; rejects malformed/extra inputs."""
    if type(rows) is not list or len(rows) != len(MARKERS):
        return False
    found = set()
    for row in rows:
        if (type(row) is not list or len(row) != WIDTH
                or any(type(value) is not int or not 0 <= value <= 0xffffffff for value in row)):
            return False
        marker = row[0]
        if marker not in MARKERS or marker in found:
            return False
        if tuple(row) != EXPECTED_ROWS[MARKERS.index(marker)]:
            return False
        found.add(marker)
    return found == set(MARKERS)
'''
OUT.joinpath('matcher_design.py').write_text(module)
design=dict(design_only=True,query_executed=False,query=query,query_utf8_bytes=len(query.encode()),query_sha256=hashlib.sha256(query.encode()).hexdigest(),
 width=width,accepted_rows=3,maximum_result_rows=4,branch_columns=mapping,expected_original_rows=fixed,actual_rows=None,
 scope={'1027':'49 numeric fields + item uniqueness count (capped at2) + full effect count',
 '9003':'18 existing provider fields + item uniqueness count (capped at2)',
 'hero0':'type/equip_able + uniqueness count (capped at2)'},
 source={'item1027_row_sha256':hashlib.sha256(bytes.fromhex(original1027['hex'])).hexdigest(),
 'item9003_row_sha256':e['item9003']['row_sha256'],'hero_mask_source':'var/t1240/evidence.json checks.hero_mask / original provider'},
 limits=['No current database or loaded-memory claim.','No account, saved assets, extra identity or schema query.','Root owns transport/lease/source/offline/console verification.'])
OUT.joinpath('query-design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
assert pins=={p:sha(ROOT/p)for p in inputs}
OUT.joinpath('input-sha256.json').write_text(json.dumps(pins,indent=2)+'\n')
print(json.dumps({'design_only':True,'query_bytes':len(query.encode()),'query_sha256':design['query_sha256'],'rows':3,'width':width,'matcher_sha256':sha(OUT/'matcher_design.py')}))
