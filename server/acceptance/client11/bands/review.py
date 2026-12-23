"""Reopen each completed character and compare the projected save to the pinned PG."""
import json
import re
from collections import Counter

from server.acceptance.client11.lab import ROOT
from server.acceptance.v010.high.routes import routes, NEW, OLD
from server.acceptance.v010.web_audit import web_audit
from .journeys import campaign, ui, world


def reconcile_band(site,sample):
    actor=sample['character']
    assert re.fullmatch('[1-9][0-9]{0,18}',actor)
    tasks=routes()
    b=sample['band']
    expected=([OLD[b][0]] if b!='early' else [])+[q[2] for i in ([1,2] if b=='early' else [b]) for q in NEW[i]]
    assert sample['quests']==expected
    events=[json.loads(line) for line in (ui.ART/f'band-{b}.jsonl').read_text().splitlines()]
    assert events[0]['action']==('fresh' if b=='early' else 'fixture')
    assert events[-1]['action']=='return' and events[-1]['zone']=='057'
    assert [e['zone'] for e in events if e['action']=='render' and e['atlases']]==[
        tasks[n]['zone'] for n in expected if n>=400]
    for action in ('accept','delivery'):
        assert [e['quest'] for e in events if e['action']==action]==expected
    kills=[e for e in events if e['action']=='kill']
    assert [e['zone']+'-'+e['instance'] for e in kills]==sample['kills']
    assert len(set(sample['kills']))==len(kills)
    assert Counter(e['quest'] for e in kills)==Counter({n:tasks[n]['count'] for n in expected})
    hits=[]
    for e in kills:
        q=tasks[e['quest']]
        instance=e['instance']
        assert e['render'] and (e['kind'],e['zone'],e['boss'])==(q['kind'],q['zone'],q['boss'])
        assert re.fullmatch('[a-zA-Z0-9_-]{1,100}',instance)
        hits.append(f"({actor},'{instance}',{int(e['kind'])},{int(e['xp'])},{int(e['gp'])})")
    grants=[f"({actor},'quest:{int(e['quest'])}',{int(e['version'])})" for e in events if e['action']=='delivery']
    rows=site.query(f"""WITH wanted(character_id,kill_id,species,hero_xp,gp) AS (VALUES {','.join(hits)}),
        grants(character_id,reward,version) AS (VALUES {','.join(grants)})
        SELECT json_build_array(
        (SELECT count(*) FROM wanted w JOIN kill_settlements s USING(character_id,kill_id,species,hero_xp,gp)
          JOIN receipts r ON r.character_id=s.character_id AND r.version=s.version AND r.kind='game'
          WHERE s.team_id='' AND s.forfeit_gp=0),
        (SELECT count(*) FROM grants w JOIN reward_grants g USING(character_id,reward,version)
          JOIN receipts r ON r.character_id=g.character_id AND r.version=g.version AND r.kind='game'))""")
    assert rows==[[len(hits),len(grants)]]
    return dict(kills=len(hits),grants=len(grants))


def relog(browser,rows,site,net,sample):
    cid=sample['character']
    key='A'
    if rows:
        key,=['ABC'[i] for i,row in enumerate(rows) if cid in row['ids']]
    p=ui.open_page(browser)
    net.listen(p,key)
    hero,=[c for c in ui.login(p,key) if c['id']==cid]
    assert hero['level']==sample['level']
    world.enter(p,hero['name'],cid,hero['map'])
    snapshot=world.reset(p)
    g=snapshot['world']['game']
    if 'band' in sample:
        assert g['version']==sample['version'] and hero['map']=='057'
        sample['settlements']=reconcile_band(site,sample)
    for n,count in Counter(sample['quests']).items():
        assert int(campaign.quest(p,n)['state'])==g['quests']['states'][str(n)]==2
        assert g['grants']['quest:'+str(n)]
        if n>=400:
            assert g['quests']['flags'][str(n+3000)]==count
    if 'title' in sample:
        assert sample['title'] in g['quests']['titles']
    book=json.loads((ROOT/'server/content/v010.json').read_bytes())
    assert book['id']==site.proof['catalog']
    curve=web_audit.curve(ROOT/'server/internal/combat/catalog.go')
    proof=web_audit.capture(snapshot,book,curve)
    sample['relogin']=web_audit.verify(proof,site.query(web_audit.query_sql(proof)))
    ui.shot(p,'relogin-'+key)
    ui.logout(p)
    p.context.close()
