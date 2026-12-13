"""After the timer, restart both local processes and compare independent logins."""
import json
import re
import subprocess
from importlib import reload
from pathlib import Path
from server.acceptance import audit
from server.acceptance.s5 import browser as pets

ui,world,battle=pets.ui,pets.world,pets.battle

def summary(p):
    snap=world.reset(p)
    result=battle.summary(snap)
    game=snap['world']['game']
    for k in ('gear','bank','vault','effective'):result[k]=game['economy'][k]
    for k in ('weapon','armor'):result[k]=game[k]
    result.update(pets=game['pets']['list'],pity=game['pets']['pity'],mix_skill=game['pets']['mix_skill'],
        skills=game['skills']['levels'],skill_points=game['skills']['points'],
        quests=game['quests']['states'],flags=game['quests']['flags'])
    return result

def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

def verify(rows):
    for idx,r in enumerate(rows.values()):
        s=r['state']
        if idx==0:
            assert set(s['quests'])=={'1','2','104','105','106','138','139'}
            assert all(v==2 for v in s['quests'].values())
            assert len(s['skills'])==8 and all(v==3 for v in s['skills'].values())
            assert s['mix_skill']>=1
            assert len([v for v in s['pets'] if v['place']=='team'])==3
        xp=0
        for version,result in r['operations']:
            for value in re.findall(r'获得 (\d+) 经验',result):
                xp+=int(value)
        xp+=sum({'quest:138':600,'quest:139':8000}.get(k,0) for _,k in r['rewards'])
        assert xp==int(r['experience']),(xp,r['experience'])
        assert len([v for v in r['operations'] if '击败' in v[1]])==r['kills']

def run(g):
    reload(audit)
    art=ui.ART
    assert not ui.errors
    if not getattr(g,'pre_restart',None):
        g.pre_restart=[summary(p) for p in g.pages]
        save(art/'before.json',g.pre_restart)
    saved=g.pre_restart
    if not getattr(g,'did_restart',False):
        g.initial=audit.reconcile(saved,art/'ledger-before.json')
        assert ui.paths['/api/login']==g.logins
        pid=lambda name:(Path('var/s1/e2e')/name).read_text().splitlines()[0]
        pids=lambda:[pid('server.pid'),pid('data/postmaster.pid')]
        old=pids()
        subprocess.run(['server/s1','restart','e2e'],check=True,timeout=150)
        new=pids()
        assert all(a!=b for a,b in zip(old,new))
        g.did_restart=True
        g.mark('Go and PG restarted',before=old,after=new)
        g.restored=[]
    for i,p in enumerate(g.pages):
        if i<len(g.restored):continue
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status==401
        ui.phase(p,'offline')
        assert ui.login(p,'AB'[i])[0]==saved[i]['hero']
        world.enter(p,ui.NAMES[i],g.ids[i],saved[i]['hero']['map'])
        current=summary(p)
        g.restored.append(current)
        g.mark('independent login',id=g.ids[i],old_status=expired.value.status)
        ui.shot(p,'after-'+str(i))
    save(art/'after.json',g.restored)
    assert g.restored==saved
    assert not ui.errors
    rows=audit.reconcile(g.restored,art/'ledger-after.json')
    assert rows==g.initial
    verify(rows)
    for p in g.pages:ui.logout(p)
    g.mark('balanced',versions=[v['version'] for v in saved],kills=[v['kills'] for v in rows.values()])
    save(art/'report.json',dict(saved=saved,visited=sorted(g.visited),exits=sorted(g.gates),
        counts=g.counts,skills=sorted(g.hits),paused=g.failures,errors=ui.errors,events=world.events))
