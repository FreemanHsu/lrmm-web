"""Local 7e-01 audit. Never change journals, issue actions or output participant identities."""
from copy import deepcopy
from itertools import product
import json
import os
import stat
import sys

from review_tree_contacts import LOG_ROOT
from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_guild_sessions import matching, one

sys.path.insert(0,str(ROOT.parent/'gateway'))
from durable_json_store import MAX_BYTES
from trade_reconciliation import reconcile_trade, receipt_path, _validate
from ordinary_pickup import strict_equal


def read_record(path):
    """Read canonical records only, without creating a store or a lock file."""
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'receipt file type')
        data = stream.read(MAX_BYTES+1)
    check(len(data) <= MAX_BYTES, 'receipt size')
    record = json.loads(data)
    _validate(record)
    check(data == (json.dumps(record, sort_keys=True, separators=(',', ':'))+'\n').encode('ascii'),
          'noncanonical receipt')
    return record


def find_receipt(journal, epoch, entry, before, after):
    """The active file may now belong to another trade. Never restore it from history."""
    matches = []
    current = read_record(journal)
    seen = set()
    for path in (journal, *journal.parent.glob(journal.stem+'-receipt-*.json')):
        record = current if path == journal else read_record(path)
        if path != journal:
            check(path == receipt_path(journal, record), 'receipt digest')
        if (record['epoch'], record['entry'], record['status']) != (epoch, entry, 'confirmed'):
            continue
        if not strict_equal(record['before'], before) or not strict_equal(record['after'], after):
            continue
        # A crash before the live replacement may leave two copies of one receipt.
        key = receipt_path(journal, record)
        if key not in seen:
            matches.append(record)
            seen.add(key)
    check(len(matches) == 1, 'missing or ambiguous 7e receipt')
    return matches[0]


def receipt_loss(records, worlds):
    # Work only on copies. Missing final evidence is not the actual 7e HTTP interruption.
    for missing in ((0,), (1,), (0,1)):
        copies = deepcopy(records)
        for i in missing:
            copies[i].update(after=None, status='unconfirmed')
        report = reconcile_trade(*copies,*worlds,independent_reentry=True)
        check((report['status'],report['reason'])==('unknown','incomplete_receipts') and
              all(s['matches_offer'] for s in report['sides']), 'unknown with consistent assets')
        for side,field in product(range(2),('gold','item')):
            changed = deepcopy(worlds)
            if field=='gold':
                changed[side]['player']['gold'] -= 1
            else:
                changed[side]['inventory']['pocket'][('21','6')[side]]['count'] -= 1
            check(reconcile_trade(*copies,*changed,independent_reentry=True)['status']=='conflict',
                  'missed asset mismatch')


def audit():
    rows = [json.loads(line) for line in (ROOT/'multi-7e-01/timeline.ndjson').read_text().splitlines()]
    failed = one(rows,'requestfailed')
    check((failed['seat'],failed['path'])==('A','api/player-trade'), 'HTTP interruption')
    check(not matching(rows,'pageerror'), 'browser error')
    records,worlds = [],[]
    for seat,epoch,count in (('A',1732,6),('B',584,4),('E',48,0)):
        stream = [r for r in rows if r['seat']==seat]
        tags = ['start','open' if seat=='E' else 'withdrawn','review','after','relog','last','out']
        check([r['tag'] for r in matching(stream,'audit')]==tags,'audit sequence')
        cycle = ['api/login','api/characters/select','api/logout']
        check([r['path'] for r in matching(stream,'request')]==
              cycle[:2]+['api/player-trade']*count+cycle[2:]+cycle,'no resubmission')
        check([r['epoch'] for r in stream if r.get('ready_edge')]==[epoch,epoch+2],
              'independent reentry')
        states = {tag:snapshot('7e-01/'+seat+'-'+tag) for tag in tags}
        for row in matching(stream,'audit'):
            tag = row['tag']
            s = states[tag]
            check(s['epoch']==row['epoch']==epoch+(3 if tag=='out' else 2 if tag in ('relog','last') else 0)
                  and s['entry_generation']==row['entry'] and not s['pending'], 'entry binding')
            if tag=='out':
                check(s['phase']=='offline' and not row['connections'] and
                      one(stream,'released')['epoch']==epoch+3, 'release')
                continue
            check(s['world']['map']=='057','map')
            check(persistent(s)==persistent(states['start' if tag in tags[:3] else 'after']),
                  'before or saved assets')
        before,after,saved = (states[k] for k in ('review','after','relog'))
        if seat=='E':
            check(persistent(before)==persistent(after) and
                  all(not e['offers'] and e['trade'] in (None,'idle') for e in matching(stream,'social')),
                  'observer privacy')
            continue
        check(before['social']['trade']=='both_ready' and after['social']['trade']=='confirmed'
              and saved['social']['trade']=='idle','trade states')
        for packet in ('zone:send:174','zone:receive:133','zone:receive:190','zone:receive:170'):
            check(after['packet_counts'].get(packet,0)-before['packet_counts'].get(packet,0)==1,
                  'confirmation or asset packet count')
        confirmed = one(stream,'social',trade='confirmed')
        if seat=='A':
            check(matching(stream,'request',path='api/player-trade')[-1]['mono'] < failed['mono']
                  < confirmed['mono'], 'late settlement ordering')
        base = LOG_ROOT if seat=='A' else LOG_ROOT/'expansion/account/runtime'
        def image(state):
            w = state['world']
            return dict(inventory=w['inventory'],gold=w['player']['gold'])
        record = find_receipt(base/'player-trade-journal.json',epoch,before['entry_generation'],
                              image(before),image(after))
        records.append(record)
        worlds.append(saved['world'])
    report = reconcile_trade(*records,*worlds,independent_reentry=True)
    check(report['status']=='confirmed' and report['net_gold_loss']==0 and
          [s['gold_delta'] for s in report['sides']]==[-11,11] and
          all(s['pocket_changes']==1 and not s['equipment_changes'] for s in report['sides']),
          'observed settlement')
    for i,(slot,n) in enumerate((('21',9),('6',14))):
        source = records[i]['before']['inventory']['pocket'][slot]
        check(source['item']==4370 and source['count']==n and
              worlds[i]['inventory']['pocket'][slot]==dict(source,count=n+1-2*i),'stack')
    receipt_loss(records,worlds)
    check(reconcile_trade(*records,*worlds,independent_reentry=True)==report,'input mutation')


if __name__=='__main__':
    try:
        audit()
        print('7e-01 HTTP interruption confirmed, fee 0. Offline missing receipts: 3 unknown, 12 conflicts.')
    except (KeyError, IndexError, TypeError, OSError, ValueError, RecursionError, Mismatch) as error:
        sys.exit(str(error) if isinstance(error,Mismatch) else 'Invalid or missing local evidence')
