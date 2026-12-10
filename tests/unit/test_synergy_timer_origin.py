"""T1259 pure synthetic entry clocks plus archived T1255 regression; no transport."""
from copy import deepcopy
from pathlib import Path
import gzip
import json
import unittest
import _paths
import test_synergy_upgrade_assets as f
import synergy_upgrade_assets as a


def delayed(material_item=1027, decrease=19, lag=15000):
    base=f.fresh(material_item=material_item)
    initial=f.entry_rows(base)
    for row in initial:row['received_ms']-=lag
    one,r1,rows=f.equipment(base,'unequip',material_item=material_item)
    two,r2,more=f.upgrade(one,material_item=material_item);rows+=more
    end,r3,more=f.equipment(two,'equip',material_item=material_item);rows+=more
    current,_=f.recovery(end)
    for group,items in current['world']['inventory'].items():
        for row in items.values():
            if (group,row['item']) in a.EXISTING_TIMERS:row['duration']-=decrease
    return base,end,current,[r1,r2,r3],initial+rows+f.entry_rows(current)


def run_case(case,material_item=1027):
    base,end,current,receipts,rows=case
    return a.synergy_asset_observation(base,end,current,receipts,rows,material_item=material_item)


class SynergyTimerOriginTests(unittest.TestCase):
    def test_long_first_snapshot_delay_uses_two_real_samples_not_shared_snapshot_bound(self):
        case=delayed();before=deepcopy(case)
        result=run_case(case)
        timers=[t for p in result['observations'] for t in p['timers']]
        self.assertEqual(len(timers),9)
        self.assertTrue(all(t['before']-t['after']==19 for t in timers))
        self.assertEqual({t['maximum_seconds'] for t in timers},{21})
        self.assertLess(result['elapsed_seconds']+5,19)  # former shared bound would fail
        self.assertTrue(all(t['endpoint']['received_ms']<case[2]['bridge_ms'] for t in timers))
        self.assertEqual(sum(t['duration_type']==2 for t in timers),6)
        self.assertTrue(all(t['online_upper_bound_is_observation_span'] for t in timers))
        self.assertEqual(case,before)

    def test_missing_initial68_falls_back_without_larger_budget(self):
        for decrease,passes in ((5,True),(19,False)):
            with self.subTest(decrease=decrease):
                case=delayed(decrease=decrease)
                case[-1][:]=[r for r in case[-1] if not(r['epoch']==case[0]['epoch'] and r['data'].startswith('68'))]
                if passes:
                    result=run_case(case);self.assertIsNone(result['timer_origin'])
                    self.assertTrue(all(t['origin']['source']=='snapshot_fallback' for p in result['observations'] for t in p['timers']))
                else:
                    with self.assertRaises(AssertionError):run_case(case)

    def test_duplicate_missing_full_section_wrong_epoch_and_entire_inventory_mismatch_reject(self):
        for endpoint in (False,True):
            for change in ('duplicate68','missing67','wrong_epoch','float_epoch','wrong68','missing68'):
                if not endpoint and change=='missing68':continue
                with self.subTest(endpoint=endpoint,change=change):
                    case=delayed();state=case[2] if endpoint else case[0];rows=case[-1]
                    row=next(r for r in rows if r['epoch']==state['epoch'] and r['data'].startswith('68'))
                    if change=='duplicate68':rows.insert(rows.index(row),deepcopy(row))
                    elif change=='missing67':rows.remove(next(r for r in rows if r['epoch']==state['epoch'] and r['data'].startswith('67')))
                    elif change=='wrong_epoch':row['epoch']+=99
                    elif change=='float_epoch':row['epoch']=float(row['epoch'])
                    elif change=='missing68':rows.remove(row)
                    else:
                        inv=deepcopy(state['world']['inventory']);inv['pocket']['14']['count']+=1
                        row['data']=f.full(inv).hex()
                    with self.assertRaises((AssertionError,ValueError)):run_case(case)

    def test_invalid_or_reordered_sample_clocks_never_enlarge_bound(self):
        for change in ('before66','negative','nan','bool','future','reversed'):
            with self.subTest(change=change):
                case=delayed();rows=case[-1];sample=next(r for r in rows if r['data'].startswith('68'))
                if change=='before66':
                    sample['received_ms']=rows[0]['received_ms']-1;rows.sort(key=lambda r:r['received_ms'])
                elif change=='negative':sample['received_ms']=-1
                elif change=='nan':sample['received_ms']=float('nan')
                elif change=='bool':sample['received_ms']=True
                elif change=='future':sample['received_ms']=case[0]['bridge_ms']+1
                else:rows[0],rows[1]=rows[1],rows[0]
                with self.assertRaises(AssertionError):run_case(case)

    def test_raw_endpoint_not_late_snapshot_and_over_limit_still_reject(self):
        for decrease in (21,22):
            with self.subTest(decrease=decrease):
                case=delayed(decrease=decrease)
                # A later unchanged snapshot must not give the duration new time.
                case[2]['bridge_ms']+=30000
                if decrease==21:
                    proof=run_case(case)
                    self.assertEqual({t['maximum_seconds'] for p in proof['observations'] for t in p['timers']},{21})
                else:
                    with self.assertRaisesRegex(AssertionError,'Only known bounded'):run_case(case)
        case=delayed();case[2]['bridge_ms']=case[0]['bridge_ms']+600001
        with self.assertRaisesRegex(AssertionError,'600-second'):run_case(case)

    def test_raw_sample_window_over600_seconds_rejects_even_short_snapshot_window(self):
        case=delayed(lag=96000)
        # Keep every raw clock nonnegative and ordered; move snapshots and all
        # noninitial rows forward. Only raw sample span exceeds the existing cap.
        for state in (case[0],case[1],case[2]):state['bridge_ms']+=510000
        for receipt in case[3]:
            for key in ('before','after'):receipt[key]['bridge_ms']+=510000
        for row in case[-1]:
            if row['received_ms']>=100000:row['received_ms']+=510000
        with self.assertRaises(AssertionError):run_case(case)

    def test_unchanged_same_entry_or_missing_origin_legacy_default(self):
        base,end,receipts,rows=f.chain()
        proof=a.synergy_asset_observation(base,end,end,receipts,rows)
        self.assertIsNone(proof['timer_origin']);self.assertEqual(proof['proofs'][1]['outcome'],'upgraded')
        case=delayed(material_item=1018)
        self.assertEqual(run_case(case,1018)['proofs'][1]['outcome'],'upgraded')

    def test_full_protected_assets_same_entry_and_zero_timers_remain_strict(self):
        for change in ('gold','aux','pet','pet_raw','zero','increase','same_entry'):
            with self.subTest(change=change):
                case=delayed();base,end,current,receipts,rows=case
                if change=='same_entry':
                    end['world']['inventory']['pocket']['0']['duration']-=1
                    with self.assertRaises(AssertionError):a.synergy_asset_observation(base,base,end,receipts,rows,material_item=1027)
                    continue
                if change=='gold':current['world']['player']['gold']-=1
                elif change=='aux':current['world']['inventory']['pocket']['14']['option']=1
                elif change in ('pet','pet_raw'):pass
                elif change=='zero':current['world']['inventory']['pocket']['0']['duration']=0
                else:current['world']['inventory']['pocket']['0']['duration']=base['world']['inventory']['pocket']['0']['duration']+1
                rows[:]=[r for r in rows if r['epoch']!=current['epoch']]+f.entry_rows(current)
                if change=='pet':next(iter(current['world']['pets'].values()))['stats'][0]+=1
                elif change=='pet_raw':
                    row=next(r for r in rows if r['epoch']==current['epoch'] and r['data'].startswith('67'))
                    raw=bytearray.fromhex(row['data']);raw[31]^=1;row['data']=raw.hex()
                with self.assertRaises(AssertionError):run_case(case)

    def test_actual818_to819_archived_raw_read_only(self):
        root=Path(__file__).resolve().parents[2]
        path=root/'docs/evidence/t1255-blessed-synergy-actual01/actual'
        report=json.loads(gzip.decompress((path/'report.json.gz').read_bytes()))
        rows=[json.loads(line) for line in gzip.decompress((path/'packets.ndjson.gz').read_bytes()).splitlines()]
        saved=deepcopy((report,rows));steps={s['step']:s['state'] for s in report['steps']}
        receipts=report['synergy_upgrade_receipts']
        proof=a.synergy_asset_observation(steps['synergy_fresh'],receipts[-1]['after'],steps['synergy_recovered'],receipts,rows,material_item=1027)
        timers=[t for p in proof['observations'] for t in p['timers']]
        self.assertEqual(len(timers),9)
        self.assertEqual({t['maximum_seconds'] for t in timers},{20})
        self.assertEqual([t['before']-t['after'] for t in timers],[19]*6+[17]*3)
        self.assertAlmostEqual((timers[0]['observation_end_ms']-timers[0]['observation_start_ms'])/1000,18.909692458,places=6)
        self.assertEqual(report['status'],'failed');self.assertEqual((report,rows),saved)


if __name__=='__main__':unittest.main()
