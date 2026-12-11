"""T664 offline synthetic boundary tests. No Chrome/network/shared cache."""
import _paths
import argparse
import base64
from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_core_revive_return_live as d
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows

ID='11111111-1111-4111-8111-111111111111'
ID2='22222222-2222-4222-8222-222222222222'


def state():return d.historical()


def life(s):
    result=PetLifecycle(s['epoch'])
    for i,p in enumerate(sorted(s['world']['pets'].values(),key=lambda p:p['generation']),1):result.apply(b'\x67'+bytes.fromhex(p['record_hex']),s['epoch'],i)
    return result


def event(l,s,packet):
    seq=l.snapshot()['last_sequence']+1;l.apply(packet,s['epoch'],seq);snap=l.snapshot()
    s['world']['pets']=_rows(snap['records']);s['world']['pet_roster_revision']=snap['revision'];s['last_event_id']+=1
    return dict(type='owner_pets',epoch=s['epoch'],id=s['last_event_id'],opcode=packet[0],revision=snap['revision'],sequence=seq,received_ms=1000+seq,pets=deepcopy(s['world']['pets']))


def revived():
    before=state();after=deepcopy(before);l=life(before);body=d.expected_post(d.SCROLL,before,before['epoch'],dict(request_id=ID))
    rows=[event(l,after,b'\xa4\x01')];after['world']['inventory']['pocket']['2']['count']=8;after['last_event_id']+=1
    rows.append(dict(type='inventory_delta',epoch=after['epoch'],id=after['last_event_id'],slot=2,before=deepcopy(body['expected_item']),item=deepcopy(after['world']['inventory']['pocket']['2'])))
    op=dict(kind='pet_revive_scroll',request_id=ID,epoch=before['epoch'],source_generation=body['expected_source']['generation'],status='confirmed',item_slot=2,pocket_slot=1,item_count_before=9,gold_before=body['expected_gold'])
    after['pet_revive_scroll_operation']=op;after['last_event_id']+=1
    rows.append(dict(type='pet_revive_scroll_operation',epoch=after['epoch'],id=after['last_event_id'],operation=deepcopy(op)))
    for code in (195,164,133):
        k='zone:'+('send:' if code==195 else 'receive:')+str(code);after['packet_counts'][k]=after['packet_counts'].get(k,0)+1
    return before,after,body,rows,l


def recalled():
    _,before,_,_,l=revived();after=deepcopy(before);body=d.expected_post(d.RECALL,before,before['epoch'],dict(request_id=ID2))
    raw=bytearray.fromhex(before['world']['pets']['0:0']['record_hex']);raw[:2]=bytes((1,6))
    rows=[event(l,after,b'\x53\x00'),event(l,after,struct.pack('<BBB3I',0x8e,0,6,0,0,0)),event(l,after,b'\x67'+raw)]
    op=dict(kind='pet_recall',request_id=ID2,epoch=before['epoch'],source_generation=body['expected_source']['generation'],status='confirmed',active_slot=0,pocket_slot=6)
    after['world']['pet_operation']=op;after['last_event_id']+=1
    rows.append(dict(type='pet_operation',epoch=after['epoch'],id=after['last_event_id'],operation=deepcopy(op)))
    for code in (140,83,142,103):
        k='zone:'+('send:' if code==140 else 'receive:')+str(code);after['packet_counts'][k]=after['packet_counts'].get(k,0)+1
    after['latest']=[d.owner(after)];return before,after,body,rows


def fresh_pets(s):
    s=deepcopy(s)
    for key,p in s['world']['pets'].items():
        if p['provenance']=='revive':
            raw=bytearray.fromhex(p['record_hex']);raw[30]=0;struct.pack_into('<2H',raw,82,*p['stats'][10:12])
            s['world']['pets'][key]=_rows({'x':dict(generation=p['generation']+20,projection=d.leaf.PetView.from_packet(b'\x67'+raw).public())})['x']
    return s


def query_state():
    s=fresh_pets(recalled()[1]);old=d.read(d.ROOT/d.core.REPORT)
    old=next(x['state'] for x in old['steps'] if x['step']=='before_normal_close')
    s['world']['map']='057';s['world']['map_collision']=deepcopy(old['world']['map_collision']);s['world']['map_collision']['epoch']=s['epoch']
    s['world']['entities']=deepcopy(old['world']['entities']);s['latest']=deepcopy(old['latest'])
    s['pet_synthesis_capabilities']={'28':dict(map='057',open=True,query=True,execute=True,read_only=False)}
    n=next(e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==28)
    s['pet_synthesis_service']=dict(service=dict(service='pet_synthesis',npc=n['id'],resource=28,mode=1,tax_ratio_raw=100,request_id=ID,revision=1),pending=None,result=None,candidate=None,uncertain=False,revision=1)
    return s


