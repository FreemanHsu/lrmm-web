"""Replay local 9e/9q quest observations. No credentials, game actions or network."""
import json
import subprocess

from review_client_saves import ROOT, check, snapshot


TRIPLES = [('result','pickupone','picked'),('two','newpos','second'),
           ('killthree','a3','h3')]+[(f'k{i}',f'a{i}',f'h{i}') for i in range(4,11)]


def horns(world):
    return sum(r['count'] for r in world['inventory']['pocket'].values() if r['item']==4432)


def field(world):
    return [d for d in world['drops'].values() if d.get('kind')==0 and d.get('item')==4432]


def pickup(before,after,n):
    check((before['epoch'],before['entry_generation'])==(after['epoch'],after['entry_generation']),
          'current pickup entry')
    left,right = before['world'],after['world']
    check((horns(left),horns(right))==(n-1,n) and len(field(left))==1 and not field(right),'one horn')
    d = field(left)[0]
    op = right['inventory_operation']
    check(d['count']==1 and op and op['kind']=='pickup_item' and op['status']=='confirmed' and
          op['own_pickup_observed'] is True and op['recovery_required'] is False and
          op['slot']==13 and op['item_observed']==right['inventory']['pocket']['13'] and
          op['item_observed']['item']==4432 and op['item_observed']['count']==n,'personal receipt')
    check(op['drop']=={k:d[k] for k in ('id','kind','item','count','cell','generation')},'drop identity')
    for name in ('zone:send:129','zone:receive:133','zone:receive:135'):
        check(before['packet_counts'].get(name,0)==0 and after['packet_counts'].get(name)==1,
              'pickup request or reply')
    return op['request_id']


def display_input(w):
    # These historical audits do not record the complete-log flag. Supply it
    # only in the isolated caption fixture, not as evidence of a full packet.
    def columns(rows,fields):
        return {k:{f:r.get(f) for f in fields.split()} for k,r in rows.items()}
    return dict(map=w['map'],quests_snapshot_complete=True,quests={'120':2,'121':w['quests']['121']},
                player={k:w['player'][k] for k in ('type','level')},
                inventory=dict(pocket=columns(w['inventory']['pocket'],'item slot count')),
                entities=columns(w['entities'],'key id kind resource entry_generation status hp max_hp'),
                drops=columns(w['drops'],'id kind item count generation'))


def render(worlds):
    script = """
const {caption}=require('./web/quest-journal.js');
const rows=JSON.parse(require('fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(rows.map(w=>caption('121',w.quests[121],w))));
"""
    data = [display_input(w) for w in worlds]
    lines = json.loads(subprocess.check_output(['node','--no-sparkplug','-e',script],
        cwd=ROOT.parent,input=json.dumps(data).encode()))
    check(len(lines)==len(worlds),'caption count')
    for world,line in zip(worlds,lines):
        if world['quests']['121']==2:
            check('已完成' in line and '掉落线索' not in line and '交出' not in line,'completion')
            continue
        n = horns(world)
        check(f'人龙的角（4432）{n} / 10' in line and ('掉落线索' in line)==(n<10),'bag progress')
        visible = sum(e['kind']==4 and e['resource']==41 and e['hp']>0 and e['status']==0
                      for e in world['entities'].values())
        here = world['map']=='050' and n<10
        check(('人龙可见' in line)==here and (not here or f'人龙可见 {visible} 只' in line),
              'living monsters')
        check(('地面可见' in line)==bool(here and field(world)),'ground observation')


def review():
    with (ROOT/'multi-9e-01/timeline.ndjson').open() as stream:
        rows = [r for r in map(json.loads,stream) if r['seat']=='C']
    timeline = [r for r in rows if r['kind']=='audit' and r['map']=='050' or
                r['kind'] in ('request','response') and r['path']=='api/pickup']
    records = {}
    for r in timeline:
        if r['kind']!='audit':
            continue
        tag = r['tag']
        check(tag not in records,'repeated audit')
        s = records[tag] = snapshot('9e-01/C-'+tag)
        # zone_connections counts opens on this client over several maps.
        # Two position rechecks retain an old world during reconnection.
        reconnecting = tag in ('hornone','two')
        opens = 0 if reconnecting else 3 if tag in ('plain','result','plain2','killthree') else 1
        check(s['epoch']==r['epoch'] and s['entry_generation']==r['entry'] and
              s['world']['map']=='050' and not s['pending'] and r['connections']==opens and
              s['phase']==r['phase']==('reconnecting' if reconnecting else 'online'),'field binding')
        check(s['packet_counts'].get('zone:receive:66',0)==0,'unexpected quest update')
    check(len(records)==43 and len(timeline)==63,'field observations')
    keys = [r.get('tag') for r in timeline]
    receipts = set()
    for n,(seen,first,last) in enumerate(TRIPLES,1):
        a,b,c = [records[t] for t in (seen,first,last)]
        i,j,k = [keys.index(t) for t in (seen,first,last)]
        check(i<j and k==j+3 and timeline[j+1]['kind']=='request' and
              timeline[j+2]['kind']=='response' and timeline[j+2]['status']==200,'pickup order')
        check(a['epoch']<b['epoch'] and a['entry_generation']<b['entry_generation'] and
              len(field(a['world']))==1 and horns(a['world'])==n-1,'earlier ground observation')
        receipts.add(pickup(b,c,n))
    check(len(receipts)==10 and all(receipts),'distinct requests')
    saved = records['checked']['world']
    check(records['checked']['epoch']>records['h10']['epoch'] and
          saved['inventory']['pocket']['13']==records['h10']['world']['inventory']['pocket']['13'],
          're-entered bag')
    prior = [snapshot('9q-01/C-'+t) for t in ('start','dialog','next')]
    settled = [snapshot('9q-01/C-'+t) for t in ('result','settled','final')]
    online = [s for s in records.values() if s['phase']=='online']
    for s in [*online,*prior,*settled]:
        w = s['world']
        check(w['player']['type']==1 and w['player']['name']==saved['player']['name'] and
              w['quests']['120']==2 and s['phase']=='online','same character')
    for s in [*records.values(),*prior]:
        check(s['world']['quests']['121']==1,'still collecting')
    for s in prior:
        w = s['world']
        check(s['epoch']==222 and w['map']=='057' and horns(w)==10 and
              w['inventory']['pocket']['13']==saved['inventory']['pocket']['13'] and
              w['inventory']['pocket']['7']['item']==4427 and
              s['packet_counts'].get('zone:receive:66',0)==0,'pre-delivery')
    for s,epoch in zip(settled,(222,222,224)):
        w = s['world']
        check(s['epoch']==epoch and w['map']=='057' and w['quests']['121']==2 and
              horns(w)==0 and '13' not in w['inventory']['pocket'] and
              w['inventory']['pocket']['7']['item']==4428 and
              int(w['player']['experience'])==int(saved['player']['experience'])+20000 and
              w['player']['gold']==saved['player']['gold'] and
              w['pets']['1:6']['resource']==537 and w['pets']['1:6']['level']==30,'delivery')
        check(s['packet_counts'].get('zone:receive:66',0)==int(epoch==222) and
              s['packet_counts']['zone:receive:67']==1,'quest update vs fresh login')
    render([s['world'] for s in [*online,*prior,*settled]])


if __name__=='__main__':
    review()
    print('9e/9q: 41 online field and 6 town captions, 2 reconnects excluded, 10 receipts, delivery and relog OK')
