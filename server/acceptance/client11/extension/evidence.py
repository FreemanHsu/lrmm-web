"""Pure checks for 11D. Never store cookie values, form fields or signed quotes."""
import hashlib
import json

STANDARD = dict(experience=2,gold=2,drop_percent=100,respawn_seconds=5,market_percent=100,
                mix_percent=100,skill_percent=100,quest_percent=100,revive_gp=30,
                core_percent=100,fusion_percent=100)
PRESETS = dict(standard=STANDARD,casual=dict(STANDARD,experience=3,gold=3,drop_percent=125,
                                            core_percent=150,fusion_percent=110))


def revision(version, manifest, values=STANDARD):
    data = json.dumps(dict(manifest=manifest,values=values),separators=(',',':'))
    return dict(version=version,data=data,digest=hashlib.sha256(data.encode()).hexdigest())


def history(site):
    return site.query("""SELECT json_build_object('version',version,'data',data,'digest',digest)
                         FROM rule_revisions ORDER BY version""")


def fresh_delay(now_ms, expires):
    # market.go rounds each observed quote down to a 30 s bucket, then adds 120 s.
    # State can hold the prior bucket until the next player projection.
    if expires-now_ms>=110000:
        return None
    phase = now_ms%30000
    return 0 if phase<4000 else 30100-phase


def quote_window(expires, frozen_at, before, after):
    assert frozen_at<=before<=after<expires, 'old quote expired or clock regressed'
    assert expires-frozen_at<=120000
    return dict(expires_ms=expires,freeze_ms=expires-frozen_at,
                before_reject_ms=expires-before,after_reject_ms=expires-after)


def core_state(world, kind, kills):
    """Only an observed miss allows another kill. Pity resets on drop, not pickup."""
    assert kind in (5,232) and 1<=kills<=25 and world['game']['auto']
    roster = world['game']['pets']
    pets = [r for r in roster['list'] if r['kind']==kind]
    ground = [r for r in world['drops'] or [] if r['mine'] and r['kind']==100000+kind]
    assert len(pets)+len(ground)<=1, 'duplicate target core'
    if pets or ground:
        assert str(kind) not in roster['pity']
        if pets:
            pet = pets[0]
            assert pet['place']=='pocket' and not pet['hp'] and not pet.get('bound')
            return 'pocket',pet
        row = ground[0]
        assert row['qty']==1 and row['expires']==row['protected']
        return 'ground',row
    assert kills<25 and roster['pity'].get(str(kind))==kills, 'no observed miss or core'
    return 'miss',None


# Distinct from 232 so the new pet and cleared pity counter stay unambiguous.
training_site = ('001',55,193,245)


def retirement(players, totals):
    assert set(players)==set('AB')
    assert all('232' not in r['pity'] for r in players.values())
    assert [sum(p['kind']==232 for p in players[k]['pets']) for k in 'AB']==[1,0]
    assert totals=={'characters':2,'pending_232':0}, 'cannot remove a referenced core counter'


def headers(events, content, state):
    replies = [e for e in events if e[0] in ('config','state')]
    assert replies and all(e[2]==content for e in replies), 'unexpected release header'
    assert ['config',200,content] in replies and ['state',state,content] in replies


def transition(events, old, new, navigation):
    assert navigation=='reload' and new!=old
    start = events.index(['freeze'])
    thaw = events.index(['resume'])
    assert start<events.index(['sibling_logout',200])<thaw
    headers(events[:start],old,200)
    assert not any(e[0]=='post' and e[1]!='/api/social/view' for e in events[start:]), 'old tab wrote'
    assert not any(e[0] in ('config','state','frame') for e in events[start:thaw]), 'old tab not frozen'
    assert events[thaw:].count(['frame'])==1
    reload_at = events.index(['frame'],thaw)
    cause = [e for e in events[thaw:reload_at] if e[0] in ('config','state')]
    assert cause and all(e in (['config',200,new],['state',401,new]) for e in cause)
    headers(events[reload_at:],new,401)
    return cause


def reused(earlier, loader, requests, cached, modified, timing):
    def names(ids):
        return {requests[i][1] for i in ids if i in requests and requests[i][0]==loader}
    def common(paths):
        return {p for p in earlier.intersection(paths) if p.endswith(('.js','.css','.png','.webp'))}
    revalidated = common(names(modified))
    hits = common(names(cached)|set(timing))-revalidated
    assert hits or revalidated, 'no shared resource reused or revalidated'
    return dict(cache_hits=sorted(hits),revalidated=sorted(revalidated))
