"""T1424 pure preparation only. No IO, transport, actual evidence, or SQL execution.
expected_rows below is verbatim from the pinned existing tool.
"""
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

def require(condition,message):
    if not condition:raise ValueError(message)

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

def expected_seven(report):
    """Projection prerequisite, NOT raw/audit/release/source acceptance.

    Root must separately pin and verify actual report/raw, independent audit,
    released ownership, complete close, source archive and fresh offline state.
    Synthetic tests exercising this schema are never accepted actual evidence.
    """
    require(type(report)is dict and not report.get('failure'),'No failed actual accepted')
    rows=expected_rows(report)  # unchanged existing projection
    require(valid_rows(rows),'Exact bounded five-column projection required')
    def one(label):
        states=[q['state']for q in report['steps']if q['step']==label]
        require(len(states)==1,'Unique '+label+' required');return states[0]
    fresh,final=one('fresh_entry'),one('recovered')
    for state in (fresh,final):
        world=state['world'];player=world['player']
        require(type(state['epoch'])is int and state['epoch']>=0,'True integer epoch required')
        require(state['phase']=='online' and world['map']=='057','Completed057 state required')
        require(player['name']=='1707120702' and type(player['type'])is int and player['type']==0,'Owned type0 required')
        require(world['skills_snapshot_complete']is True,'Complete full skills required')
        candidate=[[0,player['gold'],world['skill_points'],0,1]]+[[1,s['skill'],s['level'],s['allocated_sp'],1]for s in sorted(world['skills'],key=lambda s:s['skill'])]
        require(valid_rows(candidate),'Full strict original skills required')
    terminal=report['terminal_state'];close=terminal['transport']['last_close']
    require(type(terminal['epoch'])is int and terminal['epoch']==final['epoch']+1 and final['epoch']>fresh['epoch'],'Recovery/close epoch mismatch')
    require(terminal['connected']is False and close==dict(epoch=final['epoch'],complete=True,roles=['login','manager','zone']) and type(close['epoch'])is int,'Full exact normal close required')
    fw,rw=fresh['world'],final['world']
    old=sorted(fw['skills'],key=lambda s:s['skill']);new=sorted(rw['skills'],key=lambda s:s['skill'])
    require({s['skill']for s in old}=={1,2,3,4,8},'Exactly reviewed five existing skills required')
    require(new==sorted(old+[dict(skill=7,level=0,allocated_sp=0)],key=lambda s:s['skill']),'Only new7 level0 zero allocation permitted')
    require(fw['player']['gold']>=4000 and rw['player']['gold']==fw['player']['gold']-4000 and rw['skill_points']==fw['skill_points'],'Exact4000GP/0SP result required')
    learned=[q for q in report['requests']if q['path']=='/api/skills/learn']
    require(len(learned)==1 and type(learned[0]['body']['skill'])is int and learned[0]['body']['skill']==7,'Unique single7 request required')
    require(len(rows)==7 and [1,7,0,0,1]in rows,'Observed six skills plus header required')
    return rows

def matching_rows(rows,expected):
    return valid_rows(expected) and valid_rows(rows) and rows==expected
