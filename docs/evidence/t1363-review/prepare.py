"""Local evidence-to-expectation preparation. Never imports execution tools."""
import ast,copy,hashlib,json
from pathlib import Path

def digest(raw):return hashlib.sha256(raw).hexdigest()
def pure_checker(source):
    tree=ast.parse(source)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='expected_rows']
    assert len(nodes)==1
    ns={};exec(compile(ast.Module(nodes,[]),'<pure existing expected_rows>','exec'),ns)
    return ns['expected_rows']
def bounded_skills(world):
    assert world['skills_snapshot_complete'] is True
    assert world['player']['name']=='1707120702' and type(world['player']['type']) is int and world['player']['type']==0
    gold,sp=world['player']['gold'],world['skill_points']
    assert type(gold) is int and 0<=gold<=0xffffffff and type(sp) is int and 0<=sp<=65535
    skills=world['skills'];assert type(skills) is list and len(skills)<=31
    for s in skills:
        assert type(s) is dict and set(s)=={'skill','level','allocated_sp'}
        assert all(type(s[k]) is int and lo<=s[k]<=hi for k,lo,hi in [('skill',1,31),('level',0,9),('allocated_sp',0,65535)])
    assert len({s['skill'] for s in skills})==len(skills)
    return sorted(skills,key=lambda s:s['skill'])
def verify(report,raw,audit,release,pins,checker):
    def state(label):
        found=[q['state'] for q in report['steps'] if q['step']==label];assert len(found)==1;return found[0]
    fresh,before,result,recovered=[state(k) for k in ('fresh_entry','before_learning_3','learning_result_3','recovered')]
    allskills=[bounded_skills(s['world']) for s in (fresh,before,result,recovered)]
    old=allskills[0];assert all(x['skill']!=3 for x in old)
    new={'skill':3,'level':0,'allocated_sp':0};assert allskills[1]==old and allskills[2]==allskills[3]==sorted(old+[new],key=lambda s:s['skill'])
    fg=fresh['world']['player']['gold'];sp=fresh['world']['skill_points']
    assert before['world']['player']['gold']==fg and result['world']['player']['gold']==recovered['world']['player']['gold']==fg-4000
    assert all(s['world']['skill_points']==sp for s in (before,result,recovered))
    assert fresh['epoch']==before['epoch']==result['epoch']==audit['fresh_epoch'] and recovered['epoch']==audit['recovered_epoch']==result['epoch']+1
    assert report['learning_targets']==[3]
    requests=[q for q in report['requests'] if q['path']=='/api/skills/learn'];assert len(requests)==1
    assert not any(q['path'] in ('/api/skills/allocate','/api/skills/cast') for q in report['requests'])
    record=report['counter_learning_receipt'];root_record=report['root_learning_receipt']
    assert all(record[k]==root_record[k] for k in ('body','after','receipt','raw'))
    assert {k:v for k,v in record['before'].items() if k!='bridge_ms'}=={k:v for k,v in root_record['before'].items() if k!='bridge_ms'}
    assert before['bridge_ms']<=root_record['before']['bridge_ms']<record['raw'][0]['received_ms']
    body=requests[0]['body'];assert record['body']==body and record['before']==before and record['after']==result
    receipt=record['receipt'];assert report['learning_receipts']==[receipt] and result['skill_learning']['operation']==receipt
    assert body['skill']==3 and body['epoch']==fresh['epoch'] and body['expected_resource']==267
    assert body['expected']==dict(gold=fg,skill_points=sp,skills=before['world']['skills'])
    assert receipt['kind']=='learn_skill' and receipt['status']=='confirmed' and receipt['skill']==3
    assert all(receipt[k]==body[k] for k in ('request_id','epoch','npc_key','revision','expected'))
    assert receipt['observed']==dict(gold=fg-4000,skill_points=sp,skill=new)
    assert record['raw']==[q for q in raw if q['epoch']==before['epoch'] and before['bridge_ms']<q['received_ms']<=result['bridge_ms']]
    packets=[bytes.fromhex(q['data']) for q in record['raw']]
    # Preserve the actual dual capture46, not a second response or generic dedup.
    assert len(packets)==5 and [p[0] for p in packets]==[0x46,0x46,0xbe,0x49,0xa7]
    assert packets[0]==packets[1]==b'\x46'+sp.to_bytes(2,'little') and record['raw'][0]['received_ms']==record['raw'][1]['received_ms']
    assert packets[2]==b'\xbe'+(fg-4000).to_bytes(4,'little')
    assert len(packets[3])==9 and packets[3][:5]==b'\x49\x03\x00\x00\x00'
    assert record['raw'][3]['redactions']==[dict(offset=5,length=4,reason='server_bytes_without_initialization_guarantee')]
    assert int.from_bytes(packets[4][1:3],'little')==int(body['npc_key'].split(':')[1])
    terminal=report['terminal_state'];assert terminal['phase']=='offline' and terminal['connected'] is False and terminal['world'] is None and terminal['ready'] is False
    assert terminal['epoch']==recovered['epoch']+1==audit['offline_epoch']==release['offline_epoch']
    assert terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']==dict(epoch=recovered['epoch'],complete=True,roles=['login','manager','zone'])
    for k in ('recovery_verified','protected_assets_verified','learning_cancel_zero_POST','counter_learning_reload_zero_POST'):
        assert report[k] is True
    assert audit['status']=='root_single3_actual_verified'
    for k in ('normal_close_verified','one_learning','hard_refresh_no_replay','recovery_no_replay','complete_six_pocket_assets','close_tail_empty'):assert audit[k] is True
    assert audit['gold_before']==fg and audit['gold_after']==fg-4000 and audit['sp_unchanged']==sp and audit['new_skill']==new
    assert release['status']=='released' and release['owner']=='root' and release['slot']==2 and release['character']=='1707120702' and release['normal_close_verified'] is True
    assert release['actual_learning_count']==1 and release['actual_gp_spent']==4000 and release['actual_sp_spent']==0
    assert audit['report_sha256']==release['report_sha256']==pins['var/t1360-learning01/report.json']
    assert report['raw_sha256']==audit['raw_sha256']==release['raw_sha256']==pins['var/t1360-learning01/packets.ndjson']
    assert release['root_audit_sha256']==pins['var/t1360-learning01/root-audit.json']
    rows=checker(report)
    assert rows==[[0,fg-4000,sp,0,1]]+[[1,s['skill'],s['level'],s['allocated_sp'],1] for s in allskills[3]]
    return rows,dict(fresh_epoch=fresh['epoch'],recovered_epoch=recovered['epoch'],offline_epoch=terminal['epoch'],gold_before=fg,gold_after=fg-4000,skill_points=sp,old_skills=old,new_skill=new,raw_receipt_rows=record['raw'])

