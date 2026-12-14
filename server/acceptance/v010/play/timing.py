"""Recompute the credit of one browser document, one role and one login."""
from collections import Counter
import json
import time

from server.acceptance.s6.activity import OBSERVER
from server.acceptance.s8e.timing import rows

# Retain S6's 900 ms sampling, ready checks and trusted click counter.
# Also observe HP loss on the player's current attack target, never patrols.
SAMPLE = OBSERVER.replace('window.observeActivity', """
  if(sample){
    const target=[...by('monster-list').options].find(o=>o.value===sample[5]);
    sample.push(target?Number(target.dataset.hp):null);
  }
  window.observeActivity""")
# An offline/reconnect cycle can be shorter than the sampling period.
# Invalidate the entire interval if the page briefly left online-ready.
SAMPLE = SAMPLE.replace('let actions=0;', """
 let actions=0,loss=0;
 const main=document.querySelector('main');
 new MutationObserver(changes=>{
   if(main.dataset.sync!=='ready'||main.dataset.phase!=='online'||changes.some(c=>
     c.oldValue!==(c.attributeName==='data-sync'?'ready':'online')))loss++;
 }).observe(main,{attributeFilter:['data-phase','data-sync'],attributeOldValue:true});
""").replace('at:performance.now(),sample','at:performance.now(),loss,sample')
assert 'loss,sample' in SAMPLE and 'loss++' in SAMPLE and 'sample.push' in SAMPLE


def credit(old, row):
    if not old or old['doc'] != row['doc'] or old['phase'] is None or row['phase'] is None:
        return 0
    if old.get('loss') != row.get('loss'):
        return 0
    a, b = old['sample'], row['sample']
    if not a or not b or a[0] != b[0]:
        return 0
    dt = row['t'] - old['t']
    browser = (row['at'] - old['at']) / 1000
    hit = (a[5] and a[5] == b[5] and a[11] is not None and
           b[11] is not None and b[11] < a[11])
    if 0 < dt <= 2 and 0 < browser <= 2 and (
            a[1:5] != b[1:5] or b[6] > a[6] or hit):
        return min(dt, browser, sum(row['windows'].values()))
    return 0


def distribute(totals, row, value):
    for phase, dt in row['windows'].items():
        totals[phase] += value * dt / sum(row['windows'].values())


class Clock:
    def __init__(self, folder):
        self.folder = folder
        self.file = (folder/'activity.jsonl').open('x', buffering=1)
        self.start = self.prev = self.doc = self._phase = self.split = None
        self.windows = Counter()
        self.active = self.samples = self.unready = self.gaps = 0
        self.totals = Counter()
        self.bad = False

    @property
    def phase(self):
        return self._phase

    @phase.setter
    def phase(self, name):
        now = time.monotonic()
        if self.split is not None and self._phase:
            self.windows[self._phase] += now - self.split
        self.split = now
        self._phase = name

    def listen(self, p):
        p.expose_function('observeActivity', self.receive)
        # open_page has already loaded the offline form. No navigation or reload.
        p.evaluate('('+SAMPLE+')()')

    def begin(self, cid):
        assert self.start is None
        self.cid, self.start, self.wall = cid, time.monotonic(), time.time()

    def receive(self, data):
        if self.start is None or self.file.closed:
            return
        if type(data.get('loss')) is not int:
            self.bad = True
        self.phase = self.phase  # finish the partial window at the host sample boundary
        row = dict(t=self.split-self.start, wall=time.time(), phase=self.phase,
                   windows=dict(self.windows), **data)
        self.windows.clear()
        if not row['sample']:
            self.unready += 1
        elif row['sample'][0] != self.cid:
            self.bad = True
        self.doc = self.doc or row['doc']
        if row['doc'] != self.doc:
            self.bad = True
        if self.prev and row['t']-self.prev['t'] > 2:
            self.gaps += 1
        value = credit(self.prev, row)
        self.active += value
        if value:
            distribute(self.totals, row, value)
        self.samples += 1
        self.prev = row
        self.file.write(json.dumps(dict(row, credit=value, active=self.active),
                                   separators=(',', ':'))+'\n')

    def stats(self):
        elapsed = time.monotonic()-self.start
        return dict(wall=elapsed, active=self.active, excluded=elapsed-self.active,
                    samples=self.samples, gaps=self.gaps, unready=self.unready,
                    by_action=dict(self.totals))

    def stop(self):
        self.file.close()
        data = dict(self.stats(), start_epoch_seconds=self.wall, end_epoch_seconds=time.time(),
                    bad=self.bad, cid=self.cid)
        (self.folder/'duration.json').write_text(json.dumps(data, indent=2)+'\n')
        return data


def replay(folder):
    duration = json.loads((folder/'duration.json').read_text())
    active = n = 0
    prev = None
    totals = Counter()
    for row in rows(folder/'activity.jsonl'):
        assert not row['sample'] or row['sample'][0] == duration['cid']
        if prev:
            assert row.get('loss',0) >= prev.get('loss',0)
            assert row['doc'] == prev['doc'] and row['t'] > prev['t'] and row['at'] > prev['at']
        assert 0 <= row['t'] <= duration['wall']
        assert all(v>=0 for v in row['windows'].values())
        assert sum(row['windows'].values()) <= row['t']-(prev['t'] if prev else 0)+1e-5
        value = credit(prev, row)
        assert value == row['credit']
        active += value
        assert active == row['active']
        if value:
            distribute(totals, row, value)
        prev = row
        n += 1
    assert not duration['bad'] and n == duration['samples']
    assert active == duration['active'] <= duration['wall']
    assert duration['end_epoch_seconds']-duration['start_epoch_seconds'] >= active
    assert dict(totals) == duration['by_action']
    return active
