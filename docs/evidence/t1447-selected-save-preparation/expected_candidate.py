"""T1447 pure candidate; no file IO, credential/transport or SQL execution.
Expected rows are a projection after external original-evidence acceptance,
not proof that future synthetic-shaped inputs actually occurred.
"""
QUERY = "SELECT 0,COALESCE(h.gold,-1),COALESCE(h.skill_point,-1),0,(SELECT COUNT(*) FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2) FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' UNION ALL SELECT 1,COALESCE(s.skillIndex,-1),COALESCE(s.skillLevel,-1),COALESCE(s.skillPoint,-1),(SELECT COUNT(*) FROM gamedata.u_HeroSkill d WHERE d.heroIndex=s.heroIndex AND d.heroSocketNum=s.heroSocketNum AND d.skillIndex=s.skillIndex) FROM gamedata.u_HeroSkill s WHERE s.heroIndex=1 AND s.heroSocketNum=2 AND EXISTS(SELECT 1 FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702') ORDER BY 1,2 LIMIT 34;"
QUERY_SHA256 = '32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3'

def expected_rows(report):
    if not (report.get('status')=='passed' and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and report.get('ended_offline') is True and report.get('normal_close_verified') is True
            and report.get('source_hashes_stable') is True and not report.get('errors')):raise ValueError('Completed actual owned learning required')
    terminal=report['terminal_state']
    if terminal['phase']!='offline' or terminal['connected'] or terminal['transport']['last_close']['complete'] is not True:raise ValueError('Normal close required')
    states=[x['state'] for x in report['steps'] if x['step']=='recovered']
    if len(states)!=1:raise ValueError('Exactly one recovered result required')
    w=states[0]['world'];p=w['player'];skills=w['skills']
    if p['name']!='1707120702' or p['type']!=0 or not w['skills_snapshot_complete']:raise ValueError('Owned complete skill state required')
    if len(skills)>31 or len({s['skill']for s in skills})!=len(skills):raise ValueError('Unique bounded skills required')
    rows=[[0,p['gold'],w['skill_points'],0,1]]+[[1,s['skill'],s['level'],s['allocated_sp'],1]for s in sorted(skills,key=lambda s:s['skill'])]
    if any(type(v)is not int or v<0 for row in rows for v in row):raise ValueError('Nonnegative exact integer state required')
    return rows

def valid_rows(rows):
    if type(rows)is not list or not 2<=len(rows)<=32:return False
    if any(type(r)is not list or len(r)!=5 or any(type(v)is not int for v in r)for r in rows):return False
    head=rows[0]
    if head[0]!=0 or not 0<=head[1]<=0xffffffff or not 0<=head[2]<=65535 or head[3:]!=[0,1]:return False
    previous=0
    for row in rows[1:]:
        if row[0]!=1 or not previous<row[1]<=31 or not 0<=row[2]<=9 or not 0<=row[3]<=65535 or row[4]!=1:return False
        previous=row[1]
    return True

TARGET_ROWS=[[0,7978624,3,0,1],[1,1,2,8,1],[1,2,1,3,1],[1,3,0,0,1],[1,4,0,0,1],[1,7,1,5,1],[1,8,0,0,1]]
POSTS=['/api/login','/api/characters/select','/api/resync','/api/logout']

def require(value,message):
    if not value:raise ValueError(message)

def _same(a,b):
    if type(a)is not type(b):return False
    if type(a)is dict:return a.keys()==b.keys()and all(_same(a[k],b[k])for k in a)
    if type(a)is list:return len(a)==len(b)and all(_same(x,y)for x,y in zip(a,b))
    return a==b

def _one(report,label):
    states=[r['state']for r in report['steps']if r['step']==label]
    require(len(states)==1,'Unique complete '+label+' required');return states[0]

def _projection(state):
    w=state['world'];p=w['player'];skills=w['skills']
    require(type(state['epoch'])is int and state['epoch']>0 and state['phase']=='online'
            and state['ready']is True and state['connected']is True and w['map']=='057'
            and p['name']=='1707120702'and type(p['type'])is int and p['type']==0
            and w['skills_snapshot_complete']is True,'Complete current owned057 skills required')
    rows=[[0,p['gold'],w['skill_points'],0,1]]+[[1,s['skill'],s['level'],s['allocated_sp'],1]for s in sorted(skills,key=lambda s:s['skill'])]
    require(valid_rows(rows)and _same(rows,TARGET_ROWS),'Exact GP/SP/all six completed skill rows required')
    return rows

