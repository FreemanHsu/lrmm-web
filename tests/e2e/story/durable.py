"""Observe real UI orders and compare complete cold checkpoints on the isolated suite."""
import json
import subprocess

from tests.e2e.items import read_ledger
from tests.e2e.items.controls import (
    bag, cash, event, petmap, reconcile, save, social, state, submit, ui, world,
)
from tests.e2e.story import dialogue
from tests.e2e.story.rules import delta, projection, same, stage
from tests.e2e.town import recovery, scene
from tests.e2e.windows import dismiss


def changed(before, now, q, mode):
    expected = stage(*dialogue.progress(before), q, mode)
    same(dialogue.progress(now), expected)
    assert cash(before) == cash(now)
    same(bag(before, vault=True), bag(now, vault=True))
    same(petmap(before), petmap(now))
    delta(bag(before), bag(now), q, mode)
    hero = before['player']
    if (q, mode) == (145, 'finish'):
        assert hero['level'] == 1 and hero['experience'] == '0'
        hero = dict(hero, experience='8000', level=12, stats=dict(hero['stats'], hp=232, mp=105))
        assert now['game']['points'] == 33 and now['game']['skills']['points'] == 24
    else:
        assert before['game']['points'] == now['game']['points']
    same(hero, now['player'])


def record_order(p, body, expected, w):
    # Do not include raw credentials, request IDs or session fields in evidence.
    envelope = {'epoch', 'entry_generation', 'version', 'asset_version', 'request_id'}
    assert set(body) == envelope | set(expected), sorted(body)
    same({key: body[key] for key in expected}, expected)
    assert body['asset_version'] == w['game']['version']
    assert body['request_id'] and state(p)['player']['id'] == w['player']['id']


