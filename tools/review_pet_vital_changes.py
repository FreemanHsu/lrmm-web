"""Read only the 066 -> 060 growth interval of the private 9k-01 archive."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_tree_contacts import LOG_ROOT
from review_tree_survey import versions

# First and last projected HP, before any new map's recovery ticks.
STAGES={
    387:(18,'066',[42,210],4600,49,[979,922],631),
    388:(23,'066',[96,143],5015,49,[631]*2,655),
    389:(28,'066',[97,140],5262,43,[655]*2,691),
    390:(33,'066',[98,138],5457,49,[691]*2,736),
    391:(34,'060',[37,99],5966,45,[736]*2,775),
    393:(39,'060',[96,91],6229,21,[775]*2,778),
}
LABELS='cross mario marioend mariopos fat fatend fatpos boots bootspos city shop shopend citysave'.split()
RESOURCES=(341,327,254)


def read():
    base=ROOT/'multi-9k-01'
    pages=[json.loads(line) for line in (base/'timeline.ndjson').read_text().splitlines()]
    versions(pages[0],'ad8c028e')
    for path in ('web/live-connection.js','web/pet-ui.js','web/gameplay-ui.js',
                 'gateway/owner_pet_session.py','gateway/pet_growth.py','gateway/pet_snapshot.py'):
        data=subprocess.check_output(['git','show','ad8c028e:'+path],cwd=ROOT.parent)
        folder,name=path.split('/')
        check(sha256(data).hexdigest()==pages[0][folder][name],'source')
    start,end=(next(i for i,e in enumerate(pages) if e.get('tag')==k) for k in ('cross','citysave'))
    rows=[]
    with (LOG_ROOT/'expansion/account/runtime/standalone-events.ndjson').open('rb') as stream:
        stream.seek(869310344)
        for line in stream:
            e=json.loads(line)
            if e['id']>6238:
                break
            check(387<=e['epoch']<=393,'archive offset')
            if e['type'] in ('entry','owner_pets','map_leave','snapshot','phase'):
                rows.append(e)
    return pages[start:end+1],{k:snapshot('9k-01/B-'+k) for k in LABELS},rows


def trace(pages,states,rows):
    operations=['move']*9+(['attack']*3+['resync'])*2+['move']*2+['pickup','resync']+['move']*26
    operations+=['shop/open','shop/close','logout','login','characters/select']
    check(all(e['seat']=='B' and e['kind'] not in ('pageerror','requestfailed','denied') for e in pages)
          and [q['path'] for q in pages if q['kind']=='request']==['api/'+k for k in operations]
          and [(q['path'],q['status']) for q in pages if q['kind']=='response']==[('api/'+k,200) for k in operations],
          'ordinary controls')
    check([(e['tag'],e['epoch'],e['entry']) for e in pages if e['kind']=='audit']==[
          (k,states[k]['epoch'],states[k]['entry_generation']) for k in LABELS],'audit order')
    check([q['id'] for q in rows if q['type']=='snapshot']==[x[3] for x in STAGES.values()]
          and [(e['id'],e['from_map']) for e in rows if e['type']=='map_leave']==[(4557,'050'),(5923,'066')]
          and [(q['epoch'],q['id']) for q in rows if q.get('phase')=='offline']==[(392,6144)],'handoffs')
    result={}
    last=None
    for ep,(generation,zone,cell,sid,count,first,end) in STAGES.items():
        events=[q for q in rows if q['epoch']==ep]
        snap,=[q['state'] for q in events if q['type']=='snapshot']
        gate,=[q for q in events if q['type']=='entry']
        w=snap['world']
        check(gate['map']==zone==w['map'] and gate['cell']==cell==w['player']['cell']
              and snap['entry_generation']==generation and snap['epoch']==ep
              and w['pet_roster_revision']==19 and w['pets_snapshot_complete'] is True,'entry')
        es=[q for q in events if q['type']=='owner_pets']
        check(len(es)==count and [q['revision'] for q in es]==list(range(1,count+1)) and
              gate['id']<es[0]['id']<es[18]['id']<sid<es[19]['id'] and
              all(a['id']<b['id'] for a,b in zip(es,es[1:])),'ordered roster')
        roster={}
        for q in es[:19]:
            key,=q['pets'].keys()-roster.keys()
            roster[key]=w['pets'][key]
            check(q['opcode']==0x67 and q['pets']==roster,'entry enumeration')
        check(roster==w['pets'],'entry snapshot')
        first_pair=[roster['0:'+str(i)] for i in range(2)]
        for i,p in enumerate(first_pair):
            caps=[[979,83],[922,76]] if ep==387 else [[1015,84],[956,77]]
            mp=64 if ep==388 else caps[i][1]
            check(p['stats'][10:14]==[first[i],mp,*caps[i]] and p['level']==(45 if ep==387 else 46)
                  and int(p['experience'])==(4288889 if ep==387 else 4354889 if ep==388 else 4430589),'seed')
            if last:
                old=last['0:'+str(i)]
                check(p['stats'][10:12]==old['stats'][10:12] and p['experience']==old['experience']
                      and p['sex']==old['sex'] and p['variant']==old['variant'],'continuity')
        if last:
            # The first two records can get fresh provenance on reentry.
            # Compare all gameplay fields, including the other 17 records.
            check(last.keys()==roster.keys(),'roster keys')
            for key,old in last.items():
                fresh=roster[key]
                if key in ('0:0','0:1'):
                    expected=deepcopy(old)
                    for field in ('origin','projection_revision','provenance','record_hex','raw_hash'):
                        expected[field]=fresh[field]
                    if ep==388:
                        expected['stats'][12:14]=fresh['stats'][12:14]
                        expected['max_hp']=fresh['max_hp']
                    check(expected==fresh,'active persistence')
                else:
                    check(old==fresh,'idle and pocket persistence')
        result[ep]=[es[18]]
        for q in es[18:]:
            pets=q['pets']
            for i,rid in enumerate(RESOURCES):
                p=pets['0:'+str(i)]
                check(p['resource']==rid and p['generation']==i+1 and p['stats_current'] is True and
                      [p['hp'],p['max_hp']]==p['stats'][10:13:2],'slot or projection')
            check(pets['0:2']['stats'][10:14]==[368,41,368,41],'idle pet')
            if q['revision']==19:
                continue
            check(pets.keys()==roster.keys() and not q['actors_added'] and not q['actors_removed']
                  and not q['pending_cancelled_slots'],'no replacement')
            changed=[k for k in roster if roster[k]!=pets[k]]
            check(len(changed)==1 and changed[0] in ('0:0','0:1'),'single active pet')
            key=changed[0]
            i=int(key[-1])
            p,old=pets[key],roster[key]
            check(p['projection_revision']==old['projection_revision']+1,'projection revision')
            want=old['stats'][10:14].copy()
            xp,level=int(old['experience']),old['level']
            if 4870<=q['id']<=4875:
                check(i==(q['id']-4870)//3,'level order')
                op=(0xb8,0xb6,0xbc)[(q['id']-4870)%3]
                if op==0xb8:
                    level+=1
                    want[0]=want[2]=[976,920][i]
                elif op==0xb6:
                    xp+=66000
                else:
                    want[:2]=[595,46]
            elif q['id'] in (5142,5143):
                check(i==q['id']-5142,'second gain')
                op=0xb6
                xp+=75700
            else:
                op=0xbd
                diff=[j for j in (0,1) if p['stats'][10+j]!=want[j]]
                check(len(diff)==1,'single recovery field')
                j=diff[0]
                want[j]=min(want[j+2],want[j]+(6 if ep==387 and j==0 else 3))
            check(q['opcode']==op and p['level']==level and int(p['experience'])==xp and
                  p['stats'][10:14]==want and p['provenance']==
                  {0xb8:'level',0xb6:'experience',0xbc:'stats',0xbd:'stat_delta'}[op],'stat change')
            result[ep].append(q)
            roster=pets
        check([roster[k]['hp'] for k in ('0:0','0:1')]==[end,end],'last hp')
        last=roster
    check([states[k]['last_event_id'] for k in LABELS]==
          [4602,4852,4892,5030,5102,5151,5279,5332,5472,5975,6129,6136,6238],'saved cursors')
    for k,s in states.items():
        persistent(s)
        ep=s['epoch']
        event=next(q for q in reversed(result[ep]) if q['id']<=s['last_event_id'])
        check(s['entry_generation']==STAGES[ep][0] and s['world']['map']==STAGES[ep][1]
              and s['world']['pets']==event['pets'],'saved projection')
    before,after=[persistent(states[k]) for k in ('shopend','citysave')]
    before['player']['cell']=[96,91]
    check(after['player']['gold']==237624392 and
          all(v==after[k] for k,v in before.items() if k!='pets'),'independent relog')
    for key,old in before['pets'].items():
        fresh=after['pets'][key]
        if key in ('0:0','0:1'):
            expected=deepcopy(old)
            for field in ('origin','projection_revision','record_hex','raw_hash'):
                expected[field]=fresh[field]
            expected['hp']+=3
            expected['stats'][10]+=3
            check(expected==fresh,'only recovery on relog')
        else:
            check(old==fresh,'unchanged pets on relog')
    return result


def verify():
    pages,states,rows=read()
    trace(pages,states,rows)
    for case in ('order','clamp','experience','drop','missed','cap','carry','heal','save','spend','extra','idle'):
        p,s,e=deepcopy((pages,states,rows))
        by_id={a['id']:a for a in e}
        if case=='order':by_id[4870]['opcode']=0xb6
        if case=='clamp':by_id[4873]['pets']['0:1']['stats'][12]+=2
        if case=='experience':by_id[4874]['pets']['0:1']['experience']='4288889'
        if case=='drop':by_id[4872]['pets']['0:0']['stats'][11]=83
        if case=='missed':e.remove(by_id[4919])
        if case=='cap':by_id[5015]['state']['world']['pets']['0:1']['stats'][12]=920
        if case=='carry':by_id[5966]['state']['world']['pets']['0:0']['stats'][10]=742
        if case=='heal':by_id[6236]['pets']['0:0']['stats'][10]+=3
        if case=='save':s['citysave']['world']['pets']['0:0']['stats'][11]-=3
        if case=='spend':s['shopend']['world']['player']['gold']-=1
        if case=='extra':p.append(next(a for a in p if a['kind']=='request'))
        if case=='idle':
            for q in e:
                if q['epoch']==393 and q['type']=='owner_pets' and '0:2' in q['pets']:
                    q['pets']['0:2']['level']+=1
            by_id[6229]['state']['world']['pets']['0:2']['level']+=1
            s['citysave']['world']['pets']['0:2']['level']+=1
        try:
            trace(p,s,e)
        except Mismatch:
            continue
        raise Mismatch('accepted change '+case)
    print('9k-01: 6 entries, 114 seeds, 142 changes, 13 page audits, twelve negatives rejected.')


if __name__=='__main__':
    try:
        verify()
    except Mismatch as exc:
        sys.exit(f'Growth evidence mismatch: {exc}')
    except (OSError,KeyError,IndexError,ValueError,TypeError,StopIteration):
        sys.exit('Missing or malformed local evidence.')
