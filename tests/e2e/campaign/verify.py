"""Verify saved evidence without a live database or a credential."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tests.e2e.campaign.itinerary import MAPS, GATES
from tests.e2e.campaign.maps import ROUTES,ZONES
from tests.e2e.campaign.travel_audit import verify_reentry_events, verify_travel
from tests.e2e.campaign.revivals import verify_revivals
from tests.integration import audit

def identical(a,b):
    """Python's equality alone also accepts False as 0 and 3.0 as 3."""
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(identical(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(identical(x,y) for x,y in zip(a,b))
    return a==b

def verify_revival_events(revivals,events):
    assert type(revivals) is list
    observations=[e for e in events if e['event']=='field revival']
    assert len(revivals)==len(observations)
    required={'seat','version','origin','dest','fee','gold','xp','result'}
    for row,event in zip(revivals,observations):
        # The fare is added to the report only after the later station trip.
        # All other fields, including rest_version and resume, belong to both.
        assert required<=row.keys()<=(required|{'rest_version','resume','fare_version'})
        observed={k:v for k,v in event.items() if k not in ('event','wall','active','excluded','samples')}
        assert identical(observed,{k:v for k,v in row.items() if k!='fare_version'})
        assert all(type(row[k]) is int and row[k]>=0 for k in ('seat','version','fee','gold','xp'))
        assert row['seat'] in (0,1) and row['version']>0 and row['fee']<=30
        assert type(row['result']) is str and row['result']
        assert all(type(row[k]) is str and row[k] in ZONES for k in ('origin','dest','resume') if k in row)
        for key in ('rest_version','fare_version'):
            if key in row:assert type(row[key]) is int and row[key]==row['version']+1
    for event in events:
        if event['event']=='island reentry':
            assert all(type(event[k]) is int for k in ('seat','revival','version','cost'))
    verify_reentry_events(revivals,events)

def verify_actor(uid,saved,r,book):
    assert type(uid) is str and uid.isascii() and uid.isdecimal() and int(uid)>0
    assert uid==saved['hero']['id']==r['id']==book['id']
    assert all(type(v) is int for v in (saved['version'],r['state']['version'],r['receipts']))
    assert saved['version']==r['state']['version']==r['receipts']
    for name,key in [('gold','wallet'),('experience','experience')]:
        value=saved['hero'][name]
        assert type(value) is str and value.isascii() and value.isdecimal() and value==r[key]

def routes(events):
    visits={e['zone']:e for e in events if e['event']=='new map'}
    assert visits.keys()==MAPS
    for name,route in ROUTES.items():
        steps=[e for e in events if e['event']=='itinerary' and e['route']==name]
        assert [e['index'] for e in steps]==list(range(len(route)))
        assert [(e['action'],e['zone'],*e['cell']) for e in steps if e['both']]==route
    assert any(e['event']=='038 verified obstruction' for e in events)
    passed={}
    for e in events:
        if e['event']!='gate':continue
        i,gate=next((i,v) for i,v in enumerate(ZONES[e['origin']]['portals']) if v['exit']==e['exit'])
        assert (gate['to'],gate['arrival']['cell'],gate['arrival']['layer'])==(e['dest'],e['cell'],e['layer'])
        if e['mode']==0:
            key=(e['origin'],i)
            assert key not in passed
            passed[key]=e
    paths=GATES
    assert len(paths)==88 and passed.keys()==paths
    return visits,passed

def walks(folder,visits,passed):
    # No account names, random identifiers or credentials in the portable table.
    out=['# S6 浏览器实走记录（37 张历史路线图）','',
         '用 [复核脚本](verify.py) 从本轮浏览器事件生成。时间为主角色自双端就绪起的墙钟秒数。首站取首次停下并完成画面检查的落点，途中穿行不计首站。版本与源摘要见[地图台账](../../../server/world/maps.tsv)。',
         '', '两人按[路线表](maps.py)完成 61 步寻路、旅行及站内移动，每一步在目标格互见。另逐个走到路线内的全部普通出口，按出口格区分同图间的多条路。057 与 111、130 间为往返旅行，未计入 88 条普通门。','',
         '|编号|地图|首站坐标|入图层|墙钟秒|普通出口数|','|---|---|---|---:|---:|---:|']
    for zone in sorted(MAPS):
        z=ZONES[zone]
        v=visits[zone]
        out.append(f"|{zone}|{z['label']}|{v['cell']}|{v['layer']}|{v['wall']:.1f}|{len(z['portals'] or [])}|")
    out.extend(['','## 逐门核对','',
                '|起点|出口格|目标|落点|入图层|墙钟秒|同行|','|---|---|---|---|---:|---:|---|'])
    for e in passed.values():
        x,y=e['exit']
        u,v=e['cell']
        out.append(f"|{e['origin']}|{x},{y}|{e['dest']}|{u},{v}|{e['layer']}|{e['wall']:.1f}|{'双人' if e['pair'] else '主角色'}|")
    (folder/'WALKS.md').write_text('\n'.join(out)+'\n')

def check(folder):
    def read(name):return json.loads((folder/(name+'.json')).read_text())
    def lines(name):
        with (folder/(name+'.jsonl')).open() as f:
            for row in f:yield json.loads(row)
    events=list(lines('events'))
    assert events[0]['event']=='fresh pair'
    ids=events[0]['ids']
    assert type(ids) is list and len(ids)==len(set(ids))==2
    summary=read('report')
    timing=read('duration')
    assert timing['end_epoch_seconds']-timing['start_epoch_seconds']>=7200
    active=0
    docs=set()
    prev=None
    used=0
    for i,row in enumerate(lines('activity'),1):
        if i>timing['samples']:break
        used=i
        v=row['sample']
        if v:
            docs.add(row['doc'])
            assert v[0]==ids[0]
        credit=row['credit']
        if credit:
            assert v and prev and prev['sample'] and prev['pair'] and row['pair']
            assert prev['doc']==row['doc']
            old=prev['sample']
            assert v[1:5]!=old[1:5] or v[6]!=old[6]
            browser=(row['at']-prev['at'])/1000
            host=row['t']-prev['t']
            assert 0<credit<=2 and 0<host<=2.0001 and 0<browser<=2.0001
            assert abs(credit-min(browser,host))<0.00011
        active+=credit
        assert abs(active-row['active'])<0.02
        prev=row
    assert used==timing['samples']
    assert len(docs)>=2 and active>=7200 and abs(active-timing['active'])<0.02
    assert not summary['errors']
    assert set(summary['visited'])==MAPS
    visits,paths=routes(events)
    assert set(map(tuple,summary['exits']))==paths.keys()
    assert {e['quest'] for e in events if e['event']=='quest' and e['state']==2}=={1,2,138,139,104,105,106}
    assert any(e['event']=='quest' and e['recovered'] for e in events)
    assert any(e['event']=='stream recovered without login' for e in events)
    assert any(e['event']=='Go and PG restarted' for e in events)
    assert {e['id'] for e in events if e['event']=='independent login' and e['old_status']==401}==set(ids)
    assert events[-1]['event']=='stage passed' and events[-1]['stage']=='reconcile'
    assert set(summary['skills'])=={'fireball','heal','focus','chorus','nova','weaken','stun','bite'}
    locked=[e for e in events if e['event']=='cooldown locked']
    if locked:
        assert {e['key'] for e in locked}==set(summary['skills'])
        assert all(e['seconds']>0 and e['writes']==0 for e in locked)
    else:
        # Historical campaigns allowed submission and observed a server 409.
        assert {e['key'] for e in events if e['event']=='cooldown refusal'}==set(summary['skills'])
    assert any(e['event']=='insufficient mana' for e in events)
    assert any(e['event']=='fusion' and e['product'] and e['product']['kind']=='53' for e in events)
    assert any(e['event']=='advanced product stored' for e in events)
    assert {e['zone'] for e in events if e['event']=='field merchant'}=={'059','063'}
    assert any(e['event']=='recovered fare' and e['before']-e['after']==40 for e in events)
    assert type(summary['saved']) is list and len(summary['saved'])==2
    assert identical(read('before'),summary['saved']) and identical(read('after'),summary['saved'])
    ledger=read('ledger-after')
    assert identical(ledger,read('ledger-before'))
    audit.check(ledger)
    books=read('revival-after')
    assert identical(books,read('revival-before')) and set(books)==set(ledger)==set(ids)
    revivals=summary['road_revivals']
    verify_revival_events(revivals,events)
    for i,uid in enumerate(ids):
        verify_actor(uid,summary['saved'][i],ledger[uid],books[uid])
        observed=[r for r in revivals if r['seat']==i]
        verify_revivals(ledger[uid],observed,books[uid])
        verify_travel(ledger[uid],i==0,observed)
    walks(folder,visits,paths)
    print(json.dumps(dict(active=round(active,3),wall=timing['wall'],documents=len(docs),gates=len(paths),
        maps=len(MAPS),atlas_maps=len(ZONES),accounts=len(ledger),receipts=[r['receipts'] for r in ledger.values()],paused=summary['paused'])))

if __name__=='__main__':
    check(ROOT/'var/s6/browser')
