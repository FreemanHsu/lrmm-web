"""T1203 local SQL/row-shape design only. No connector imports or SQL execution."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,re
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
COLUMNS=['owner_id','hero_order','hero_type','carried_gold','hero_count','selected_rows',
         'item877.rows','item877.total_count','socket_rows','socket_type','socket_num',
         'item_idx','count','opt','opt_level','duration','synergy','synergy_level','serial']
OWNER='j.id_idx=h.id_idx AND j.hero_order=h.hero_order'
PARTS=['h.id_idx','h.hero_order','h.hero_type','h.gold',
       '(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0)',
       '(SELECT COUNT(*) FROM gamedata.u_item j WHERE '+OWNER+' AND j.item_idx IN (201,876,877,8593))',
       '(SELECT COUNT(*) FROM gamedata.u_item j WHERE '+OWNER+' AND j.item_idx=877)',
       '(SELECT COALESCE(SUM(j.`count`),0) FROM gamedata.u_item j WHERE '+OWNER+' AND j.item_idx=877)',
       '(SELECT COUNT(*) FROM gamedata.u_item j WHERE '+OWNER+' AND j.socket_type=i.socket_type AND j.socket_num=i.socket_num)']
PARTS += ['COALESCE(i.`'+f+'`,-1)'for f in ('socket_type','socket_num','item_idx','count','opt','opt_level','duration','synergy','synergy_level','serial')]
QUERY=('SELECT '+','.join(PARTS)+' FROM gamedata.u_hero h JOIN gamedata.u_item i ON '
       'i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx IN (201,876,877,8593)'
       " WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707'"
       ' ORDER BY i.item_idx,i.socket_type,i.socket_num,i.serial LIMIT 5;')

def match_shape(rows,expected,new_slot,gold):
    # Synthetic design demonstration; real expectation requires audited actual files.
    if type(rows)is not list or len(rows)!=4:return False
    if any(type(row)is not list or len(row)!=19 or any(type(v)is not int for v in row)for row in rows):return False
    mapped={}
    for row in rows:
        if row[:9]!=[1,0,0,gold,1,4,0,0,1] or row[9]!=0 or not 0<=row[10]<80:return False
        key=(row[9],row[10])
        if key in mapped:return False
        mapped[key]=row[11:]
    if mapped.keys()!=expected.keys():return False
    for key,record in mapped.items():
        wanted=expected[key]
        if key==(0,new_slot):
            if record[:-1]!=wanted[:-1] or record[-1]<=0 or record[-1]==7717507879908483079:return False
        elif record!=wanted:return False
    return True

checks=[]
def check(name,truth):
    assert truth,name
    checks.append(name)
check('fixed19 numeric columns',len(COLUMNS)==len(PARTS)==19 and len(set(COLUMNS))==19)
check('one bounded read only exact SELECT',QUERY.startswith('SELECT ') and QUERY.count(';')==1 and QUERY.endswith('LIMIT 5;') and len(QUERY.encode())<=12000 and not re.search(r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|INTO|UNION|CALL|SET)\b',QUERY))
check('no account/auth/bank tables',set(re.findall(r'(?:FROM|JOIN) (gamedata\.\w+)',QUERY))=={'gamedata.u_hero','gamedata.u_item'})
# These are deliberately invented offline samples, not future transaction/serial facts.
for new_slot in (20,23,79):
    expected={(0,1):[8593,93,0,0,0,0,0,0],(0,15):[876,9,0,0,0,0,0,0],
              (0,19):[201,1,2,1,0,0,0,7717507879908483079],(0,new_slot):[201,1,4,1,0,0,0,None]}
    rows=[[1,0,0,4164079835,1,4,0,0,1,*key,*record[:-1],123456789 if record[-1]is None else record[-1]]for key,record in expected.items()]
    check('synthetic dynamic target slot '+str(new_slot),match_shape(list(reversed(rows)),expected,new_slot,4164079835))
    for label,mutate in (
        ('old serial',lambda q:q[2].__setitem__(18,7717507879908483080)),
        ('new serial zero',lambda q:q[3].__setitem__(18,0)),
        ('new serial aliases old',lambda q:q[3].__setitem__(18,7717507879908483079)),
        ('old option',lambda q:q[2].__setitem__(13,4)),
        ('target wrong socket',lambda q:q[3].__setitem__(10,0)),
        ('target nonpocket',lambda q:q[3].__setitem__(9,1)),
        ('socket collision',lambda q:q[3].__setitem__(8,2)),
        ('hidden extra row',lambda q:q[0].__setitem__(5,5)),
        ('877 zero-count tombstone',lambda q:q[0].__setitem__(6,1)),
        ('877 retained count',lambda q:q[0].__setitem__(7,1)),
        ('gold mismatch',lambda q:q[0].__setitem__(3,1)),
        ('float serial precision loss',lambda q:q[2].__setitem__(18,float(q[2][18]))),
        ('boolean row count',lambda q:q[0].__setitem__(8,True))):
        bad=deepcopy(rows);mutate(bad);check('reject '+label+' slot'+str(new_slot),not match_shape(bad,expected,new_slot,4164079835))
    check('reject missing selected row '+str(new_slot),not match_shape(rows[:-1],expected,new_slot,4164079835))
    check('reject duplicate selected row '+str(new_slot),not match_shape(rows+[rows[0]],expected,new_slot,4164079835))
(OUT/'selected877-query.sql').write_text(QUERY+'\n')
(OUT/'columns.json').write_text(json.dumps(COLUMNS,indent=2)+'\n')
(OUT/'checks.json').write_text(json.dumps(dict(kind='synthetic_local_design_not_actual_save',query_bytes=len(QUERY.encode()),query_sha256=hashlib.sha256(QUERY.encode()).hexdigest(),columns=19,expected_rows=4,max_rows=5,checks=checks),indent=2)+'\n')
print(json.dumps(dict(passed=len(checks),query_bytes=len(QUERY.encode()),columns=19,expected_rows=4,limit=5)))
