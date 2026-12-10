"""Archived775 entry is historical; new C7/recovery and page are offline models."""
from copy import copy, deepcopy
import gzip
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import pet_revive_all_flow as f
from live_owned_session import OwnedSession
from pet_lifecycle import PetLifecycle
from pet_revive_all_intent import PetReviveAllIntent


def fixture():
    s=deepcopy(f.baseline())
    raw=ROOT/'docs/evidence/t1103-delayed-f-actual01/actual/packets.ndjson.gz'
    rows=[json.loads(l) for l in gzip.open(raw,'rt')]
    rows=f.snapshot_rx_prefix(s,rows)
    s['world']['entities']={'5:4':dict(key='5:4',id=4,kind=5,resource=28,status=0,cell=[88,113])}
    s['pet_revive_capabilities']['28']['all_revive']=True
    s['pet_revive_all_operation']=None;s['pet_revive_all_operations']=[]
    return s,rows


def opened(s, rows):
    s=deepcopy(s);s['bridge_ms']+=10
    service=dict(service='pet_revive',npc=4,mode=0,tax_ratio_raw=100,resource=28,request_id='open-1',revision=1)
    targets=[]
    for slot in f.TARGETS:
        p=s['world']['pets'][f'1:{slot}']
        targets.append(dict(pocket_slot=slot,source_generation=p['generation'],level=38,
                            **f.quote(38,100),maximum_fee=22698))
    s['pet_revive_service']=dict(service=service,pending=None,uncertain=False,quotes=[],bulk_quote=dict(
        profile_id='pet-revive-all-verified-v1',targets=targets,quoted_total=17802,
        maximum_total_fee=45396,gold_before=s['world']['player']['gold'],affordable=True))
    s['packet_counts']['zone:send:155']=1;s['packet_counts']['zone:receive:156']=1
    capture=dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data='9c040064')
    return s,rows+[capture,deepcopy(capture)]


def paid(before, rows, *, partial=False):
    s=deepcopy(before);life=f.preparation_lifecycle(before,rows);snapshot=life.snapshot()
    body=dict(f.selection(before),request_id='bulk-1')
    pure=PetReviveAllIntent(body['request_id'],life,expected_pockets=[snapshot['records'].get(f'1:{i}')for i in range(20)],
        service=body['expected_service'],expected_service=body['expected_service'],quotes=body['expected_quotes'],
        maximum_total_fee=45396,gold=body['expected_gold'],sequence=100)
    raw=[];events=[];eid=before['last_event_id'];seq=100;gold=body['expected_gold']
    for slot in ((3,) if partial else f.TARGETS):
        for op in (0xbe,0xa4):
            seq+=1;s['bridge_ms']+=1;old=gold;prior=copy(life)
            if op==0xbe:gold-=8901;packet=struct.pack('<BI',op,gold)
            else:packet=bytes((op,slot));life.apply(packet,s['epoch'],seq)
            raw.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data=packet.hex()))
            eid+=1
            event=dict(id=eid,epoch=s['epoch'],type='gold' if op==0xbe else 'owner_pets',received_ms=s['bridge_ms'])
            if op==0xbe:event['gold']=gold
            else:event.update(opcode=op,sequence=seq,revision=life.snapshot()['revision'],pets=f._rows(life.snapshot()['records']))
            events.append(event)
            pure.observe(packet,prior,life,s['epoch'],seq,gold_before=old,gold_after=gold)
            eid+=1;events.append(dict(id=eid,epoch=s['epoch'],type='pet_revive_all_operation',operation=pure.public()))
    if partial:pure.finish_unconfirmed()
    s['world']['player']['gold']=gold;s['world']['pets']=f._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    s['pet_revive_all_operation']=pure.public();s['pet_revive_all_operations']=[pure.public()]
    s['last_event_id']=eid;s['packet_counts']['zone:send:199']=1
    s['packet_counts']['zone:receive:190']=s['packet_counts'].get('zone:receive:190',0)+(1 if partial else 2)
    s['packet_counts']['zone:receive:164']=s['packet_counts'].get('zone:receive:164',0)+(1 if partial else 2)
    return s,body,rows+raw,events


