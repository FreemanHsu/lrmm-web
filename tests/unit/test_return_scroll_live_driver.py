"""Finite driver checks: synthetic packets and snapshots, no browser/network."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import Mock

BROWSER = Path(__file__).resolve().parents[1] / 'browser'
sys.path.insert(0, str(BROWSER))
import test_return_scroll_live as d
sys.path.pop(0)
from return_scroll_profiles import return_scroll_profile


def item(count=7):
    return dict(slot=1, item=8593, count=count, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)


def state(count=7):
    pets = {}
    for n in range(6):
        pets['1:' + str(n)] = dict(storage=1, slot=n, resource=208+n, name='pet', level=1, sex=0,
            variant=0, record91=0, experience='0', base_experience='0', next_experience='100', synergy=0,
            equipment_slots=0, equipment_items=[0,0,0], equipment_durations=[0,0,0],
            stats=[0]*10+[100,20,100,20], stats_current=True, hp=100, max_hp=100,
            record_hex='00'*120, raw_hash='fixture', origin={'record_hex':'00'*120}, generation=n+1,
            projection_revision=0, provenance='packet')
    w = dict(map='111', player=dict(name=d.CHARACTER, type=0, cell=[20,30], entity_id=9, budget=3,
             stats=[0]*10+[90,10,100,20], hp=90, max_hp=100, gold=100, effects=[], experience='0'),
             inventory={'pocket':{'1':item(count)},'equipment':{}}, pets=pets, skills=[], skill_points=0,
             quests=[], initial_sections={'0x44':{'bytes':21,'payload_hex':'00'}}, synthesis_techniques=[0]*10,
             synthesis_techniques_complete=True, pets_snapshot_complete=True, skills_snapshot_complete=True,
             quests_snapshot_complete=True, combat={'target':None}, pickup_pending={})
    return dict(world=w, ready=True, phase='online', epoch=10, pending=None,
                return_scroll_capabilities={'profiles':[return_scroll_profile()]}, return_scroll_operation=None,
                latest=[dict(slot=0, cell=[20,30], target=[20,30], position_valid=True)],
                packet_counts={'zone:send:100':1,'zone:send:105':1})


def result(before, source85=False, destination='111'):
    s = deepcopy(before); s['epoch'] += 1; w = s['world']; original = item(before['world']['inventory']['pocket']['1']['count'])
    after = d.after_source(original)
    w['inventory']['pocket'] = {'1':after} if after else {}
    w['map'] = destination; w['player'].update(cell=[40,50], entity_id=10)
    s['latest'][0].update(cell=[40,50],target=[40,50])
    s['packet_counts'].update({'zone:send:132':1,'zone:send:105':2})
    s['return_scroll_operation'] = dict(kind='use_return_scroll',request_id='rid',epoch=before['epoch'],source_slot=1,
        item=original,profile_id=return_scroll_profile()['profile_id'],character=d.CHARACTER,
        status='confirmed',expected_after={'source':after},
        observed={'source85':source85,'transition':True,'entry_inventory':True},
        consumption_evidence='source85_and_entry_inventory' if source85 else 'normal_entry_inventory',
        **{'from':{'map':before['world']['map'],'cell':before['latest'][0]['cell']}},
        to={'epoch':s['epoch'],'map':destination,'cell':[40,50]})
    return s


def encoded_item(row):
    return struct.pack('<HHBBIBB', *(row[k] for k in ('item','count','option','option_level','duration','synergy','synergy_level')))


def rows_for(before, after, with85=False):
    record = bytearray(106); record[:len(d.CHARACTER)] = d.CHARACTER.encode()
    record[14:16] = int(after['world']['map']).to_bytes(2,'little'); record[16:18] = bytes([40,50])
    packet66 = b'\x66' + struct.pack('<IH',123,10) + record + bytes(2) + bytes(2) + b'\0' + bytes(1) + bytes(1)
    source = after['world']['inventory']['pocket'].get('1')
    packet68 = b'\x68' + (b'\1\1' + encoded_item(source) if source else b'\0') + b'\0'
    packets = [(before['epoch'],b'\xb0')]
    if with85: packets.append((after['epoch'],b'\x85\x01' + (b'\1'+encoded_item(source) if source else b'\0')))
    packets += [(after['epoch'],packet66),(after['epoch'],packet68)]
    return [dict(epoch=e,received_ms=n,data=b.hex()) for n,(e,b) in enumerate(packets)]


class ReturnScrollDriverTests(unittest.TestCase):
    def test_existing_non_source_duration_remains_exactly_protected(self):
        before=state();before['world']['inventory']['pocket']['0']=dict(item(),slot=0,item=8326,count=1,duration=10800)
        self.assertEqual(d.choose(before),item())
        after=result(before);after['world']['inventory']['pocket']['0']=deepcopy(before['world']['inventory']['pocket']['0'])
        d.check_assets(before,after,item())
        after['world']['inventory']['pocket']['0']['duration']-=1
        with self.assertRaises(AssertionError):d.check_assets(before,after,item())

    def test_fresh_quantity_and_complete_eight_fields(self):
        for count in (1,7,99,999): self.assertEqual(d.choose(state(count)),item(count))
        for edit in (lambda s:s['world']['inventory']['pocket']['1'].update(count=True),
                     lambda s:s['world']['inventory']['pocket']['1'].update(duration=1),
                     lambda s:s['world']['inventory']['pocket']['1'].update(extra=1),
                     lambda s:s['world']['inventory']['pocket']['1'].update(item=806),
                     lambda s:s['world']['player'].update(name='other'),
                     lambda s:s['world']['pets']['1:0'].update(storage=0),
                     lambda s:s['world']['player'].update(hp=0),
                     lambda s:s['latest'][0].update(target=[21,30]),
                     lambda s:s['world'].update(pets_snapshot_complete=False),
                     lambda s:s.update(return_scroll_operation={'status':'transitioning'})):
            s=state(); edit(s)
            with self.assertRaises(AssertionError): d.choose(s)

    def test_same_map_and_arbitrary_destination_with_optional_source85(self):
        for count in (1,7):
            for destination in ('111','083'):
                for source85 in (False,True):
                    before=state(count); after=result(before,source85,destination)
                    proof=d.proofs(rows_for(before,after,source85),10,11,item(count))
                    d.verify_receipt(before,after,item(count),'rid',proof)
                    self.assertEqual(bool(proof['source85']),source85)
                    d.check_assets(before,after,item(count)); d.check_counts(before,after)

    def test_direction_role_and_other_epoch_never_prove_receive(self):
        before=state(); after=result(before); rows=rows_for(before,after)
        for change in ({'direction':'send'},{'role':'manager'},{'epoch':99}):
            filtered=[dict(r,**change) for r in rows]
            proof=d.proofs(filtered,10,11,item())
            with self.assertRaises(AssertionError):d.verify_receipt(before,after,item(),'rid',proof)

    def test_source_after_new_entry_not_old_source_and_mode2_not_clear(self):
        before=state(1); after=result(before)
        rows=rows_for(before,after)+[dict(epoch=11,received_ms=99,data='850100')]
        proof=d.proofs(rows,10,11,item(1)); self.assertFalse(proof['source85'])
        rows.insert(1,dict(epoch=11,received_ms=1,data='850102'))
        proof=d.proofs(rows,10,11,item(1)); self.assertTrue(proof['source85_conflicts'])
        with self.assertRaises(AssertionError):d.verify_receipt(before,after,item(1),'rid',proof)

    def test_receipt_cannot_use_reconnect_or_one_evidence(self):
        before=state(); after=result(before); proof=d.proofs(rows_for(before,after),10,11,item())
        for edit in (lambda s:s['return_scroll_operation'].update(prior_session=True),
                     lambda s:s['return_scroll_operation'].update(status='unconfirmed'),
                     lambda s:s['return_scroll_operation'].update(epoch=11),
                     lambda s:s['return_scroll_operation'].update(consumption_evidence='source85'),
                     lambda s:s['return_scroll_operation']['observed'].update(transition=False),
                     lambda s:s['return_scroll_operation']['observed'].update(entry_inventory=False),
                     lambda s:s['return_scroll_operation']['item'].update(count=99)):
            changed=deepcopy(after);edit(changed)
            with self.assertRaises(AssertionError):d.verify_receipt(before,changed,item(),'rid',proof)
        for key in ('transitionB0','entry66','inventory68'):
            changed=deepcopy(proof);changed[key]=[]
            with self.assertRaises(AssertionError):d.verify_receipt(before,after,item(),'rid',changed)

    def test_full_assets_and_natural_vitals_only(self):
        before=state(); after=result(before); after['world']['player']['stats'][10:12]=[95,14];after['world']['player']['hp']=95
        untouched=deepcopy(before);d.check_assets(before,after,item());self.assertEqual(before,untouched)
        for edit in (lambda s:s['world']['player'].update(gold=99),
                     lambda s:s['world']['player'].update(experience='1'),
                     lambda s:s['world']['inventory']['pocket'].update({'2':dict(item(),slot=2)}),
                     lambda s:s['world']['pets']['1:0'].update(record_hex='changed'),
                     lambda s:s['world']['pets']['1:0'].update(record91=2),
                     lambda s:s['world']['initial_sections']['0x44'].update(payload_hex='changed'),
                     lambda s:s['world']['synthesis_techniques'].__setitem__(0,1),
                     lambda s:s['world']['player']['stats'].__setitem__(11,9)):
            changed=deepcopy(after);edit(changed)
            with self.assertRaises(AssertionError):d.check_assets(before,changed,item())

    def test_counts_allow_only_normal_handoff_never_extra84(self):
        before=state(); after=result(before); d.check_counts(before,after)
        after['packet_counts']['zone:send:100']=2;d.check_counts(before,after)
        for changed in ({'zone:send:132':2},{'zone:send:100':0},{'zone:send:105':3},{'zone:send:152':1}):
            bad=deepcopy(after);bad['packet_counts'].update(changed)
            with self.assertRaises(AssertionError):d.check_counts(before,bad)

    def test_top_level_terminal_tracks_rid_across_epoch_only(self):
        s=result(state());self.assertTrue(d.terminal(s,'rid'));self.assertFalse(d.terminal(s,'old'))
        s['return_scroll_operation']['status']='transitioning';self.assertFalse(d.terminal(s,'rid'))
        s['return_scroll_operation']['status']='unconfirmed';self.assertTrue(d.terminal(s,'rid'))

    def test_unknown_result_stops_before_resync_or_second_use(self):
        before=state(); unknown={'epoch':12,'return_scroll_operation':{'request_id':'rid','status':'unconfirmed'}}
        x=Mock();x.report={'requests':[]};x.page=Mock();x.state.return_value=before
        x.wait.side_effect=[before,unknown];x.snapshot.side_effect=lambda label,s=None: s or before
        def click(*args,**kwargs):x.report['requests'].append({'body':{'request_id':'rid'}})
        x.click.side_effect=click;raw=Mock();raw.stat.return_value.st_size=0
        with self.assertRaisesRegex(AssertionError,'unknown/conflicting'):d.run(x,raw)
        self.assertEqual(x.click.call_count,1);x.write.assert_not_called();x.close.assert_not_called()
        self.assertEqual(x.report['use_receipt'],unknown['return_scroll_operation'])


if __name__=='__main__':unittest.main()