def main():
    root=Path('/Users/jun/Repos/lrmm-web');out=root/'var/t1363'
    paths=['var/t1360-learning01/report.json','var/t1360-learning01/packets.ndjson','var/t1360-learning01/root-audit.json','var/t1360-lease01.json','tools/check_learning_result_save.py','var/t1359/query-proposal.sql']
    data={p:(root/p).read_bytes() for p in paths};pins={p:digest(v) for p,v in data.items()}
    r=json.loads(data[paths[0]]);raw=[json.loads(line) for line in data[paths[1]].splitlines()];a=json.loads(data[paths[2]]);lease=json.loads(data[paths[3]])
    expected,facts=verify(r,raw,a,lease,pins,pure_checker(data[paths[4]].decode()))
    query=data[paths[5]].decode().strip();assert digest(query.encode())=='32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3'
    matcher=(out/'matcher.py').read_text();ns={};exec(compile(ast.parse(matcher),'<pure fixed matcher>','exec'),ns)
    assert ns['matching_rows'](expected,expected)
    checks=['actual_projection_bounds_identity_full_old_skills','actual_unique_learning_and_receipt_raw_binding','actual_normal_close_audit_release_pins','pure_existing_expected_rows_exact','fixed_proposal_sha','matcher_accepts_actual_expected']
    for label,mutation in [('boolean',lambda q:q[0].__setitem__(1,True)),('duplicate',lambda q:q.append(q[-1][:])),('missing',lambda q:q.pop()),('old_skill_changed',lambda q:q[1].__setitem__(2,q[1][2]+1)),('gold_wrong',lambda q:q[0].__setitem__(1,q[0][1]+1)),('duplicate_count',lambda q:q[-1].__setitem__(4,2)),('new_skill_upgraded',lambda q:q[3].__setitem__(2,1)),('negative',lambda q:q[0].__setitem__(2,-1))]:
        changed=copy.deepcopy(expected);mutation(changed);assert not ns['matching_rows'](changed,expected);checks.append('reject_'+label)
    assert pins=={p:digest((root/p).read_bytes()) for p in paths};checks.append('evidence_unchanged')
    (out/'expected.json').write_text(json.dumps(expected,indent=2)+'\n');(out/'query.sql').write_text(query+'\n')
    metadata=dict(status='actual_expected_prepared_not_selected_save',selected_save_verified=False,independent_T1362_review='pending_not_claimed',source_pins=pins,expected_sha256=digest((out/'expected.json').read_bytes()),query_string_sha256=digest(query.encode()),columns={'0':['marker','gold','skill_points','reserved_zero','hero_count'],'1':['marker','skill','level','allocated_sp','same_skill_count']},expected_rows=len(expected),query_limit=34,maximum_legal_rows=32,facts=facts,checks=checks,limits=['No SQL, console, credential access or game action.','Pure projection and receipt references; not a substitute for T1362 full independent execution-source/assets audit.','Only selected GP/SP/full skills; not full database or crash durability.'])
    (out/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(status=metadata['status'],checks=len(checks),expected=expected,source_pins=pins),indent=2))
if __name__=='__main__':main()