def _prior(prior):
    require(prior.get('status')=='failed'and prior.get('actual_game_server')is True and prior.get('synthetic_events')is False
            and _same(prior.get('failure'),dict(type='AssertionError',message='Unknown/forbidden transaction or movement RX'))
            and not prior.get('errors') and all(prior.get(k)is True for k in ('normal_close_verified','ended_offline','source_hashes_stable')),
            'Original actual874 failed boundary must remain')
    last=_one(prior,'root_failed_current');_projection(last)
    require(last['epoch']==874 and prior['terminal_state']['epoch']==875,'Original actual874/875 predecessor required')
    requests=prior['requests']
    require([q['path']for q in requests]==['/api/login','/api/characters/select','/api/skills/allocate','/api/skill/self-effect','/api/logout']
            and all(type(q['http_status'])is int and q['http_status']==200 for q in requests),'Original one allocation/cast and no recovery')
    allocation=prior['root_allocation_receipt']['receipt'];cast=prior['root_cast_receipt']['receipt']
    require(all(_same(allocation.get(k),v)for k,v in dict(kind='allocate_skill_sp',status='confirmed',epoch=874,skill=7,points=5,
            expected=dict(level=0,allocated_sp=0,skill_points=8),observed=dict(skill_points=3,result=dict(status=0,success=[dict(skill=7,level=1,allocated_sp=5)],failure=[]))).items()),'Original confirmed allocation7/5SP required')
    require(all(_same(cast.get(k),v)for k,v in dict(kind='self_effect',status='confirmed',epoch=874,skill=7,level=1,target='self',
            expected=dict(mp=15,cost=10,effect=5),mp_observed=True,success_observed=True,effect_observed=True,raw_result=1).items()),'Original confirmed self7 three evidence required')
    for index,key in ((2,'root_allocation_receipt'),(3,'root_cast_receipt')):
        proof=prior[key]
        require(_same(proof['body'],requests[index]['body']) and proof['receipt']['request_id']==requests[index]['body']['request_id'],'Original dispatched request/receipt binding differs')
    return last

def expected_completed_seven(report,prior):
    """Future actual prerequisite shape only; raw/audit/archive/lease external.

    Root must freeze both actuals, independent audits, raw/archives and released
    lease before invoking its existing one-query transport. No input file is read.
    """
    last_prior=_prior(prior)
    require(type(report)is dict and not report.get('failure') and not report.get('raw_archive_error')
            and not report.get('source_audit_error'),'Failed or unarchived future report forbidden')
    rows=expected_rows(report)  # Verbatim original fixed five-column projection.
    require(all(report.get(k)is True for k in ('completed_reentry_verified','completed_recovery_verified','zero_business','completed_refresh_zero_POST')),
            'Future completed zero-business result required')
    fresh,recovered,last=(_one(report,n)for n in ('fresh_entry','recovered','completed_before_close'))
    require(all(_same(_projection(s),rows)for s in (fresh,recovered,last)),'Fresh/recovered/last selected projection differs')
    require(fresh['epoch']>prior['terminal_state']['epoch'] and recovered['epoch']>fresh['epoch'] and last['epoch']==recovered['epoch'],'Future fresh/recovery entry continuity required')
    mapping=report['completed_predecessor_mapping']
    require(_same(mapping,dict(prior_epoch=last_prior['epoch'],fresh_epoch=fresh['epoch'],full_assets=True,owner_exact=True,zero_business=True)),'Explicit accepted original874 fresh mapping required')
    req=report['requests'];require([q['path']for q in req]==POSTS and all(type(q['http_status'])is int and q['http_status']==200 for q in req),'Exactly four successful zero-business POSTs required')
    require(_same(req[0]['body'],dict(select_character=True))and _same(req[2]['body'],dict(epoch=fresh['epoch']))and _same(req[3]['body'],{}),'Exact login/recovery/logout envelope required')
    selection=req[1]['body']
    require(set(selection)=={'epoch','selection_id','slot','name'}and type(selection['epoch'])is int and selection['epoch']==fresh['epoch']
            and type(selection['selection_id'])is int and selection['selection_id']>0 and type(selection['slot'])is int and selection['slot']==2
            and selection['name']=='1707120702','Exact current slot2 selection required')
    terminal=report['terminal_state'];transport=terminal['transport']
    require(type(terminal['epoch'])is int and terminal['epoch']==last['epoch']+1 and terminal['phase']=='offline'
            and terminal['world']is None and terminal['connected']is False and terminal['ready']is False
            and terminal['pending']is None and _same(terminal['latest'],[]) and _same(transport['zone_connections'],0)
            and _same(transport['handoffs'],[]) and _same(transport['last_close'],dict(epoch=last['epoch'],complete=True,roles=['login','manager','zone'])),
            'Exact completed normal owned close required')
    require(valid_rows(rows)and _same(rows,TARGET_ROWS),'Exact six skills plus one GP/SP row required')
    return rows

def matching_rows(rows,expected):
    return valid_rows(expected)and _same(expected,TARGET_ROWS)and valid_rows(rows)and _same(rows,expected)