def queried(rate=50):
    s=query_state();b=d.expected_post(d.QUERY,s,s['epoch'],dict(request_id=ID2));r=dict(request_id=ID2,main_slot=0,sub_slot=1,main_generation=b['expected_main']['generation'],sub_generation=b['expected_sub']['generation'],service_revision=1,effective_rate=rate,skill_level=1,base_rate=50,min_loss=3,loss_span=4)
    s['pet_synthesis_service']['result']=r;s['pet_synthesis_service']['candidate']=dict(query_request_id=ID2,main_slot=0,sub_slot=1,main_generation=r['main_generation'],sub_generation=r['sub_generation'],fee=2600,gold=s['world']['player']['gold'],affordable=True,price_profile='synthetic-price',profile_id='synthetic-recipe')
    return s,b


def run(out):
    a=argparse.Namespace(before_epoch=291,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64,max_seconds=1200)
    return d.Run(a,{},state()['world'],Path(out))


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('No network in offline tests'));p.start();self.addCleanup(p.stop)
    def test_actual08_current_lv15_seven_pets_and_owner_motion(self):
        s=state();self.assertEqual(len(s['world']['pets']),7);self.assertEqual(s['world']['player']['level'],15)
        self.assertEqual(d.saved_path(s),[[92,188]]);self.assertEqual(len(s['latest']),2);self.assertEqual(d.core.techniques(s),[0]*10)
        s['character_selection']=dict(epoch=s['epoch'],selection_id='x',characters=[dict(slot=2,name='1707120702',type=0,level=15)]);s['phase']='selecting'
        self.assertEqual(d.expected_post(d.SELECT,s,s['epoch'],{},level=15)['slot'],2)
        with self.assertRaises(AssertionError):d.expected_post(d.SELECT,s,s['epoch'],{},level=14)
    def test_scroll_full_hp_dead21_is_eligible_exact_body(self):
        s=state();b=d.expected_post(d.SCROLL,s,s['epoch'],dict(request_id=ID));self.assertEqual((b['item_slot'],b['pocket_slot'],b['expected_source']['hp']),(2,1,39))
        for kind in ('count','duration','variant','epoch'):
            a=deepcopy(s)
            if kind=='count':a['world']['inventory']['pocket']['2']['count']=8
            elif kind=='duration':a['world']['inventory']['pocket']['2']['duration']=1
            elif kind=='variant':a['world']['pets']['1:1']['variant']=0
            else:a['epoch']+=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.expected_post(d.SCROLL,a,s['epoch'],dict(request_id=ID))
    def test_scroll_dual_evidence_full_assets_and_order(self):
        b,a,body,rows,_=revived();self.assertEqual(d.operation_result(b,a,body,rows,d.SCROLL)['status'],'confirmed')
        self.assertEqual(a['world']['pets']['1:1']['provenance'],'revive')
        for kind in ('a4','85','receipt','gold','pet','order','epoch'):
            s=deepcopy(a);e=deepcopy(rows)
            if kind in ('a4','85','receipt'):e.pop({'a4':0,'85':1,'receipt':2}[kind])
            if kind=='gold':s['world']['player']['gold']+=1
            if kind=='pet':s['world']['pets']['1:0']['hp']+=1
            if kind=='order':e[0]['id'],e[1]['id']=e[1]['id'],e[0]['id']
            if kind=='epoch':s['epoch']+=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.operation_result(b,s,body,e,d.SCROLL)
    def test_recall_seven_pets_actual_first_empty6_three_evidence(self):
        b,a,body,rows=recalled();op=d.operation_result(b,a,body,rows,d.RECALL)
        self.assertEqual(op['pocket_slot'],6);self.assertEqual(set(a['world']['pets']),{'1:'+str(i) for i in range(7)})
        self.assertEqual(a['world']['pets']['1:6']['experience'],'29269')
        for i in range(4):
            with self.assertRaises(AssertionError):d.operation_result(b,a,body,rows[:i]+rows[i+1:],d.RECALL)
        wrong=deepcopy(a);wrong['world']['pet_operation']['pocket_slot']=0
        with self.assertRaises(AssertionError):d.operation_result(b,wrong,body,rows,d.RECALL)
    def test_a4_projection_is_not_new67_for_query(self):
        s=query_state();before=recalled()[1];s['world']['pets']['1:1']=before['world']['pets']['1:1']
        with self.assertRaises(AssertionError):d.expected_post(d.QUERY,s,s['epoch'],dict(request_id=ID2))
        fresh=fresh_pets(before);d.assets(before['world'],fresh,cross_entry=True)
        fresh['world']['pets']['1:1']['experience']='999'
        with self.assertRaises(AssertionError):d.assets(before['world'],fresh,cross_entry=True)
    def test_directed_pair_current_c2_and2600_no_quote_fabrication(self):
        s,b=queried();result=d.query_result(s,b);self.assertTrue(result['eligible']);self.assertEqual(result['candidate']['fee'],2600)
        for kind in ('tax','fee','source','binding','epoch','rate_type'):
            a=deepcopy(s)
            if kind=='tax':a['pet_synthesis_service']['service']['tax_ratio_raw']=99
            if kind=='fee':a['pet_synthesis_service']['candidate']['fee']=3300
            if kind=='source':a['world']['pets']['1:1']['generation']+=1
            if kind=='binding':a['pet_synthesis_service']['result']['sub_generation']+=1
            if kind=='epoch':a['epoch']+=1
            if kind=='rate_type':a['pet_synthesis_service']['result']['effective_rate']=True
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.query_result(a,b)
        for rate in (0,255):
            a,b=queried(rate);self.assertFalse(d.query_result(a,b)['eligible'])
    def test_passive_bc_bd_only_actual_contiguous_ledger(self):
        b=state();a=deepcopy(b);l=life(b);rows=[event(l,a,struct.pack('<BBBH',0xbd,0,10,130))]
        self.assertEqual(d.pet_ledger(b,a,rows)['0:0']['hp'],130)
        with self.assertRaises(AssertionError):d.pet_ledger(b,a,[])
        rows[0]['revision']+=1
        with self.assertRaises(AssertionError):d.pet_ledger(b,a,rows)
    def test_budget_forbids_a0_quest_pickup_battle_and_unknown_replay(self):
        for path in ('/api/pets/synthesis/execute','/api/attack','/api/core/pickup','/api/npc/open','/api/quests/action','/api/shop/buy'):
            with self.assertRaises(AssertionError):d.Budget().claim(path,{},{})
        b=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.SCROLL):b.claim(path,{},{})
        b.poisoned=True
        for path in (d.SCROLL,d.RECALL,d.MOVE,d.RESYNC):
            with self.assertRaises(AssertionError):b.claim(path,{},{})
        b.claim(d.LOGOUT,{},{});self.assertEqual(b.counts[d.SCROLL],1)
    def test_order_limits_close_ownership_resync_no_replay(self):
        with self.assertRaises(AssertionError):d.Budget().claim(d.LOGOUT,{},{})
        b=d.Budget()
        for p in (d.LOGIN,d.SELECT,d.SCROLL,d.RECALL):b.claim(p,{},{})
        for _ in range(240):b.claim(d.MOVE,{},{})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{},{})
        b=d.Budget()
        for p in (d.LOGIN,d.SELECT,d.SCROLL,d.RECALL,d.OPEN,d.QUERY,d.CLOSE,d.RESYNC):b.claim(p,{},{})
        with self.assertRaises(AssertionError):b.claim(d.QUERY,{},{})
        b.claim(d.LOGOUT,{},{})
    def test_original_four_gate_metadata_and_occupied_endpoint(self):
        for name,(gate,box,target) in d.GATES.items():
            s=recalled()[1];s['world']['map']=name;c=s['world']['map_collision'];c.update(map=name,epoch=s['epoch']);c['flags_b64']=base64.b64encode(bytes(65536)).decode()
            meta=bytearray(131072);x,y=box[0],box[2];struct.pack_into('<H',meta,2*(x*256+y),gate);c['metadata_b64']=base64.b64encode(meta).decode()
            s['world']['entities']={};s['world']['drops']={};s['latest'][0].update(cell=[x-4,y],target=[x-4,y]);s['bridge_ms']=s['latest'][0]['received_ms']
            frozen=deepcopy(s);plan=d.navigation(s,[x,y],gate=gate);self.assertEqual(plan['target'],[x,y]);self.assertEqual(s,frozen)
            s['world']['drops']={'1':dict(cell=[x,y])};plan=d.navigation(s,[x,y],gate=gate);self.assertNotEqual(plan['target'],[x,y])
    def test_real023_route_start_without_cache_or_pet_motion_assumption(self):
        s=state();frozen=deepcopy(s);gate,box,_=d.GATES['023'];p=d.navigation(s,[box[0],box[2]],gate=gate)
        self.assertTrue(p['path']);self.assertTrue(p['request_path_from_reported']);self.assertEqual(s,frozen)
    def test_every_transition_requires_seven67_and44(self):
        s=recalled()[1];a=deepcopy(s);a['epoch']+=1;a['world']['map']='059';a['world']['map_collision'].update(map='059',epoch=a['epoch'],entry_generation=s['world']['map_collision']['entry_generation']+1)
        for code in (176,102,104,67,68):a['packet_counts']['zone:receive:'+str(code)]=s['packet_counts'].get('zone:receive:'+str(code),0)+1
        a['packet_counts']['zone:receive:103']+=7;a['packet_counts']['zone:send:105']+=1
        a['transitions']=[dict(epoch=a['epoch'],from_map='023',to_map='059',new_zone_connection=False)]
        self.assertEqual(d.transition(s,a)['to_map'],'059')
        for key in ('zone:receive:103','zone:receive:68'):
            b=deepcopy(a);b['packet_counts'][key]-=1
            with self.assertRaises(AssertionError):d.transition(s,b)
    def test_full_assets_across_entry_and_unexposed_owner_xp(self):
        s=state();r=deepcopy(s['world']);r['player']['experience']='24900';d.assets(r,s,cross_entry=True)
        with self.assertRaises(AssertionError):d.assets(r,s)
        for field in ('gold','hp','free_points'):
            a=deepcopy(s);a['world']['player'][field]+=1
            with self.assertRaises(AssertionError):d.assets(s['world'],a,cross_entry=True)
    def test_runtime_audit_accepts_actual_seven_pet_counts_and_single_actions(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.budget.counts={d.LOGIN:1,d.SELECT:1};r.audit(state())
            r.budget.counts[d.SCROLL]=1;r.audit(revived()[1])
            r.budget.counts[d.RECALL]=1;r.audit(recalled()[1])
            bad=recalled()[1];bad['packet_counts']['zone:send:160']=1
            with self.assertRaises(AssertionError):r.audit(bad)
            r.stage='synthesis_preview_cancel';r.report['status']='failed';r.save()
            self.assertEqual(d.read(Path(out)/'report.json')['failed_stage'],'synthesis_preview_cancel')
    def test_cleanup_withholds_foreign_context(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=r.attempt=300;r.current_map='023';r.retry=0;r.page=Mock();r.budget.counts={d.LOGIN:1,d.SELECT:1}
            s=state();s.update(epoch=301,retry=0);r.state=Mock(return_value=s)
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called();s['epoch']=300;s['world']['player']['name']='foreign'
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()
    def test_help_digest_offline_and_hash_dependencies(self):
        with patch.object(d.Run,'execute',side_effect=AssertionError('No browser')),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0);self.assertEqual(d.main(['--print-source-digest']),0)
            with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-core-revive-return-live'])
        h=d.hashes();self.assertTrue(set(d.PINS)|set(d.OWN)<=set(h));self.assertIn('gateway/pet_recall.py',h);self.assertIn('web/navigation.js',h)
    def test_preflight_fresh_epoch_and_lease_bind_without_guessing_assets(self):
        # This case exercises lease/epoch binding, not a mutable checkout. Keep
        # both reads of the frozen source deterministic during concurrent work.
        frozen_commit='a'*40;frozen_source={'fixture/source.py':'b'*64}
        with tempfile.TemporaryDirectory() as tmp,patch.object(d,'head',return_value=frozen_commit),patch.object(d,'hashes',return_value=frozen_source):
            directory=Path(tmp);s=state();terminal=d.read(d.ROOT/d.REPORT)['terminal_state'];terminal.update(epoch=301,retry=0);terminal['transport']['last_close']=None
            off=directory/'offline.json';off.write_text(json.dumps(terminal));leasefile=directory/'lease.json';commit=d.head();h=d.hashes()
            a=argparse.Namespace(max_seconds=1200,source_commit=commit,loaded_gateway_commit=commit,source_digest=d.digest(h),before_epoch=301,gateway_pid=123,exclusive_root_lease=True,
                offline_state=str(off),offline_state_sha256=d.sha(off),root_lease=str(leasefile),root_lease_sha256='')
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',source_commit=commit,loaded_gateway_commit=commit,source_digest=a.source_digest,
                gateway_pid=123,before_offline_epoch=301,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',baseline_report_sha256=d.PINS[d.REPORT],baseline_proof_sha256=d.PINS[d.PROOF],purpose='T664',expected_end='bounded')
            leasefile.write_text(json.dumps(lease));a.root_lease_sha256=d.sha(leasefile);_,ref=d.preflight(a);self.assertEqual(ref['player']['gold'],2827812)
            with patch.object(d,'head',return_value='c'*40),self.assertRaisesRegex(AssertionError,'Frozen loaded source differs'):d.preflight(a)
            with patch.object(d,'hashes',return_value={'fixture/source.py':'d'*64}),self.assertRaisesRegex(AssertionError,'Frozen loaded source differs'):d.preflight(a)
            a.before_epoch=302
            with self.assertRaises(AssertionError):d.preflight(a)


    def test_continuation_pins_failed_report_and_complete_consumed_baseline(self):
        s=d.continuation()
        self.assertEqual((s['epoch'],s['world']['map'],s['world']['player']['cell']),(293,'059',[30,64]))
        self.assertEqual(set(s['world']['pets']),{'1:'+str(i) for i in range(7)})
        self.assertEqual(s['world']['inventory']['pocket']['2']['count'],8)
        self.assertEqual(s['world']['pets']['1:1']['variant'],0)
        self.assertEqual(s['world']['pets']['1:6']['resource'],208)
        self.assertEqual(d.read(d.ROOT/d.CONT_REPORT)['status'],'failed')
        self.assertTrue(set(d.CONT_PINS)|{d.CONT_DOC}<=set(d.hashes()))
        with patch.object(d,'sha',return_value='changed'):
            with self.assertRaises(AssertionError):d.continuation()

    def test_continuation_budget_skips_completed_actions_without_count_seeding(self):
        b=d.Budget(continuation=True)
        for p in (d.LOGIN,d.SELECT,d.MOVE,d.MOVE,d.OPEN,d.QUERY,d.CLOSE,d.RESYNC,d.LOGOUT):b.claim(p,{},{})
        self.assertNotIn(d.SCROLL,b.counts);self.assertNotIn(d.RECALL,b.counts)
        self.assertEqual(b.counts[d.MOVE],2)
        for forbidden in (d.SCROLL,d.RECALL):
            b=d.Budget(continuation=True)
            for p in (d.LOGIN,d.SELECT):b.claim(p,{},{})
            with self.assertRaises(AssertionError):b.claim(forbidden,{},{})
            self.assertTrue(b.poisoned)
            with self.assertRaises(AssertionError):b.claim(d.MOVE,{},{})
            b.claim(d.LOGOUT,{},{})
        b=d.Budget(continuation=True)
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{},{})

    def test_continuation_run_audits_only_new_packets_and_never_inherits_events(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.args.continue_after_t664_actual01=True
            r=d.Run(r.args,{},d.continuation()['world'],Path(out))
            self.assertEqual(r.current_map,'059');self.assertEqual(r.report['tool'],'T666')
            self.assertEqual(r.budget.counts,{})
            self.assertEqual(r.report['events'],[]);self.assertFalse(r.report['revive_confirmed'])
            self.assertFalse(r.report['recall_confirmed']);self.assertFalse(r.unresolved())
            self.assertNotIn('revive',r.report);self.assertNotIn('recall',r.report)
            r.budget.counts={d.LOGIN:1,d.SELECT:1};r.audit(state())
            for direction,code in (('send',195),('send',140),('receive',164),('receive',83),('receive',142)):
                bad=state();bad['packet_counts']['zone:'+direction+':'+str(code)]=1
                with self.assertRaises(AssertionError):r.audit(bad)
            r.budget.counts[d.RECALL]=1
            with self.assertRaises(AssertionError):r.audit(state())
            r.state=Mock(side_effect=AssertionError('No state/browser access'))
            with self.assertRaises(AssertionError):r.operation(d.SCROLL)
            r.state.assert_not_called()

    def test_continuation_rejects_wrong_saved_assets_including_raw_pets(self):
        s=d.continuation();ref=deepcopy(s['world']);d.assets(ref,s,cross_entry=True)
        for field in ('gold','hp','free_points'):
            bad=deepcopy(s);bad['world']['player'][field]+=1
            with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)
        for count in (7,9):
            bad=deepcopy(s);bad['world']['inventory']['pocket']['2']['count']=count
            with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)
        bad=deepcopy(s);bad['world']['pets']['0:0']=bad['world']['pets'].pop('1:6')
        with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)
        bad=deepcopy(s);bad['world']['pets']['1:1']['variant']=1
        with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)
        bad=deepcopy(s);p=bad['world']['pets']['1:2'];raw=bytearray.fromhex(p['record_hex']);raw[20]^=1;p['record_hex']=raw.hex()
        with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)

    def test_continuation_initial_entry_rejects_old_map_cell_and_receipt(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.args.continue_after_t664_actual01=True
            s=d.continuation();r=d.Run(r.args,{},s['world'],Path(out));r.epoch=s['epoch']
            r.sync_events=Mock(side_effect=AssertionError('Do not reach browser before preimage guards'))
            for map_name,cell in (('023',[30,64]),):
                bad=deepcopy(s);bad['world']['map']=map_name;bad['world']['player']['cell']=cell
                bad['latest'][0].update(cell=cell,target=cell)
                with self.assertRaisesRegex(AssertionError,'Expected initial map'):r.entry(bad,initial=True)
            bad=deepcopy(s);bad['pet_revive_scroll_operation']={'prior_session':True}
            with self.assertRaisesRegex(AssertionError,'No historical receipts'):r.entry(bad,initial=True)
            bad=deepcopy(s);bad['world']['synthesis_techniques'][0]=1
            with self.assertRaisesRegex(AssertionError,'Continuation initial44'):r.entry(bad,initial=True)
            r.sync_events.assert_not_called()
            # Actual T666 fresh66 uses30,66 after prior unacknowledged transfer
            # showed30,64. Navigation must begin at the current server position.
            current=deepcopy(s);current['world']['player']['cell']=[30,66]
            current['latest'][0].update(cell=[30,66],target=[30,66])
            current['pet_revive_scroll_operation']=None
            with self.assertRaisesRegex(AssertionError,'Do not reach browser'):r.entry(current,initial=True)
            r.sync_events.assert_called_once()
            current['world']['map']='003';r.sync_events.reset_mock()
            with self.assertRaisesRegex(AssertionError,'Do not reach browser'):r.entry(current,initial=True)
            self.assertEqual(r.current_map,'003');r.sync_events.assert_called_once()

    def test_canvas_occlusion_replans_before_any_dispatch_with_finite_budget(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.center=Mock();r.page=Mock();r.page.evaluate.side_effect=[False,True]
            plans=[dict(target=[10,10]),dict(target=[11,10])]
            calls=[]
            def plan(s,goal,*,gate=None,excluded=()):
                calls.append(deepcopy(excluded));return plans[len(calls)-1]
            with patch.object(d,'navigation',side_effect=plan):
                self.assertEqual(r.navigation_plan({},[20,20],gate=101),plans[1])
            self.assertEqual(calls,[[],[[10,10]]]);self.assertEqual(r.report['requests'],[])
            r.page.evaluate.side_effect=None;r.page.evaluate.return_value=False
            with patch.object(d,'navigation',return_value=plans[0]) as nav:
                with self.assertRaisesRegex(AssertionError,'eight pre-dispatch'):r.navigation_plan({},[20,20])
                self.assertEqual(nav.call_count,8)
            self.assertEqual(r.report['requests'],[]);self.assertEqual(r.budget.counts,{})

    def test_only_proven_undispatched_pointer_may_retry(self):
        s=state();ui=dict(pending=0,liveReady=True,sameContext=True,selected=None)
        self.assertTrue(d.undispatched_pointer(s,deepcopy(s),3,3,None,ui,[]))
        self.assertFalse(d.undispatched_pointer(s,s,3,4,None,ui,[]))
        for key in ('zone:send:114','zone:receive:117'):
            bad=deepcopy(s);bad['packet_counts'][key]=bad['packet_counts'].get(key,0)+1
            self.assertFalse(d.undispatched_pointer(s,bad,3,3,None,ui,[]))
        for change in ('epoch','motion','gold','pending'):
            bad=deepcopy(s)
            if change=='epoch':bad['epoch']+=1
            elif change=='motion':bad['latest'][0]['target']=[1,1]
            elif change=='gold':bad['world']['player']['gold']-=1
            else:bad['pending']={'id':1}
            self.assertFalse(d.undispatched_pointer(s,bad,3,3,None,ui,[]))
        for key,value in (('pending',1),('liveReady',False),('sameContext',False)):
            self.assertFalse(d.undispatched_pointer(s,s,3,3,None,{**ui,key:value},[]))

    def test_continuation_recovery_does_not_require_or_accept_historical_receipts(self):
        for receipt_key in (None,'pet_revive_scroll_operation','pet_operation'):
            with self.subTest(receipt=receipt_key),tempfile.TemporaryDirectory() as out:
                r=run(out);r.args.continue_after_t664_actual01=True
                r=d.Run(r.args,{},d.continuation()['world'],Path(out));before=query_state();after=deepcopy(before)
                r.epoch=r.attempt=before['epoch'];r.retry=before['retry'];after['epoch']+=1;after['retry']+=1
                after['pet_synthesis_service'].update(service=None,pending=None,result=None,candidate=None,uncertain=False)
                after['pet_revive_scroll_operation']=None;after['world']['pet_operation']=None
                if receipt_key:
                    container=after['world'] if receipt_key=='pet_operation' else after
                    container[receipt_key]=dict(prior_session=True)
                r.state=Mock(return_value=before);r.inspect=lambda s:s;r.sync_events=Mock();r.snapshot=Mock()
                r.entry=Mock();r.panel=Mock();r.shot=Mock();r.page=Mock();r.wait_auth=Mock(return_value=(after,{}))
                def resync(*args):
                    r.armed=None;r.report['requests'].append(dict(path=d.RESYNC));return dict(resyncing=True,epoch=r.epoch)
                r.page.evaluate.side_effect=resync
                with patch.object(d,'saved_path',return_value=[after['world']['player']['cell']]):
                    if receipt_key:
                        with self.assertRaisesRegex(AssertionError,'Fresh gateway cannot inherit'):r.recover()
                    else:
                        r.recover();self.assertTrue(r.report['recovery_verified'])
                        self.assertNotIn('revive',r.report);self.assertNotIn('recall',r.report)

    def test_continuation_preflight_requires_explicit_matching_root_lease(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp);terminal=d.read(d.ROOT/d.CONT_CLOSE)['final_state']
            terminal['transport']['last_close']=None
            off=directory/'offline.json';off.write_text(json.dumps(terminal));leasefile=directory/'lease.json';commit=d.head();h=d.hashes()
            a=argparse.Namespace(max_seconds=1200,source_commit=commit,loaded_gateway_commit=commit,source_digest=d.digest(h),before_epoch=294,gateway_pid=123,exclusive_root_lease=True,
                offline_state=str(off),offline_state_sha256=d.sha(off),root_lease=str(leasefile),root_lease_sha256='',continue_after_t664_actual01=True)
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',source_commit=commit,loaded_gateway_commit=commit,source_digest=a.source_digest,
                gateway_pid=123,before_offline_epoch=294,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
                baseline_report_sha256=d.CONT_PINS[d.CONT_REPORT],baseline_proof_sha256=d.CONT_PINS[d.CONT_PROOF],purpose='T666',expected_end='bounded',
                continuation_mode='after_t664_actual01',continuation_bindings=d.CONT_PINS)
            leasefile.write_text(json.dumps(lease));a.root_lease_sha256=d.sha(leasefile)
            _,ref=d.preflight(a);self.assertEqual(ref['map'],'059');self.assertEqual(ref['inventory']['pocket']['2']['count'],8)
            for key in ('continuation_bindings','continuation_mode','baseline_report_sha256'):
                bad=deepcopy(lease);bad.pop(key);leasefile.write_text(json.dumps(bad));a.root_lease_sha256=d.sha(leasefile)
                with self.assertRaises(AssertionError):d.preflight(a)
            leasefile.write_text(json.dumps(lease));a.root_lease_sha256=d.sha(leasefile);a.continue_after_t664_actual01=False
            with self.assertRaises(AssertionError):d.preflight(a)


if __name__=='__main__':unittest.main()
