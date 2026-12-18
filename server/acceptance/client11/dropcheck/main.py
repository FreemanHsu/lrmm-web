"""双端普通网页拾取。要求空闲候选和两个未建角的普通账号。"""
import argparse
from collections import deque
from pathlib import Path
import re
import tempfile

from server.acceptance.client11 import lab
from server.acceptance.client11.competition.main import hold, ms
from server.acceptance.client11.compat.peer import ledger
from server.acceptance.client11.desktop import run as d
from server.acceptance.client11.drain import assert_idle
from server.acceptance.client11.feedback.main import engage, wait
from server.acceptance.client11.party import main as flow
from server.acceptance.client11.walking.checks import adjacent, zone

ui = flow.ui
GAME = lab.BASE+'/api/game'
PICK = '#drop-pickup'


def classify(row):
    assert set(row)==set('id kind qty cell mine protected expires name locked'.split())
    assert re.fullmatch('[0-9a-f]{32}',row['id']) and row['qty']==1
    delta = row['expires']-row['protected']
    if row['kind']>100000:
        assert delta==0
        return 'core'
    assert 0<row['kind']<100000 and delta in (0,105000)
    if row['kind'] in {178,179,180,354,355,356,357,4418,8624,8627,8630,8633}:
        assert delta==0
    return 'ordinary' if delta else 'personal'


def waypoints(cell):
    """Reachable ground only. No gates or corner jumps."""
    terrain = zone('003')
    seen = {tuple(cell)}
    queue = deque(seen)
    result = {}
    while queue:
        here = queue.popleft()
        distance = max(abs(i-j) for i,j in zip(cell,here))
        if distance in (6,16,17):
            result.setdefault(distance,here)
            if len(result)==3:
                return result
        for nxt in adjacent(terrain,here):
            if nxt not in seen and nxt in terrain[0]:
                queue.append(nxt)
                seen.add(nxt)
    raise AssertionError('need 6,16,17 reachable cells')


def selector(row):
    return '#drop-list option[value="'+row['id']+'"]'


def select(p, row):
    p.locator('#drop-list').select_option(row['id'])
    assert p.locator('#drop-list').input_value()==row['id']


def bag(p, row):
    return p.locator('#game-bag li[data-kind="'+str(row['kind'])+'"]').evaluate_all(
        'rows=>rows.reduce((n,r)=>n+Number(r.dataset.qty),0)')


def toggle(p, enabled):
    assert p.locator('#game-auto').get_attribute('aria-pressed')==str(not enabled).lower()
    ack = d.game(p,'game-auto')
    p.locator('#game-auto[aria-pressed='+str(enabled).lower()+']').wait_for()
    return ack


def until(p, stamp):
    p.wait_for_timeout(max(0,stamp-ms()))


def check_response(row, cmd, r, code=None):
    assert cmd['action']=='pickup' and cmd['target']==row['id']
    assert r.request.post_data_json==cmd
    ack = r.json()
    if code:
        assert r.status==409 and ack==dict(code=code,committed=False), (r.status,ack)
    else:
        assert r.status==200 and ack['request_id']==cmd['request_id'] and not ack.get('replayed')
        assert ack['result']=='拾取 '+row['name']+' ×1'
    return ack


def winner(codes):
    assert sorted(codes.values())==[200,409] and set(codes)==set('AB'),codes
    return next(k for k,v in codes.items() if v==200)


def on_ground(site, row, owner):
    assert classify(row)=='ordinary'
    ground, = site.query(f"""SELECT json_build_object('owner',owner_id::text,'kind',kind,'qty',qty,
        'cell',json_build_array(x,y),'protected',protected_until,'expires',expires,'kill',kill_id)
        FROM ground_drops WHERE id='{row["id"]}' AND zone='003'""")
    assert ground['owner']==owner and ground['kill']
    assert all(row[k]==ground[k] for k in ('kind','qty','protected','expires','cell'))
    return ground['kill']


def claims(site, ids):
    assert len(set(ids.values()))==2 and all(re.fullmatch('[1-9][0-9]{0,18}',cid) for cid in ids.values())
    return site.query(f"""SELECT json_build_object('id',p.drop_id,'kill',p.kill_id,'kind',p.kind,
        'qty',p.qty,'cid',p.picked_by::text,'at',p.picked_at,'version',p.version,
        'request',r.request_id,'result',r.result,'removed',g.id IS NULL)
        FROM pickups p LEFT JOIN receipts r ON r.character_id=p.picked_by
        AND r.kind='game' AND r.version=p.version LEFT JOIN ground_drops g ON g.id=p.drop_id
        WHERE p.picked_by IN ({','.join(ids.values())}) ORDER BY p.picked_at,p.drop_id""")


