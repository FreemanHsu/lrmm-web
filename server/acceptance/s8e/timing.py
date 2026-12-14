"""S6 activity rules plus evidence for *both* companion contexts."""
import json
import time
from contextlib import contextmanager
from server.acceptance.s6.activity import Activity


class TripleClock(Activity):
    def __init__(self, folder):
        super().__init__(folder)
        self.latest = {}
        self.stopped = False
        self.peers = (folder/'peers.jsonl').open('x', buffering=1)

    def begin(self, ids):
        assert len(set(ids)) == 3 and self.start is None
        super().begin(ids)

    @contextmanager
    def excluded(self):
        previous = self.pause
        self.pause = True
        self.prev = None
        try:
            yield
        finally:
            self.pause = previous
            self.prev = None

    def receive(self, index, payload):
        if self.start is None or self.stopped:
            return
        now = time.monotonic()
        current = payload['sample']
        if current and current[0] != self.identities[index]:
            self.bad = True
            self.prev = None
            return
        if index:
            old = self.latest.get(index)
            if not current or not old or old[1] != payload['doc'] or now - old[0] > 2:
                self.prev = None
            self.latest[index] = (now, payload['doc']) if current else None
            self.peers.write(json.dumps(dict(t=now-self.start, index=index,
                                             id=current[0] if current else None,
                                             doc=payload['doc']))+'\n')
            return
        beats = [self.latest.get(i) for i in (1, 2)]
        self.b = min(x[0] for x in beats) if all(beats) else None
        if self.b is not None and now-self.b > 2:
            self.b = None
        # Store only role, document and host time for the non-timed browsers.
        stamps = [[entry[0]-self.start, entry[1]] if entry else None for entry in beats]
        super().receive(0, dict(payload, companions=stamps, paused=self.pause))

    def end(self, folder):
        self.stopped = True
        self.peers.close()
        data = super().end(folder)
        self.file.close()
        return data


def rows(path):
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def replay(folder, ids):
    """Independent offline check. Rebuild active seconds without trusting totals."""
    assert len(set(ids)) == 3
    duration = json.loads((folder/'duration.json').read_text())
    assert duration['end_epoch_seconds'] - duration['start_epoch_seconds'] >= 7200
    beats = {1: {}, 2: {}}
    generation = {1: 0, 2: 0}
    last = {}
    for item in rows(folder/'peers.jsonl'):
        i, t = item['index'], item['t']
        assert i in beats and item['id'] in (None, ids[i])
        old = last.get(i)
        if not item['id'] or not old or old['doc'] != item['doc'] or t-old['t'] > 2:
            generation[i] += 1
        if item['id']:
            beats[i][t] = (item['doc'], generation[i])
        last[i] = item
    previous = None
    active = 0
    documents = set()
    count = 0
    for row in rows(folder/'activity.jsonl'):
        count += 1
        sample = row['sample']
        if sample:
            assert sample[0] == ids[0]
            documents.add(row['doc'])
        credit = row['credit']
        assert 0 <= credit <= 2
        if credit:
            assert previous and previous['doc'] == row['doc']
            assert previous['sample'] and sample
            old = previous['sample']
            assert sample[1:5] != old[1:5] or sample[6] != old[6]
            host = row['t'] - previous['t']
            browser = (row['at'] - previous['at']) / 1000
            assert 0 < host <= 2.00011 and 0 < browser <= 2
            assert abs(credit-min(host, browser)) < .00011
            for i in (1, 2):
                evidence = []
                for point in (previous, row):
                    assert point['pair'] and not point['paused']
                    stamp, doc = point['companions'][i-1]
                    assert -.0001 <= point['t'] - stamp <= 2.001
                    entry = beats[i][stamp]
                    assert entry[0] == doc
                    evidence.append(entry)
                assert evidence[0] == evidence[1]
        active += credit
        assert abs(active-row['active']) < .02
        previous = row
    assert count == duration['samples'] and len(documents) >= 2
    assert abs(active-duration['active']) < .02 and duration['wall'] >= active-.02
    assert active >= 7200
    return dict(active=round(active, 3), documents=len(documents), samples=count)
