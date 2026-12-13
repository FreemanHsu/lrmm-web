"""离线检查契约示例与顺序反例，没有网络或数据库。"""
import csv, json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
def index(name):
    with (ROOT/(name+'.tsv')).open() as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    assert len(rows)==len(set(r['id'] for r in rows))
    assert all(r['decision'] in {'保留','调整','淘汰'} for r in rows)
    return {r['id']:r for r in rows}

def transition(s,e):
    if e['epoch']!=s['epoch'] or e['id']<=s['last_event_id']:return 'ignore'
    if e['id']!=s['last_event_id']+1 or e['version']!=s['version']+1:return 'refresh'
    if e['entry_generation']!=s['entry_generation']:return 'refresh'
    return 'apply'

def check():
    routes=index('routes')
    cases=json.loads((ROOT/'examples.json').read_text())
    d={x['case']:x for x in cases}
    assert len(d)==len(cases)==18
    assert len(routes)==90 and len(index('events'))==110
    assert Counter(row['decision'] for row in routes.values())=={'保留':6,'调整':76,'淘汰':8}
    assert {r['id'] for r in routes.values() if r['stage']=='S1'}=={x['path'] for x in cases if x.get('http',500)<300}
    ids=set()
    for x in cases:
        if 'event' in x:continue
        assert x['method']==routes[x['path']]['method']
        if x['http']>=400:
            assert x['response']['committed'] is False and x['response']['code']
            assert not {'characters','world','latest'} & x['response'].keys()
        if x['method']=='POST' and not x['path'].endswith('/templates'):
            k=x['request']['request_id']
            assert k and k not in ids
            ids.add(k)
    before=d['login']['response']
    select=d['select']['request']
    assert all(before[k]==select[k] for k in ('epoch','selection_id','version'))
    assert before['characters'][0]['id']==select['character_id']
    s=d['refresh']['response']
    assert d['enter']['event']['state']==s
    assert d['enter_failed']['event']['ready'] is False
    assert d['select']['response']['phase']=='entering' and s['ready']
    assert s['world']['player']['id']==select['character_id'] and s['world']['map']=='057'
    assert s['latest'][0]['cell']==s['world']['player']['cell']==[91,110]
    assert d['logout']['response']['saved_version']==s['version']
    e=dict(epoch=7,id=4,version=4,entry_generation=1)
    for delta,want in [({},'apply'),({'epoch':6},'ignore'),({'id':3},'ignore'),
                       ({'id':5},'refresh'),({'version':5},'refresh'),({'entry_generation':0},'refresh')]:
        assert transition(s,{**e,**delta})==want
    print('contract OK',len(cases),'examples, 6 stream checks,',len(index('state')),'state paths')
if __name__=='__main__':check()
