"""T1615 archived877 baseline with synthetic owner-only moves/gate.
No live clients, sockets, credential reads or artifact writes. Actual1582 only
proves cumulative counter shape; these synthetic gate cases are not slot2 live.
"""
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests/browser'), str(ROOT / 'gateway')]
import slot2_exit_assets as g

BASE = ROOT / 'docs/evidence/t1444-completed7-actual01'

def historical():
    raw = (BASE / 'packets.ndjson').read_bytes()
    report_bytes = gzip.decompress((BASE / 'report.json.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == 'bd17c6412329bef0c50c5720214e2f7023dbe61186830d13efab71c42355ad6c'
    assert hashlib.sha256(report_bytes).hexdigest() == 'd5afd1720029d5f28a7688d481b77e5bba686c0feef7dfa8edaeed70a727b40c'
    report = json.loads(report_bytes)
    state = deepcopy(next(q['state'] for q in report['steps'] if q['step'] == 'completed_before_close'))
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    assert state['epoch'] == 877
    assert not [r for r in rows if r['epoch'] == 877 and r['received_ms'] > state['bridge_ms']]
    g.entry(state, rows)  # Actual complete owner/6pet/inventory/skills raw replay.
    return state, rows

def fixture(gating=True):
 original,originalrows=historical()
 b=deepcopy(original);rs=[deepcopy(r)for r in originalrows if r['epoch']==877]
 start=[179,82] if gating else [88,111];target=[180,84]if gating else[89,111]
 b['world']['player']['cell']=start;b['latest'][0]['cell']=start;b['latest'][0]['target']=start
 for r in rs:
  raw=bytearray.fromhex(r['data'])
  if raw[0]==0x66:raw[23:25]=bytes(start);r['data']=raw.hex()
 body=dict(epoch=877,actors=[dict(slot=0,generation=b['latest'][0]['generation'],target=target)])
 path=[start,[180,83],target]if gating else[start,target]
 geo=dict(local_start=start,local_path=path,reported_path=path)
 a=deepcopy(b);t=b['bridge_ms']
 update=bytes([0x75,*start,*target])+int(b['latest'][0]['deadline']+100).to_bytes(4,'little')
 rs.append(dict(epoch=877,received_ms=t+1,data=update.hex()));a['packet_counts']['zone:receive:117']=a['packet_counts'].get('zone:receive:117',0)+1
 a['packet_counts']['zone:send:114']=a['packet_counts'].get('zone:send:114',0)+1
 req=[dict(path='/api/move',body=deepcopy(body),http_status=200)]
 if not gating:
  a['bridge_ms']=t+2;a['latest'][0].update(g.c.decode_update(update));a['latest'][0]['budget']=b['latest'][0]['budget']
  return b,a,body,req,rs,geo
 rs.append(dict(epoch=877,received_ms=t+2,data='b0'));a['packet_counts']['zone:receive:176']=a['packet_counts'].get('zone:receive:176',0)+1
 a['epoch']=878;a['entry_generation']+=1;a['world']['map']='003';a['world']['player']['cell']=[24,182];a['world']['player']['entity_id']=32
 a['world']['skill_effects'].update(epoch=878,entity=32)
 new=[]
 for i,r in enumerate([r for r in rs if r['received_ms']<=t]):
  q=deepcopy(r);q['epoch']=878;q['received_ms']=t+10+i
  raw=bytearray.fromhex(q['data'])
  if raw[0]==0x66:
   raw[5:7]=(32).to_bytes(2,'little');raw[21:23]=(3).to_bytes(2,'little');raw[23:25]=bytes([24,182]);raw[80:82]=(9).to_bytes(2,'little')
  q['data']=raw.hex();new.append(q)
 # Preserve the real46 dual capture same timestamp contract.
 for i,q in enumerate(new):
  if q['data'].startswith('46')and 'redactions'not in q:q['received_ms']=new[i-1]['received_ms']
 for q in g.c.logical_rows(new):
  k='zone:receive:'+str(bytes.fromhex(q['data'])[0]);a['packet_counts'][k]=a['packet_counts'].get(k,0)+1
 a['packet_counts']['zone:send:105']+=1;rs+=new;a['bridge_ms']=t+50
 a['latest'][0]['cell']=[24,182];a['latest'][0]['target']=[24,182]
 a['transitions'].append(dict(epoch=878,previous_epoch=877,from_map='057',to_map='003',cell=[24,182]))
 return b,a,body,req,rs,geo


def rollback(before, after, body, requests, rows, geometry):
    for row in rows:
        if row['epoch'] == 878 and row['data'].startswith('66'):
            packet = bytearray.fromhex(row['data'])
            packet[80:82] = (8).to_bytes(2, 'little')
            row['data'] = packet.hex()

class Slot2ExitPublicTests(unittest.TestCase):
    def check_case(self, mutate=None, *, accept=False, gating=True):
        values = list(fixture(gating))
        if mutate:
            mutate(*values)
        original = deepcopy(values)
        function = g.gate_proof if gating else g.move_proof
        if accept:
            proof = function(*values)
            self.assertEqual(proof['body'], values[2])
        else:
            with self.assertRaises((AssertionError, ValueError, KeyError, TypeError)):
                function(*values)
        self.assertTrue(g.c.raw_equal(values, original), 'Proof mutated its inputs')

    def test_normal_owner_move(self):
        self.check_case(accept=True, gating=False)

    def test_synthetic_slot2_gate(self):
        self.check_case(accept=True)

    def test_wrong_generation(self):
        self.check_case(lambda b,a,body,r,raw,geo: body['actors'][0].update(generation=999))

    def test_extra_actor(self):
        self.check_case(lambda b,a,body,r,raw,geo: body['actors'].append(dict(slot=1,generation=1,target=[179,84])))

    def test_no_http(self):
        self.check_case(lambda b,a,body,r,raw,geo: r.clear())

    def test_duplicate_http(self):
        self.check_case(lambda b,a,body,r,raw,geo: r.append(deepcopy(r[0])))

    def test_extra_resync_write(self):
        self.check_case(lambda b,a,body,r,raw,geo: a['packet_counts'].update({'zone:send:100':2}))

    def test_missing_b0(self):
        self.check_case(lambda b,a,body,r,raw,geo: raw.remove(next(x for x in raw if x['data']=='b0')))

    def test_wrong_transport(self):
        self.check_case(lambda b,a,body,r,raw,geo: a['transport'].update(zone_connections=2))

    def test_new66_mp_rollback_later_bd_restores9(self):
        self.check_case(rollback)

    def test_pet_raw_changed(self):
        self.check_case(lambda b,a,body,r,raw,geo: a['world']['pets']['1:1']['stats'].__setitem__(10,1))

    def test_unknown8326_timer_changed(self):
        self.check_case(lambda b,a,body,r,raw,geo: a['world']['inventory']['pocket']['0'].update(duration=1))

    def test_different_exit(self):
        self.check_case(lambda b,a,body,r,raw,geo: body['actors'][0].update(target=[180,85]), gating=False)

    def test_old_default057_remains_closed(self):
        after = fixture()[1]
        with self.assertRaises(AssertionError):
            g.c.current(after)
        g.c.current(after, map_id='003')

    def test_ledger_gate_then003_idle(self):
        before,after,body,requests,rows,geometry = fixture()
        ledger = g.Slot2ExitAssets(before, rows)
        ledger.accept_move(after, body, requests, rows, geometry, final_gate=True)
        ledger.observe(after, rows)
        self.assertTrue(ledger.arrived)
        self.assertEqual(len(ledger.records), 1)

    def test_ledger_gate_not_repeated(self):
        before,after,body,requests,rows,geometry = fixture()
        ledger = g.Slot2ExitAssets(before, rows)
        ledger.accept_move(after, body, requests, rows, geometry, final_gate=True)
        previous = deepcopy(ledger.previous)
        with self.assertRaises(AssertionError):
            ledger.accept_move(after, body, requests, rows, geometry, final_gate=True)
        self.assertTrue(g.c.raw_equal(ledger.previous, previous))
        self.assertEqual(len(ledger.records), 1)

    def test_actual1582_cumulative66_67_mechanism_only(self):
        data = gzip.decompress((ROOT / 'docs/evidence/t1582-normal-gate003/var__t1582-exit01__report.json.gz').read_bytes())
        self.assertEqual(hashlib.sha256(data).hexdigest(), 'c6e6dfd892c5a923a1c53a778f0ddad8135be21cf91ccb7bc3799d9abb492d88')
        actual = json.loads(data)
        old = next(q['state'] for q in reversed(actual['steps']) if q['step']=='before_walk_segment')
        new = next(q['state'] for q in actual['steps'] if q['step']=='entered_003')
        self.assertEqual(new['packet_counts']['zone:receive:102'], old['packet_counts']['zone:receive:102']+1)
        self.assertEqual(new['packet_counts']['zone:receive:103'], old['packet_counts']['zone:receive:103']+8)

if __name__ == '__main__':
    unittest.main()
