"""Offline S8-E zero-start/default-rate replay. Run after audit.check(ledger).
Only the scripted GP swap and full-team fights (one pet during solo) are in scope.
No attempt to infer proximity, threat, random numbers or intent from receipts.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

SERVER = Path(__file__).resolve().parents[3]/'server'

PERSONAL = {178,179,180,354,355,356,357,4418,8624,8627,8630,8633}
RATES = (0,100,150,195,240,275,300)


def rules(server=SERVER):
    c = json.loads((server/'content/v07.json').read_bytes())['catalog']
    src = (server/'internal/combat/catalog.go').read_text()
    thresholds = [int(x) for x in re.search(r'var thresholds = .*?\{([^}]+)',src)[1].strip(',\n ').split(',')]
    assert len(thresholds)==200 and sorted(set(thresholds))==thresholds and thresholds[0]==0
    return c, thresholds


def split(total,n,cursor):
    q,r = divmod(total,n)
    return [q+int((i-cursor)%n<r) for i in range(n)]


def base_xp(t,m,owner):
    level,base,zone = m['Level'],m['XP'],m['Zone']
    if level<=20:
        xp = 2*base
        if owner<=5 and zone not in ('003','006','023'):
            return min(xp,(0,2,12,26,55,110)[owner])
        return min(xp,2) if owner==1 and zone=='003' else xp
    def budget(n):
        n = min(n,199)
        return max(1,(t[n]-t[n-1])//(2*(18+n//5)))
    premium = 4 if m['Boss'] else 1
    assert base==budget(level)*premium
    n = min(owner,199)
    if n-level>20:
        return base*2//5
    if n<=20:
        return max(1,budget(n)//5)
    penalty = max(20,100-4*(n-level)) if n>level else max(10,100-6*max(0,level-n-5))
    return max(1,budget(n)*premium*2*penalty//100)


def advance(t,level,xp,award):
    xp += award
    while level<200:
        cost = max(10*level,(t[level]-t[level-1]+7)//8)
        if xp<cost:
            return level,xp
        xp -= cost
        level += 1
    return 200,0


def grouped(rows):
    out = defaultdict(list)
    for e in rows:
        out[e['version']].append(e)
    return out


def item_changes(events):
    delta = Counter()
    for e in events:
        old,new = e['prior'],e['current_state']
        if old and new:
            assert (old['kind'],old.get('bound',False))==(new['kind'],new.get('bound',False)), e['version']
        for item,sign in ((old,-1),(new,1)):
            if item:
                bound = item.get('bound',False)
                assert item['kind'] not in PERSONAL|{4417,5905,5911,5912,5913,5914} or bound, item['kind']
                delta[item['kind'],bound] += sign*item['qty']
    return {key:n for key,n in delta.items() if n}


def cash(e,items,trade,market):
    reason,d = e['reason'],e['delta']
    a,b = e['bound_before'],e['bound_bank_before']
    funded = False
    assert e['bank_delta']==(-d if reason in ('bank_in','bank_out') else 0)
    if reason=='grant':
        assert d==1000
        a += d
    elif reason in ('buy','pet_revive','pet_mix','learn','travel'):
        assert d<0
        funded = reason in ('learn','travel') or e['balance_before']-a < -d
        if funded:
            a = max(0,a+d)
        if reason=='buy':
            assert items and all(bound==funded and n>0 for (_,bound),n in items.items())
    elif reason=='sell':
        assert items and all(n<0 for n in items.values())
        proceeds = Counter()
        for (kind,bound),n in items.items():
            proceeds[bound] -= int(market[str(kind)]['sell'])*n
        assert sum(proceeds.values())==d
        a += proceeds[True]
    elif reason in ('bank_in','bank_out'):
        assert (d<0)==(reason=='bank_in')
        moved = -min(a,-d) if d<0 else min(b,d)
        a,b = a+moved,b-moved
    elif reason=='trade':
        assert trade and not trade['moves'] and trade['gp']<=e['balance_before']-a
        assert d==trade['other']-trade['gp']
    else:
        assert reason=='combat' and d>0, reason
    assert (a,b)==(e['bound_after'],e['bound_bank_after']), (e['version'],reason)
    return funded


def fusion(gone,born,money,funded,companions):
    assert money and money['reason']=='pet_mix' and len(gone)==2 and len(born)==1
    result = born[0]
    assert result.get('bound',False)==(funded or any(p.get('bound',False) for p in gone))
    assert all(p['place']=='pocket' and p['hp']>0 for p in gone)
    # The product inherits the main pet's pocket slot. The item ledger
    # orders consumed IDs lexically, so row order is not recipe direction.
    main,sub = sorted(gone,key=lambda p:p['slot']!=result['slot'])
    assert main['slot']==result['slot'] and result['place']=='pocket'
    species = companions['pets']
    floor = lambda pet:species[str(pet['kind'])][1]
    assert result['level']==max(floor(result),(main['level']+sub['level'])//2)
    assert result['xp']==0 and result['bonus']==1+(main['bonus']+sub['bonus'])//2
    assert any((a,b,k,cost)==(main['kind'],sub['kind'],result['kind'],-money['delta'])
               and main['level']>=floor(main)+2*u and sub['level']>=floor(sub)+2*v
               for a,b,k,u,v,cost in companions['recipes'])


def check(ledger,kills,*,server=SERVER):
    if not __debug__:
        raise RuntimeError('enable assertions')
    c,t = rules(server)
    quests = {'quest:'+str(q['id']):q for q in c['quests']}
    cores = c['companions']['cores']
    monsters = defaultdict(list)
    for m in c['encounters']:
        monsters[m['Kind']].append(m)
    assert ledger and kills and len({d['id'] for d in kills})==len(kills)
    totals = Counter()
    shares = defaultdict(list)
    picks = defaultdict(dict)
    cursor = defaultdict(list)
    levels = {}
    drops = set()
    for death in kills:
        key,rows = death['id'],death['shares']
        first = rows[0]
        ids = first['members']
        assert ids==sorted(set(ids)) and 1<=len(ids)<=6 and death['killer'] in ids
        assert sorted(str(s['character_id']) for s in rows)==ids and set(ids)<=set(ledger)
        n,k,team = len(ids),first['species'],first['team_id']
        r = first['share_cursor']
        assert first['mode'] in ('round','random') and r>=0
        if team:
            assert first['team_version']>0
            cursor[team].append((r,first['settled_at'],death['killer']))
        else:
            assert n==1 and r==first['team_version']==0 and first['mode']=='round'
        xp = first['base_xp']*RATES[n]//100
        amounts = dict(zip(ids,zip(split(xp,n,r),split(first['base_gp'],n,r))))
        totals['shared'] += int(n>1)
        totals['xp'] += xp
        totals['gp'] += first['base_gp']
        rolled = Counter()
        for drop in death['drops']:
            owner,kind = drop['owner'],drop['kind']
            assert drop['id'] not in drops and owner in ids and drop['qty']==1
            drops.add(drop['id'])
            assert any(m['Zone']==drop['zone'] and (
                (kind==100000+k and str(k) in cores) or
                any(item==kind for item,_ in m['Drops'] or [])) for m in monsters[k]), (key,kind)
            rolled[kind,owner if kind in PERSONAL or kind>100000 else 'shared'] += 1
            if drop['picked_by'] is not None:
                assert drop['picked_by']==owner and drop['picked_kill']==key
                assert (drop['picked_kind'],drop['picked_qty'])==(kind,1)
                assert not drop['on_ground'] and first['settled_at']<=drop['picked_at']<drop['expires']
                totals['picked'] += 1
                if drop['picked_version'] is not None:
                    v = drop['picked_version']
                    assert v not in picks[owner] and v>next(s['version'] for s in rows if str(s['character_id'])==owner)
                    picks[owner][v] = kind
                    totals['versioned_picks'] += 1
        assert all(count==1 for count in rolled.values())
        for s in rows:
            cid = str(s['character_id'])
            assert s['kill_id']==key and s['forfeit_xp']==s['forfeit_gp']==0, key
            assert all(s[f]==first[f] for f in ('team_id','team_version','settled_at','mode',
                'members','species','share_cursor','base_gp','base_xp')),key
            if cid==death['killer']:
                assert s['version']==death['version']
            share,gp = amounts[cid]
            assert gp==s['gp'] and share==s['hero_xp']+sum(s['pet_xp'].values()), key
            shares[cid].append((s,share,bool(rolled[100000+k,cid])))
    for group in cursor.values():
        ordered = sorted(group)
        assert [i for i,_,_ in ordered]==list(range(len(group)))
        assert [(ts,k) for _,ts,k in ordered]==sorted((ts,k) for _,ts,k in group)
    for cid,row in ledger.items():
        state = row['state']
        assert not row.get('opening') and row['id']==cid
        pets,items = grouped(row['pets']), grouped(row['items'])
        grants = dict(row['rewards'])
        gp = {e['version']:e for e in row['gp']}
        progress = {e['version']:e for e in row['pet_progress']}
        trades = {e['version']:e for e in row['trades']}
        by_version = defaultdict(list)
        for entry in shares[cid]:
            by_version[entry[0]['version']].append(entry)
        assert all(1<=v<=state['version'] for v in set(by_version)|set(picks[cid]))
        assert sum(d['killer']==cid for d in kills)==row['kills']
        assert len(picks[cid])==row['picks']
        roster,pity = {},{}
        xp,pc = 0,0
        for v in range(1,state['version']+1):
            where = (cid,v)
            reward = grants.get(v)
            q = quests.get(reward)
            delta = item_changes(items.get(v,()))
            money = gp.get(v)
            funded = cash(money,delta,trades.get(v),c['market']['items']) if money else False
            if v in trades:
                assert money and money['reason']=='trade' and not delta,where
            assert (reward=='gold')==bool(money and money['reason']=='grant'),where
            if reward=='equipment':
                assert delta.get((5905,True))==1 and sum(delta.values())==2
                assert any(delta.get((kind,True))==1 for kind in range(5911,5915))
            if reward=='supplies':
                assert delta=={(431,True):1,(8344,True):10,(8345,True):10}
            if q:
                assert bisect_right(t,xp)>=q['level'],where
                assert state['quests'][str(q['id'])]==2
                xp += q['xp']
                totals['quest_xp'] += q['xp']
                if q['item']:
                    assert delta.get((q['item'],True))==1
                if q['consume'][1]:
                    for kind,count in q['materials'][1]:
                        assert delta.get((kind,True))==-count, where
            edits = pets.get(v,())
            born = [e['current_state'] for e in edits if not e['prior']]
            gone = [e['prior'] for e in edits if not e['current_state']]
            if reward=='pet' or q and q['core']:
                assert len(born)==1 and born[0].get('bound') and born[0]['kind']==(2 if not q else q['core'])
                totals['bound_pets'] += 1
            if gone:
                fusion(gone,born,money,funded,c['companions'])
                totals['mixes'] += 1
            chosen = picks[cid].get(v)
            if chosen and chosen>100000:
                assert len(born)==1 and not born[0].get('bound') and born[0]['hp']==0 and born[0]['kind']==chosen-100000
            elif chosen:
                assert delta=={(chosen,chosen in PERSONAL):1},where
            if not (reward or chosen or (money and money['reason']=='buy')):
                assert all(n<0 for n in delta.values()),where
            if not (gone or reward=='pet' or (q and q['core']) or (chosen and chosen>100000)):
                assert not born,where
            previous = pity.copy()
            before = {k:(p['level'],p['xp']) for k,p in roster.items()}
            updates = {e['pet_id']:e['current_state'] for e in edits}
            group = sorted(by_version.get(v,()),key=lambda e:e[0]['ordinal'])
            assert [e[0]['ordinal'] for e in group]==list(range(len(group)))
            if group:
                assert not reward
                assert sum(s['gp'] for s,_,_ in group)==(money['delta'] if money else 0),where
                assert not money or money['reason']=='combat'
            else:
                assert not money or money['reason']!='combat'
            start_level = bisect_right(t,xp)
            for s,share,won in group:
                species = str(s['species'])
                levels[s['kill_id'],cid] = start_level
                assert s['pet_cursor']==pc,where
                team = sorted((p for p in roster.values() if p['place']=='team' and
                    p['hp']>0 and before[p['id']][0]<200 and updates.get(p['id'],p)['hp']>0),
                    key=lambda p:p['slot'])
                pool = share//4 if team else 0
                expected = dict(zip((p['id'] for p in team),split(pool,len(team),pc))) if team else {}
                assert expected==s['pet_xp'] and s['hero_xp']==share-pool,where
                if pool:
                    pc = (pc+1)%6
                for uid,award in expected.items():
                    before[uid] = advance(t,*before[uid],award)
                xp += share-pool
                totals['pet_xp'] += pool
                totals['hero_xp'] += share-pool
                totals['three_pet_shares'] += int(len(team)==3)
                limit = cores.get(species,[0,0])[1]
                if limit:
                    if won:
                        pity.pop(species,None)
                    else:
                        pity[species] = pity.get(species,0)+1
                        assert pity[species]<limit,where
            if v in progress:
                assert (previous,pity)==(progress[v]['pity_before'],progress[v]['pity_after']),where
            else:
                assert previous==pity,where
            for e in edits:
                old,new = e['prior'],e['current_state']
                uid = e['pet_id']
                assert old==roster.get(uid)
                if old and new:
                    assert not old.get('bound') or new.get('bound')
                    if old['hp']!=0 or new['hp']==0:
                        assert old.get('bound',False)==new.get('bound',False),where
                    if old['hp']==0 and new['hp']>0:
                        assert (money and money['reason']=='pet_revive') or delta.get((434,True))==-1 or delta.get((434,False))==-1
                        assert new.get('bound',False)==bool(old.get('bound') or funded or delta.get((434,True)))
                if new:
                    roster[uid] = new
                else:
                    del roster[uid]
            for uid,expected in before.items():
                if uid in roster:
                    assert (roster[uid]['level'],roster[uid]['xp'])==expected,where
        assert roster=={p['id']:p for p in state['pets']} and pity==state['pity']
        assert state.get('pet_cursor',0)==pc
        assert int(row['experience'])==xp and row['level']==bisect_right(t,xp),cid
    for d in kills:
        s = d['shares'][0]
        lowest = min(levels[d['id'],cid] for cid in s['members'])
        assert any((base_xp(t,m,lowest),2*m['GP'])==(s['base_xp'],s['base_gp']) and
                   all(x['zone']==m['Zone'] for x in d['drops']) for m in monsters[s['species']]),d['id']
    assert totals['picked']==totals['versioned_picks']
    assert totals['xp']==totals['hero_xp']+totals['pet_xp']
    return dict(totals,kills=len(kills),accounts=len(ledger))


if __name__=='__main__':
    import sys
    folder = Path(sys.argv[1])
    print(json.dumps(check(*(json.loads((folder/(name+'-after.json')).read_bytes())
                             for name in ('ledger','kills'))),sort_keys=True))
