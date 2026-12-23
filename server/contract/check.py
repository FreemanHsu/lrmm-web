"""离线检查契约示例与顺序反例，没有网络或数据库。"""
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def transition(s,e):
    if e['epoch']!=s['epoch'] or e['id']<=s['last_event_id']:return 'ignore'
    if e['id']!=s['last_event_id']+1 or e['version']!=s['version']+1:return 'refresh'
    if e['entry_generation']!=s['entry_generation']:return 'refresh'
    return 'apply'

def check():
    handler = (ROOT.parent/'internal/httpapi/api.go').read_text()
    routes = {path:'POST' for path in re.findall(r'^\s*"(/api/[^"]+)":\s*\{', handler, re.M)}
    routes.update({path:'GET' for path in ('/api/config', '/api/state', '/api/events')})
    cases=json.loads((ROOT/'examples.json').read_text())
    d={x['case']:x for x in cases}
    assert len(d)==len(cases)==18
    ids=set()
    for x in cases:
        if 'event' in x:continue
        if x['case'] == 'disabled':
            assert x['path'] not in routes and x['http'] == 501
        else:
            assert x['method'] == routes[x['path']]
        if x['http']>=400:
            assert x['response']['committed'] is False and x['response']['code']
            assert not {'characters','world','latest'} & x['response'].keys()
        if x['method']=='POST' and not x['path'].endswith('/templates'):
            k=x['request']['request_id']
            assert k and k not in ids
            ids.add(k)
    before=d['login']['response']
    for key in ('login','login_denied','duplicate_login'):
        req=d[key]['request']
        assert set(req)=={'account','password','request_id'} and req['password']=='<redacted>'
    assert d['config']['response']['csrf']=='<redacted>'
    templates=d['templates']['response']['templates']
    assert [(t['id'],t['type'],t['name'],t['head']) for t in templates]==[
        ('0',0,'迪特',8569),('1',1,'简',10719),('2',2,'芬莉',5624),('3',3,'波伊',605)]
    assert d['create']['request']['template'] in {t['id'] for t in templates}
    select=d['select']['request']
    assert all(before[k]==select[k] for k in ('epoch','selection_id','version'))
    assert before['characters'][0]['id']==select['character_id']
    s=d['refresh']['response']
    assert d['enter']['event']['state']==s
    assert d['enter_failed']['event']['ready'] is False
    assert d['select']['response']['phase']=='entering' and s['ready']
    assert s['world']['player']['id']==select['character_id'] and s['world']['map']=='057'
    assert s['latest'][0]['cell']==s['world']['player']['cell']==[91,110]
    assert s['characters']==before['characters']==[s['world']['player']]
    assert s['receipts'][0]['request_id']==select['request_id']
    assert s['entry_generation']==d['logout']['request']['entry_generation']==1
    for event in (d['enter']['event'],d['enter_failed']['event']):
        assert event['id']==event['state']['last_event_id']
        for k in ('version','phase','ready','entry_generation','epoch','selection_id'):
            assert event[k]==event['state'][k]
    assert d['logout']['response']['saved_version']==s['version']
    e=dict(epoch=7,id=4,version=4,entry_generation=1)
    for delta,want in [({},'apply'),({'epoch':6},'ignore'),({'id':3},'ignore'),
                       ({'id':5},'refresh'),({'version':5},'refresh'),({'entry_generation':0},'refresh')]:
        assert transition(s,{**e,**delta})==want
    print('contract OK',len(cases),'examples, 6 stream checks')
if __name__=='__main__':check()