def recovered(before, prefix):
    s=deepcopy(before);s['epoch']+=1;s['entry_generation']+=1;s['retry']+=1;s['bridge_ms']+=100
    s['world']['map_collision'].update(epoch=s['epoch'],entry_generation=s['entry_generation'])
    life=PetLifecycle(s['epoch']);rows=[]
    for r in prefix:
        packet=bytearray.fromhex(r['data']);op=packet[0]
        if op in (0x9c,0xbe,0xa4):continue
        if op==0x66:struct.pack_into('<I',packet,27,s['world']['player']['gold'])
        if op==0x67:
            p=before['world']['pets'][f'1:{packet[2]}'];packet[31]=p['variant']
            struct.pack_into('<14H',packet,63,*p['stats'])
            packet[97:101]=b'\x00\x00\x00\x00'
            life.apply(bytes(packet),s['epoch'],len(life.snapshot()['records'])+1)
        rows.append(dict(r,epoch=s['epoch'],received_ms=s['bridge_ms'],data=packet.hex()))
    s['world']['pets']=f._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=6
    s['pet_revive_all_operation']=dict(before['pet_revive_all_operation'],prior_session=True);s['pet_revive_all_operations']=[]
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    s['pet_revive_service']=dict(service=None,pending=None,uncertain=False,quotes=[],bulk_quote=None)
    return s,rows


class Locator:
    def __init__(self,p,selector):self.p,self.selector=p,selector
    def select_option(self,value):self.p.selected=value
    def click(self):
        if self.selector=='#pet-revive-all-preview':self.p.previewed=True
        if self.selector=='#pet-revive-all-cancel':
            self.p.previewed=False
            if self.p.bad_cancel:self.p.x.report['requests'].append(dict(path='/unexpected',body={}))
    def inner_text(self):return '全部2只 当前预计17802 最高45396'
    def locator(self,value):return self
    def count(self):return 2


class Page:
    def __init__(self,x):self.x=x;self.previewed=False;self.bad_cancel=False
    def locator(self,s):return Locator(self,s)
    def evaluate(self,script,*args):
        if script=='()=>window.t1114Events':return deepcopy(self.x.events)
        if script=='()=>!window.t1114Overflow':return True
        return None
    def wait_for_function(self,*args,**kwargs):pass
    def reload(self,**kwargs):self.x.reload_count+=1
    def wait_for_timeout(self,*args):pass


class Session(OwnedSession):
    """Existing composition interface, entirely in memory with a temp RX file."""
    def __init__(self,path,*,partial=False):
        self.s,self.rows=fixture();self.entry_rows=deepcopy(self.rows);self.raw=path
        self.report=dict(requests=[],steps=[],errors=[]);self.events=[];self.page=Page(self)
        self.extra_sources=f.EXTRA;self.source=f.source_hashes(self.extra_sources)
        self.armed=None;self.partial=partial;self.boundaries=[];self.reload_count=0;self.reject=None
        self.flush()
    def flush(self):self.raw.write_text(''.join(json.dumps(r)+'\n'for r in self.rows))
    def save(self):pass
    def state(self):return deepcopy(self.s)
    def shot(self,label):pass
    def panel(self,name):pass
    def bulk_revive_boundary(self,stage,before,after):self.boundaries.append(stage);return stage!=self.reject
    def write(self,path,expected,action,*,fresh=False):
        action();body=deepcopy(expected)
        if path==f.OPEN:
            self.s,self.rows=opened(self.s,self.rows);body['request_id']='open-1'
        elif path==f.PAY:
            self.s,body,self.rows,self.events=paid(self.s,self.rows,partial=self.partial)
        elif path==f.CLOSE:self.s['pet_revive_service'].update(service=None,bulk_quote=None)
        elif path=='/api/resync':
            self.s,new=recovered(self.s,self.entry_rows);self.rows+=new
        else:raise AssertionError('Unexpected action')
        self.report['requests'].append(dict(path=path,body=body));self.flush();return {}
    def wait(self,predicate,timeout=40):
        if not predicate(self.s):raise AssertionError('Unknown result; no retry')
        return self.state()


