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