def verify_claim(case, rows, ids):
    drop = case['drop']
    matches = [r for r in rows if r['id']==drop['id']]
    if case['mode']=='expiry':
        assert not matches
        return
    assert len(matches)==1,(drop['id'],len(matches))
    claim, = matches
    who = case['winner']
    assert claim['cid']==ids[who] and claim['kill']==case['kill'] and claim['removed']
    assert claim['kind']==drop['kind'] and claim['qty']==drop['qty']
    assert drop['expires']-120000<=claim['at']<drop['expires']
    assert '拾取 '+drop['name']+' ×1' in claim['result']
    if case['mode']=='auto':
        assert who=='A' and re.fullmatch('tick-[0-9a-f]{32}',claim['request'])
    else:
        assert claim['at']>=drop['protected']
        assert claim['request']==case['ack']['request_id'] and claim['version']==case['ack']['version']


class Check(flow.Run):
    def __init__(self, chrome, site):
        super().__init__(chrome)
        self.site = site
        self.ids = {}
        self.cases = []
        self.rejected = []
        self.seen = {}
        self.receipts = {}
        self.kills = 0
        self.pick_requests = []

    def observe_request(self, req):
        if req.url==GAME and req.method=='POST' and req.post_data_json['action']=='pickup':
            self.pick_requests.append(req.post_data_json['request_id'])

    def frame(self, key, message):
        super().frame(key,message)
        state = self.latest.get(key)
        if not state:
            return
        for row in state['world']['drops'] or []:
            try:
                category = classify(row)
                if row['mine']:
                    self.seen[row['id']] = dict(category=category,drop=row,owner=key)
            except (AssertionError,KeyError,TypeError):
                self.violations.append('invalid drop projection')
        for r in state['receipts']:
            if r['character_id'] and r['character_id']!=state['world']['player']['id']:
                self.violations.append('foreign receipt')
            if r['kind']=='game' and '拾取 ' in (r.get('result') or ''):
                self.receipts[(key,r['request_id'])] = r

    def projected(self, key, row):
        return next((d for d in self.latest[key]['world']['drops'] or [] if d['id']==row['id']),None)

    def visible(self, key, row, locked=False):
        p = self.pages[key]
        opt = p.locator(selector(row))
        opt.wait_for(state='attached')
        expected = dict(row,mine=key=='A',locked=locked)
        wait(p,lambda:self.projected(key,row)==expected)
        text = '本人' if key=='A' else '保护 ' if locked else '公开'
        wait(p,lambda:text in opt.inner_text() and opt.get_attribute('data-locked')==str(locked).lower())
        label = opt.inner_text()
        assert '秒后消失' in label and row['name'] in label
        flow.log('visible',player=key,drop=expected,label=label,cell=p.locator('#world').get_attribute('data-cell'))

    def absent(self, key, row):
        p = self.pages[key]
        p.locator(selector(row)).wait_for(state='detached')
        wait(p,lambda:self.projected(key,row) is None)

    def fresh(self, mode):
        for attempt in range(20):
            for p in (self.b,self.a):
                d.move(p,'003',40,187)
                assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
            if d.meter(self.a,'#battle-hud .party-card:first-child .hp')<55:
                d.use(self.a,8344)
            started = ms()
            enemy,cmd = engage(self.a,False)
            self.a.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached',timeout=50000)
            self.a.wait_for_function("()=>!document.querySelector('#battle-panel').dataset.target")
            self.kills += 1
            self.a.wait_for_timeout(250)
            rows = [r for r in self.latest['A']['world']['drops'] or []
                    if r['mine'] and r['expires']-120000>=started]
            flow.log('hunt',mode=mode,attempt=attempt+1,enemy=enemy,attack=cmd['request_id'],drops=rows)
            row = next((r for r in rows if classify(r)=='ordinary'),None)
            if row:
                for p in (self.b,self.a):
                    d.move(p,'003',*row['cell'])
                self.visible('A',row)
                self.visible('B',row,True)
                case = dict(mode=mode,drop=row,kill=on_ground(self.site,row,self.ids['A']))
                self.cases.append(case)
                return case
        raise AssertionError('no fresh ordinary drop in 20 attempts')

    def balances(self, row):
        return {k:bag(self.pages[k],row) for k in 'AB'}

    def reject(self, p, row, code, pending=None):
        before = self.balances(row)
        if pending:
            route,cmd = pending
            with p.expect_response(GAME) as reply:
                route.continue_()
        else:
            select(p,row)
            with p.expect_response(GAME) as reply:
                p.locator(PICK).click()
            cmd = reply.value.request.post_data_json
        check_response(row,cmd,reply.value,code)
        assert self.balances(row)==before
        self.rejected.append(cmd['request_id'])
        flow.log('rejected',drop=row['id'],code=code,cmd=cmd,quantities=before)

    def public(self, row):
        until(self.b,row['protected']+300)
        self.visible('B',row)
        assert ms()<row['expires']

    def settle(self, case, before):
        row = case['drop']
        for key in 'AB':
            self.absent(key,row)
        after = before.copy()
        if case['mode']!='expiry':
            who = case['winner']
            after[who]+=1
            wait(self.a,lambda:self.balances(row)==after)
        assert self.balances(row)==after
        case.update(before=before,after=after)
        rows = claims(self.site,self.ids)
        verify_claim(case,rows,self.ids)
        for r in rows:
            key = 'A' if self.ids['A']==r['cid'] else 'B'
            receipt = wait(self.pages[key],lambda:self.receipts.get((key,r['request'])))
            assert receipt['version']==r['version'] and receipt['result']==r['result']
        flow.log('settled',case=case,claims=rows)
        flow.save('cases',self.cases)

    def competition(self):
        case = self.fresh('race')
        row = case['drop']
        self.reject(self.b,row,'PROTECTED')
        assert ms()<row['protected']
        enabled = toggle(self.b,True)
        self.public(row)
        self.b.wait_for_timeout(2000)
        self.visible('B',row)
        assert not claims(self.site,self.ids)
        disabled = toggle(self.b,False)
        assert disabled['version']==enabled['version']+1
        flow.log('peer-auto-skipped',enabled=enabled,disabled=disabled)
        points = waypoints(row['cell'])
        for radius in (6,16,17,16):
            d.move(self.b,'003',*points[radius])
            if radius==17:
                self.absent('B',row)
                self.visible('A',row)
                flow.log('outside',radius=radius,cell=points[radius])
            else:
                self.visible('B',row)
            if radius==6:
                self.reject(self.b,row,'TOO_FAR')
        d.walk(self.b,'057')
        self.absent('B',row)
        self.visible('A',row)
        flow.log('other-map',zone='057',drop=row['id'])
        d.walk(self.b,'003')
        d.move(self.b,'003',*row['cell'])
        self.visible('B',row)
        assert ms()+5000<row['expires']
        before = self.balances(row)
        pending = {}
        for key in 'AB':
            p = self.pages[key]
            select(p,row)
            ui.shot(p,'public-'+key)
            pending[key] = hold(p,PICK,'pickup',GAME)
        assert len({cmd['request_id'] for _,cmd in pending.values()})==2
        with self.a.expect_response(GAME) as ra, self.b.expect_response(GAME) as rb:
            start = ms()
            pending['A'][0].continue_()
            pending['B'][0].continue_()
            case['release_ms'] = ms()-start
        replies = dict(A=ra.value,B=rb.value)
        case['winner'] = winner({k:r.status for k,r in replies.items()})
        for k,r in replies.items():
            cmd = pending[k][1]
            if k==case['winner']:
                case['ack'] = check_response(row,cmd,r)
            else:
                check_response(row,cmd,r,'DROP_GONE')
                self.rejected.append(cmd['request_id'])
                case['loser'] = cmd
        self.settle(case,before)

    def lost(self):
        case = self.fresh('lost')
        row = case['drop']
        self.public(row)
        before = self.balances(row)
        select(self.b,row)
        sent = []

        def discard(route):
            response = route.fetch(max_redirects=0)
            sent.append((route.request.post_data_json,response.status,response.json()))
            route.abort()

        self.b.route(GAME,discard,times=1)
        with self.b.expect_response(lambda r:r.url.startswith(lab.BASE+'/api/operations/')) as response:
            self.b.locator(PICK).click()
        (cmd,status,ack), = sent
        lookup = response.value.json()
        assert cmd['action']=='pickup' and cmd['target']==row['id']
        assert status==response.value.status==200 and lookup['replayed'] and not ack.get('replayed')
        assert cmd['request_id']==lookup['request_id']==ack['request_id']
        assert response.value.url==lab.BASE+'/api/operations/'+cmd['request_id']
        assert lookup['result']==ack['result'] and lookup['version']==ack['version']
        case.update(winner='B',ack=ack,lookup=lookup)
        self.settle(case,before)

    def expiry(self):
        case = self.fresh('expiry')
        row = case['drop']
        self.public(row)
        before = self.balances(row)
        until(self.a,row['expires']-3500)
        self.visible('B',row)
        select(self.a,row)
        pending = hold(self.a,PICK,'pickup',GAME)
        case['held'] = ms()
        assert case['held']<row['expires']
        until(self.a,row['expires']+500)
        for key in 'AB':
            self.absent(key,row)
        case['released'] = ms()
        self.reject(self.a,row,'DROP_GONE',pending)
        self.settle(case,before)

    def automatic(self):
        case = self.fresh('auto')
        row = case['drop']
        before = self.balances(row)
        case.update(winner='A',enabled=toggle(self.a,True))
        self.absent('A',row)
        case['disabled'] = toggle(self.a,False)
        self.settle(case,before)

    def finish(self):
        saved = {}
        for key in 'AB':
            p = self.pages[key]
            d.walk(p,'057')
            d.move(p,'057',91,110)
            saved[key] = flow.refresh(p)
            ui.logout(p)
            p.context.close()
        for key in 'AB':
            p,_ = self.open(key,self.ids[key])
            now = flow.refresh(p)
            assert now['epoch']>saved[key]['epoch']
            assert flow.assets(now)==flow.assets(saved[key])
            assert not now['world']['game']['auto']
            flow.save('returned-'+key,flow.compact(now))
            ui.logout(p)
            p.context.close()
        rows = claims(self.site,self.ids)
        for case in self.cases:
            verify_claim(case,rows,self.ids)
        manual = [case['ack']['request_id'] for case in self.cases if case['mode'] in ('race','lost')]
        assert sorted(self.pick_requests)==sorted(self.rejected+manual),self.pick_requests
        assert len(self.rejected)==4 and len(set(self.rejected))==4
        assert all(re.fullmatch('[0-9a-f-]{36}',rid) for rid in self.rejected)
        keys = ','.join("'"+rid+"'" for rid in self.rejected)
        assert not self.site.query(f"SELECT json_build_object('id',request_id) FROM receipts WHERE request_id IN ({keys})")
        for r in rows:
            assert r['id'] in self.seen and self.seen[r['id']]['owner']=='A'
            r['category'] = self.seen[r['id']]['category']
            if r['request'].startswith('tick-'):
                assert r['cid']==self.ids['A'] and r['removed']
                auto = self.cases[-1]
                assert auto['mode']=='auto' and auto['enabled']['version']<r['version']<auto['disabled']['version']
        summary = ledger(self.site,list(self.ids.values()))
        for key,book in zip('AB',summary):
            assert book['picks']==sum(r['cid']==self.ids[key] for r in rows)
            assert book['kills']==(self.kills if key=='A' else 0)
            assert book['map']=='057' and book['cell']==[91,110]
        assert not self.violations and not ui.errors and not self.site.check()['active']
        flow.save('result',dict(cases=self.cases,claims=rows,seen=self.seen,ledger=summary,
                                rejected=self.rejected,idle=assert_idle(self.site)))

    def run(self):
        self.a,self.ids['A'] = self.open('A')
        self.b,self.ids['B'] = self.open('B')
        flow.save('roles',dict(ids=self.ids,names=ui.NAMES[:2]))
        for p in (self.a,self.b):
            p.on('request',self.observe_request)
        d.game(self.a,'grant-gold')
        self.a.locator('#economy-toggle').click()
        d.game(self.a,'grant-supplies')
        self.a.locator('#economy-toggle').click()
        d.game(self.a,'pet-grant-2')
        d.deploy(self.a)
        for p in (self.b,self.a):
            d.walk(p,'003')
        self.competition()
        self.lost()
        self.expiry()
        self.automatic()
        self.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=[n for n in lab.PINS if re.fullmatch(r'rc\d+',n)])
    parser.add_argument('group')
    args = parser.parse_args()
    assert re.fullmatch('dropcheck(?:-[a-z0-9]+)?',args.group) and lab.BASE==flow.ORIGIN
    site = lab.Installation(args.installation)
    assert not site.baseline['active']
    assert_idle(site)
    ui.BASE,ui.URL = lab.BASE,lab.BASE+'/?mode=remake'
    ui.credentials = site.players(args.group)
    assert set(ui.credentials)==set('AB') and len({u for u,_ in ui.credentials.values()})==2
    ui.ART = Path(tempfile.mkdtemp(prefix='dropcheck-',dir=lab.LAB))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            flow.save('run',dict(site.proof,cluster=site.system_id,group=args.group,
                                 chrome=chrome.version,driver=lab.digest(Path(__file__))))
            Check(chrome,site).run()
        finally:
            chrome.close()
    print('dropcheck finished',flush=True)


if __name__=='__main__':
    main()