class BulkFlowTests(unittest.TestCase):
    def test_historical_exact_final_step_and_entry_raws(self):
        s,rows=fixture();self.assertEqual(s['epoch'],775)
        proof=f.entry_proof(rows,s);self.assertEqual(proof['pets67'],6)
        self.assertEqual(f.asset_observation(s,s,s,historical=True)['differences'],[])
        for opcode in ('66','67','68','43','44','4a','46'):
            with self.subTest(opcode=opcode),self.assertRaises(AssertionError):
                f.entry_proof([r for r in rows if not r['data'].startswith(opcode)],s)

    def test_fresh_full_scope_quote_and_strict_types(self):
        s,rows=opened(*fixture());self.assertEqual(f.selection(s)['maximum_total_fee'],45396)
        edits=[lambda q:q['world'].update(map='023'),lambda q:q['world']['player'].update(name='other'),
               lambda q:q['world']['pets']['1:0'].update(variant=1),lambda q:q['world']['pets']['1:3'].update(level=35),
               lambda q:q['world']['pets'].pop('1:5'),lambda q:q['pet_revive_service']['bulk_quote'].update(affordable=1),
               lambda q:q['pet_revive_service']['bulk_quote']['targets'][0].update(fee=8901.0),
               lambda q:q['pet_revive_service']['bulk_quote']['targets'].pop(),lambda q:q['world']['player'].update(gold=45395)]
        for edit in edits:
            q=deepcopy(s);edit(q)
            with self.assertRaises(AssertionError):f.selection(q)

    def test_actual779_double_capture_requires_one_independent_response(self):
        # Actual01 rows43/44: one accepted9C, two synchronous capture writers.
        before,prefix=fixture();before['epoch']=779;before['bridge_ms']=2287411228.8955
        before['world']['map_collision']['epoch']=779
        merchant=before['world']['entities'].pop('5:4');merchant.update(id=6,key='5:6')
        before['world']['entities']['5:6']=merchant
        after,_=opened(before,[]);after['bridge_ms']=2287411740.18875
        after['pet_revive_service']['service']['npc']=6
        row=dict(epoch=779,received_ms=2287411690.968,data='9c060064')
        rows=[row,deepcopy(row)];original=deepcopy(rows)
        proof=f.service_reply_proof(before,after,rows)
        self.assertEqual(proof['capture_rows'],rows);self.assertEqual(rows,original)
        self.assertEqual(proof['packet_count_deltas'],{'zone:send:155':1,'zone:receive:156':1})
        for key in ('zone:send:155','zone:receive:156'):
            for value in (0,2,True,1.0):
                bad=deepcopy(after);bad['packet_counts'][key]=value
                with self.subTest(key=key,value=value),self.assertRaises(AssertionError):
                    f.service_reply_proof(before,bad,rows)
        changes=[dict(data='9c070064'),dict(received_ms=row['received_ms']+1),
                 dict(epoch=778),dict(role='zone'),dict(received_ms=True),dict(data='9C060064')]
        badrows=[rows[:1],rows+rows[:1],
                 [row,dict(epoch=779,received_ms=row['received_ms'],data='bd030b0f00'),rows[1]]]
        badrows += [[row,dict(row,**change)] for change in changes]
        badrows += [[dict(row,data='9c070064')]*2]
        for bad in badrows:
            with self.subTest(rows=bad),self.assertRaises(AssertionError):
                f.service_reply_proof(before,after,bad)

    def test_actual_style_two_pairs_and_sse_sequences_are_independent_evidence(self):
        before,rows=opened(*fixture());after,body,rows,events=paid(before,rows)
        proof=f.receipt_proof(before,after,body,rows,events)
        self.assertTrue(proof['ordered_raw_verified']);self.assertFalse(proof['raw_outbound_C7_captured'])
        self.assertEqual(proof['receipt']['targets'][0]['be_sequence'],101)
        self.assertEqual(f.asset_observation(before,before,after,revived=True,spent=17802)['differences'],[])
        # Read-after-snapshot suffix cannot become evidence for this frozen state.
        suffix=dict(rows[-1],received_ms=after['bridge_ms']+1,data='a403')
        f.receipt_proof(before,after,body,rows+[suffix],events)

    def test_missing_reversed_or_extra_original_pairs_and_bad_sse_fail(self):
        before,rows=opened(*fixture());after,body,rows,events=paid(before,rows)
        base=rows[:-4];pairs=rows[-4:]
        for bad in (base+pairs[:2],base+[pairs[1],pairs[0],*pairs[2:]],rows+[pairs[-1]],
                    [dict(r,epoch=r['epoch']-1) if r in pairs else r for r in rows]):
            with self.assertRaises(AssertionError):f.receipt_proof(before,after,body,bad,events)
        for kind in ('gold','owner_pets','pet_revive_all_operation'):
            with self.assertRaises(AssertionError):f.receipt_proof(before,after,body,rows,[e for e in events if e['type']!=kind])
        bad=deepcopy(after);bad['pet_revive_all_operation']['targets'][0]['be_sequence']=True
        with self.assertRaises(AssertionError):f.receipt_proof(before,bad,body,rows,events)

    def test_non_target_stats_identity_and_same_entry_raw_never_normalized(self):
        before,rows=opened(*fixture());after,body,rows,events=paid(before,rows)
        for key in ('1:0','1:3'):
            q=deepcopy(after);q['world']['pets'][key]['stats'][0]+=1
            with self.assertRaises(AssertionError):f.asset_observation(before,before,q,revived=True,spent=17802)
        q=deepcopy(after);raw=bytearray.fromhex(q['world']['pets']['1:0']['record_hex']);raw[96]^=1
        self.patch_raw(q,'1:0',raw)
        with self.assertRaises(AssertionError):f.asset_observation(before,before,q,revived=True,spent=17802)
        q=deepcopy(after);q['world']['player']['stats'][11]-=1
        with self.assertRaises(AssertionError):f.asset_observation(before,before,q,revived=True,spent=17802)

    @staticmethod
    def patch_raw(s,key,raw):
        import hashlib
        p=s['world']['pets'][key];p['record_hex']=raw.hex();p['raw_hash']=hashlib.sha256(raw).hexdigest()
        p['origin'].update(record_hex=p['record_hex'],raw_hash=p['raw_hash'])

    def test_recovered_a4_fields_and_only_96_to_99_exception(self):
        initial,prefix=fixture();before,rows=opened(initial,prefix);after,body,rows,events=paid(before,rows)
        new,newrows=recovered(after,prefix);f.entry_proof(newrows,new,revived=True)
        proof=f.asset_observation(initial,after,new,revived=True,spent=17802)
        self.assertTrue(proof['pet_wire_changes'])
        for offset in (0,30,82,92,100,119):
            q=deepcopy(new);raw=bytearray.fromhex(q['world']['pets']['1:3']['record_hex']);raw[offset]^=1
            self.patch_raw(q,'1:3',raw)
            with self.assertRaises((AssertionError,ValueError)):
                f.asset_observation(initial,after,q,revived=True,spent=17802)

    def test_budget_deadline_and_complete_memory_run_cancel_no_post(self):
        with tempfile.TemporaryDirectory() as d:
            x=Session(Path(d)/'rx');result=f.run(x,x.raw,0)
            self.assertEqual([r['path']for r in x.report['requests']],[f.OPEN,f.PAY,f.CLOSE,'/api/resync'])
            self.assertTrue(x.report['bulk_cancel_zero_POST']);self.assertTrue(x.report['bulk_hard_reload_zero_POST'])
            self.assertEqual(x.reload_count,1);self.assertEqual(result['epoch'],776)
            self.assertEqual(x.boundaries[-1],'before_close')
            self.assertFalse(any(r['path']=='/api/logout'for r in x.report['requests']))
            with self.assertRaises(AssertionError):f.run(x,x.raw,0)
        s,_=fixture()
        for opcode in (159,195,132,199):
            q=deepcopy(s);q['packet_counts']['zone:send:'+str(opcode)]=1
            with self.assertRaises(AssertionError):f.budget(q)
        with self.assertRaises(AssertionError):f.budget(s,moves=13)

    def test_boundary_cancel_and_partial_failure_never_continue_business(self):
        for mode in ('reject','cancel','partial','deadline'):
            with tempfile.TemporaryDirectory() as d:
                x=Session(Path(d)/'rx',partial=mode=='partial')
                if mode=='reject':x.reject='before_confirm'
                if mode=='cancel':x.page.bad_cancel=True
                clock=patch.object(f.time,'monotonic',side_effect=[0,601]) if mode=='deadline' else patch.object(f,'MAX_SECONDS',600)
                with clock,self.assertRaises(AssertionError):f.run(x,x.raw,0)
                paths=[r['path']for r in x.report['requests']]
                self.assertLessEqual(paths.count(f.PAY),1)
                self.assertNotIn('/api/resync',paths);self.assertNotIn(f.CLOSE,paths)
                if mode!='partial':self.assertNotIn(f.PAY,paths)
                else:self.assertEqual(x.report['steps'][-1]['step'],'bulk_result')

    def test_transient_owner_stats_or_sse_metadata_cannot_hide_in_equal_endpoints(self):
        before,rows=opened(*fixture());after,body,rows,events=paid(before,rows)
        bad=deepcopy(events)
        event=next(e for e in bad if e['type']=='pet_revive_all_operation')
        event['operation']['service_revision']+=1
        with self.assertRaises(AssertionError):f.receipt_proof(before,after,body,rows,bad)
        transient=[dict(epoch=before['epoch'],received_ms=before['bridge_ms']+1,data='bd030b0e00'),
                   dict(epoch=before['epoch'],received_ms=after['bridge_ms'],data='bd030b0f00')]
        with self.assertRaises(AssertionError):f.owner_stats_window(transient,before,after)
        q=deepcopy(after);q['packet_counts']['zone:receive:190']+=1
        with self.assertRaises(AssertionError):f.budget(q,opened=1,paid=1)

    def test_existing_approach_checks_after_twelfth_move_without_thirteenth(self):
        class Motion:
            def __init__(self):self.count=0;self.page=Page(self);self.s=dict(epoch=1,pending=None,latest=[dict(generation=1,position_valid=True)],world=dict(entities={}))
            def state(self):return self.s
            def write(self,path,body,action):
                self.count+=1;self.s['latest'][0].update(request_id=str(self.count),target=body['actors'][0]['target']);return dict(request_id=str(self.count))
            def wait(self,predicate,timeout):self.assertion=predicate(self.s);return self.s
            def snapshot(self,*args):pass
        x=Motion();checks=[]
        def check(s,count):
            checks.append(count)
            if count==12:s['world']['entities']={'x':dict(kind=5,resource=28,cell=[1,1])}
        def n(s,resource,near=False):return dict(cell=[1,1])
        with patch('live_owned_session.npc',side_effect=n),patch('live_owned_session.navigation',side_effect=lambda *a,**kw:dict(remaining_ms=0,target=[1,1])):
            result,count=OwnedSession.approach(x,28,[119,108],check,limit=12)
        self.assertEqual(count,12);self.assertEqual(x.count,12);self.assertEqual(checks[-1],12)


if __name__=='__main__':unittest.main()
