"""Pinned actual historical acceptance; all new-entry variants are synthetic."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json
import unittest
import slot2_completed_growth_reference as m
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows

ROOT = Path(__file__).resolve().parents[2]
CASES = (
    ('t1726-three-cycle-map023-growth', 't1726', 946, 947,
     'root_actual946_complete_growth_and_recall_verified', 72439, 80269, 182, 58),
    ('t1758-level21-save-recall', 't1758', 964, 965,
     'root_actual964_strict_save_and_normal_recall_verified', 82839, 90669, 196, 60),
    ('t1752-three-cycle-growth', 't1752', 959, 960,
     'root_actual959_three_complete_growth_cycles_verified', 80239, 88069, 196, 60),
)


def config(case):
    folder, task, online, offline, status, *_ = case
    base = Path('docs/evidence') / folder
    mapping = json.loads((ROOT / base / 'SOURCE-MAPPING.json').read_text())
    pins = json.loads((ROOT / base / 'PINS.json').read_text())
    by_source = {v['source']: k for k, v in mapping.items()}
    sources = dict(report=f'var/{task}-growth01/report.json',
                   raw=f'var/{task}-growth01/packets.ndjson',
                   archive=f'var/{task}-growth01/execution-sources.tar.gz',
                   audit=f'var/{task}/root-audit.json',
                   replay=f'var/{task}/root-replay/replayed.json',
                   lease=f'var/{task}-lease01.json')
    files = {k: str(base / by_source[v]) for k, v in sources.items()}
    return dict(files=files, pins={str(base / by_source[v]): pins[by_source[v]] for v in sources.values()},
                online_epoch=online, offline_epoch=offline, audit_status=status)


def future(ref):
 s=deepcopy(ref['state']);s['epoch']=ref['state']['epoch']+1000;s['entry_generation']+=1;s['retry']=0;s['bridge_ms']+=1000000
 source=[r for r in ref['rows']if r['epoch']==ref['state']['epoch']];chosen=[];s['world']['player']['cell']=deepcopy(ref['owner']['cell'])
 def one(op):return deepcopy(next(r for r in source if r['data'].startswith(op)))
 chosen+=[one('66'),one('43')]
 b=bytearray.fromhex(chosen[0]['data']);b[23:25]=bytes(ref['owner']['cell']);b[27:31]=s['world']['player']['gold'].to_bytes(4,'little');b[33:41]=int(s['world']['player']['experience']).to_bytes(8,'little');chosen[0]['data']=b.hex()
 for key,p in sorted(s['world']['pets'].items()):chosen.append(deepcopy(next(r for r in source if r['data']=='67'+m.origin_bytes(p).hex())))
 chosen+=[one('68'),one('4a')]+[deepcopy(r)for r in source if r['data'].startswith('46')]+[one('44')]
 for i,r in enumerate(chosen):
  r['epoch']=s['epoch'];r['received_ms']=s['bridge_ms']-100+i
  if i and r['data'].startswith('46')and chosen[i-1]['data'].startswith('46'):r['received_ms']=chosen[i-1]['received_ms']
 decoded=m.c.map_entry(bytes.fromhex(chosen[0]['data']),chosen[0]['received_ms']);s['world']['clock']=decoded['clock'];s['world']['skill_effects']['epoch']=s['epoch']
 s['world']['entities']={};s['world'].pop('entity_generation',None);s['world']['pet_operation']=None
 s['world']['owner_motion_eligibility'].update(epoch=s['epoch'],entry_generation=s['entry_generation'],kind='entry',confirmed=False,target=None,motion_revision=None)
 s['world']['combat']={'target':None,'events':[]}
 life=PetLifecycle(s['epoch'])
 for i,r in enumerate(chosen,1):
  if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),s['epoch'],i)
 s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
 s['latest']=[dict(slot=0,cell=deepcopy(ref['owner']['cell']),target=deepcopy(ref['owner']['cell']),deadline=decoded['clock']['server_tick'],budget=s['world']['player']['budget'],generation=0,motion_revision=0,position_valid=True,position_requires_resync=False,received_ms=chosen[0]['received_ms'])]
 counts=Counter(int(r['data'][:2],16)for r in m.c.logical_rows(chosen));s['packet_counts']={**{'zone:receive:'+str(k):v for k,v in counts.items()},'zone:receive:101':1,'zone:receive:206':1,'zone:send:100':1,'zone:send:105':1}
 end=s['bridge_ms']+1
 import datetime as dt
 base=dt.datetime.fromisoformat(ref['online_interval']['end'])+dt.timedelta(minutes=1)
 return s,chosen,dict(current_start=dict(utc=base.isoformat(),monotonic_ms=end-10000),current_fresh=dict(utc=(base+dt.timedelta(seconds=10)).isoformat(),monotonic_ms=end))


class CompletedGrowthReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.references = [(case, m.CompletedGrowthReference(config(case), flow='recall_only' if case[1]=='t1758' else 'growth')) for case in CASES]

    def test_actual_growth_and_recall_endpoints(self):
        for case, reference in self.references:
            with self.subTest(epoch=case[2]):
                ref = reference.load_reference()
                world = ref['state']['world']
                self.assertEqual((int(world['player']['experience']), int(world['pets']['1:1']['experience']),
                                  world['pets']['1:1']['hp'], world['pets']['1:1']['stats'][11]), tuple(case[5:]))
                self.assertTrue(ref['root_acceptance_verified'])
                self.assertFalse(ref['historical_opaque_rehashed'])
                self.assertFalse(ref['persistence_verified'])
                s, rows, clocks = future(ref)
                frozen = deepcopy((s, rows, clocks))
                proof = reference.compare_fresh(s, rows, **clocks)
                self.assertEqual(proof['prior_epoch'], case[2])
                self.assertTrue(proof['full_assets_verified'])
                self.assertFalse(proof['authorization_granted'])
                self.assertFalse(proof['global_vital_rollback_resolved'])
                self.assertTrue(m.equal(frozen, (s, rows, clocks)))

    def test_reference_flow_is_explicit_and_not_inferred(self):
        for case in CASES:
            wrong = 'growth' if case[1]=='t1758' else 'recall_only'
            with self.subTest(epoch=case[2], wrong=wrong), self.assertRaises(AssertionError):
                m.CompletedGrowthReference(config(case), flow=wrong).load_reference()

    def test_actual_noncombat_recovery_needs_explicit_flow_and_strict_save(self):
        case=('t1785-noncombat-recovery','t1785',995,996,
              'root_actual995_complete_noncombat_recovery_verified')
        cfg=config(case);reference=m.CompletedGrowthReference(cfg,flow='recovery_only')
        ref=reference.load_reference()
        self.assertEqual(ref['state']['world']['pets']['1:1']['stats'][10:14],[211,62,211,62])
        s,rows,clocks=future(ref)
        proof=reference.compare_fresh(s,rows,**clocks)
        self.assertEqual(proof['prior_epoch'],995)
        self.assertTrue(proof['full_assets_verified'])
        for wrong in ('growth','bounded_growth','recall_only'):
            with self.subTest(flow=wrong),self.assertRaises(AssertionError):
                m.CompletedGrowthReference(cfg,flow=wrong).load_reference()
        row=next(q for q in rows if q['data'].startswith('670101'))
        raw=bytearray.fromhex(row['data']);raw[83:85]=(91).to_bytes(2,'little');row['data']=raw.hex()
        with self.assertRaises(AssertionError):reference.compare_fresh(s,rows,**clocks)

    def test_strict_new_entry_cannot_hide_save_changes(self):
        reference = self.references[-1][1]
        ref = reference.load_reference()
        def pet(s, rows, clocks):
            row = next(r for r in rows if r['data'].startswith('670101'))
            b = bytearray.fromhex(row['data']); b[83:85] = (195).to_bytes(2, 'little'); row['data'] = b.hex()
            rows.append(dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data='bd000ac400'))
            s['packet_counts']['zone:receive:189'] = 1
        def owner(s, rows, clocks):
            row = next(r for r in rows if r['data'].startswith('66'))
            b = bytearray.fromhex(row['data']); b[80:82] = (14).to_bytes(2, 'little'); row['data'] = b.hex()
            rows.append(dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data='bd030b0f00'))
            s['packet_counts']['zone:receive:189'] = 1
        def timer(s, rows, clocks):
            row = next(r for r in rows if r['data'].startswith('68'))
            b = bytearray.fromhex(row['data']); b[9:13] = (10799).to_bytes(4, 'little'); row['data'] = b.hex()
            s['world']['inventory']['pocket']['0']['duration'] = 10799
        def opaque_pet(s, rows, clocks):
            row = next(r for r in rows if r['data'].startswith('670101'))
            b = bytearray.fromhex(row['data']); b[96] ^= 1; row['data'] = b.hex()
            life = PetLifecycle(s['epoch'])
            for i, r in enumerate(rows, 1):
                if r['data'].startswith('67'): life.apply(bytes.fromhex(r['data']), s['epoch'], i)
            s['world']['pets'] = _rows(life.snapshot()['records'])
            s['world']['pet_roster_revision'] = life.snapshot()['revision']
        changes = dict(low_pet_then_natural_repair=pet, low_owner_then_natural_repair=owner,
                       inventory_timer=timer, opaque_pet_byte=opaque_pet,
                       old_epoch=lambda s,r,k:s.update(epoch=960),
                       wrong_map=lambda s,r,k:s['world'].update(map='003'),
                       extra_business=lambda s,r,k:s['packet_counts'].update({'zone:send:141':1}),
                       overlong_entry=lambda s,r,k:k['current_fresh'].update(monotonic_ms=k['current_start']['monotonic_ms']+180001))
        for name, change in changes.items():
            with self.subTest(change=name):
                s, rows, clocks = future(ref); change(s, rows, clocks)
                frozen = deepcopy((s, rows, clocks))
                with self.assertRaises((AssertionError, ValueError, KeyError)):
                    reference.compare_fresh(s, rows, **clocks)
                self.assertTrue(m.equal(frozen, (s, rows, clocks)))

    def test_explicit_pin_and_acceptance_required(self):
        original = config(CASES[-1])
        for key in ('report', 'raw', 'archive', 'audit', 'replay', 'lease'):
            with self.subTest(tampered=key):
                changed = deepcopy(original); changed['pins'][changed['files'][key]] = '0'*64
                with self.assertRaises((AssertionError, ValueError)):
                    m.CompletedGrowthReference(changed).load_reference()
        changed = deepcopy(original); changed['audit_status'] = 'root_actual_unaccepted'
        with self.assertRaises((AssertionError, ValueError)):
            m.CompletedGrowthReference(changed).load_reference()
        changed = deepcopy(original); changed['pins'].pop(changed['files']['lease'])
        with self.assertRaises((AssertionError, ValueError)):
            m.CompletedGrowthReference(changed)


if __name__ == '__main__':
    unittest.main()