class Run:
    """Retain original POSTs only in memory, and replay them after relogin."""

    def __init__(self):
        self.pending = {}

    def commit(self, p, w, *, lost=False, denied='', legacy=False):
        unchanged = dialogue.unchanged
        unchanged(w, state(p))
        c = w['game']['contact']
        assert c['near'] and c['revision'] == w['game']['contact_seq']
        if legacy:
            key, q = c['target'].split(':')
            assert key == c['branch'] == 'quest'
            mode = 'finish' if w['game']['quests']['states'].get(q) == 1 else 'start'
            button = 'quest-submit'
            fields = dict(action='quest_' + mode, target=q, contact_revision=c['revision'])
        else:
            fields = dialogue.fields(w)
            q, mode = fields['target'], c['branch']
            button = 'story-submit'
        cid = w['player']['id']
        sent = []

        def inspect(request):
            if request.url == ui.BASE + '/api/game':
                sent.append(request.post_data_json)

        p.on('request', inspect)
        try:
            receipt = submit(p, button, lost=lost, denied=denied, replay=not denied, **fields)
        finally:
            p.remove_listener('request', inspect)
        body, = sent
        record_order(p, body, fields, w)
        details = dict(cid=cid, number=int(q), mode=mode, operation=fields['action'],
                       speaker=c['target'], revision=c['revision'], zone=w['map'], cell=w['player']['cell'])
        if denied:
            assert not legacy
            p.locator('#story-result').wait_for()
            assert p.locator('#story-result').inner_text().strip()
            unchanged(w, state(p))
            ui.shot(p, 'story-refusal-' + denied + '-' + q)
            event('story refused', **details, version=body['asset_version'], code=denied)
            dialogue.cancel(p, w)
            return
        now = state(p)
        assert receipt['version'] == now['game']['version'] == w['game']['version'] + 1
        assert receipt['result']
        changed(w, now, int(q), mode)
        if not legacy:
            p.locator('#window-npc').wait_for(state='hidden')
            scene.ended(p, c['revision'])
        current = str(now['game']['quests']['states'][q])
        p.locator(f'#quest-list option[value="{q}"][data-state="{current}"]').wait_for(state='attached')
        event('story order', **details, version=receipt['version'], result=receipt['result'],
              xp=int(now['player']['experience']), loss=lost, replay=True, conflict=True)
        self.pending.setdefault(cid, []).append((body, dict(receipt, replayed=True)))
        dismiss(p)
        return now

    def replay(self, p, phase):
        w = state(p)
        cid = w['player']['id']
        orders = self.pending.pop(cid)
        assert orders
        for body, expected in orders:
            same(social.probe(p, 'game', body), expected)
            conflict = dict(body, target='146' if body['target'] == '145' else '145')
            same(social.probe(p, 'game', conflict, 409), dict(code='ID_CONFLICT', committed=False))
            event('story replay', cid=cid, phase=phase, version=expected['version'],
                  operation=body['action'], number=int(body['target']), result=expected['result'],
                  replay=True, conflict=True)
        dialogue.unchanged(w, state(p))

    def restart(self, pages, verify, *, phase='final'):
        prefix = '' if phase == 'final' else phase + '-'
        before = [checkpoint(p) for p in pages]
        save(prefix+'before.json', before)
        ledger = reconcile(before, prefix+'before-ledger.json')
        deaths = read_ledger.settlements(ledger)
        save(prefix+'before-deaths.json', deaths)
        assert recovery.revival_rows(list(ledger)) == []
        verify(world.events, before, ledger, deaths, phase, cold=False)
        event('story shutdown', phase=phase, versions=[s['version'] for s in before])
        subprocess.run(['server/s1', 'restart', 'e2e'], check=True, timeout=120)
        restored = []
        for i, (p, row) in enumerate(zip(pages, before)):
            with p.expect_response(ui.BASE+'/api/state') as expired:
                p.reload()
            assert expired.value.status == 401
            ui.phase(p, 'offline')
            assert ui.login(p, 'AB'[i]) == [row['hero']]
            world.enter(p, ui.NAMES[i], row['hero']['id'], row['hero']['map'])
            self.replay(p, phase)
            restored.append(checkpoint(p))
            ui.shot(p, prefix+'relogin-' + str(i))
        assert not self.pending
        save(prefix+'after.json', restored)
        same(before, restored)
        if phase == 'final':
            for p in pages:
                ui.logout(p)
                for key in ('npc-text', 'npc-options', 'npc-quantity-name', 'bank-balance', 'vault-gold'):
                    node = p.locator('#'+key)
                    assert not node.text_content() and not node.get_attribute('title')
        final = reconcile(restored, prefix+'ledger.json')
        same(final, ledger)
        latest = read_ledger.settlements(final)
        save(prefix+'deaths.json', latest)
        same([immutable(d) for d in deaths], [immutable(d) for d in latest])
        assert recovery.revival_rows(list(final)) == []
        assert not ui.errors, ui.errors
        event('story restored', phase=phase, statuses=[401]*len(pages), versions=[s['version'] for s in restored])
        totals = verify(world.events, restored, final, latest, phase, cold=True)
        saved = [json.loads(line) for line in (ui.ART/'progress.jsonl').read_text().splitlines()]
        same(story_events(saved), story_events(world.events))
        save(prefix+'report.json', dict(events=world.events, saved=restored, totals=totals))


def immutable(d):
    """Unclaimed drops can expire in real time without changing their original award."""
    copy = {k: v for k, v in d.items() if k not in ('read_at', 'unclaimed')}
    copy['drops'] = [{k: v for k, v in r.items() if k != 'ground'} for r in d['drops']]
    return copy


def story_events(events):
    return [e for e in events if e['action'].startswith('story ')]


def checkpoint(p):
    dismiss(p)
    player = recovery.snapshot(p)
    game = state(p)['game']
    projection(game)
    player.update(quests=game['quests']['states'], flags=game['quests']['flags'],
                  skills=game['skills']['levels'], skill_points=game['skills']['points'])
    return player
