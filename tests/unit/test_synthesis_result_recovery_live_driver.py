"""T670 offline checks: immutable actual history and SYNTHETIC mutations/mocks.
No network, browser, server, SQL, shared cache, or additional synthesis.
"""
import _paths
import argparse
from copy import deepcopy
import contextlib
import hashlib
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_synthesis_result_recovery_live as d


def history():
    return [d.read(d.ROOT/p) for p in (d.REPORT,d.PROOF,d.RECOVERED,d.CLOSE)]+[d.d.raw_rows((d.ROOT/d.RAW).read_bytes())]


def args():
    return argparse.Namespace(before_epoch=309,source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest='b'*64,
        gateway_pid=123,root_lease_sha256='c'*64,offline_state_sha256='d'*64,max_seconds=600)


def fresh():
    s=d.read(d.ROOT/d.RECOVERED);s['epoch']=310;s['retry']=0
    s['world']['map_collision']['epoch']=310;s['pet_synthesis_operation']=None;s['pet_synthesis_operations']=[]
    s['pet_synthesis_service'].update(service=None,pending=None,result=None,candidate=None,uncertain=False)
    return s


def run(folder):return d.Run(args(),{},d.read(d.ROOT/d.RECOVERED),Path(folder))


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Offline T670: network prohibited'));p.start();self.addCleanup(p.stop)
    def test_actual_history_and_pins_without_upgrading_failed_receipt(self):
        s=d.baseline();self.assertEqual(s['world']['pets']['1:0']['equipment_slots'],1)
        self.assertEqual(s['pet_synthesis_operation']['status'],'conflict')
        self.assertEqual(s['world']['pets']['1:0']['hp'],0)
        self.assertEqual(d.d.core.techniques(s),d.TECHNIQUES)
    def test_historical_missing_or_reordered_packets_rejected(self):
        for i in range(5):
            h=history();indices=[j for j,r in enumerate(h[-1]) if r['epoch']==307 and r['data'][:2] in ('91','be','a3') or r['epoch']==307 and r['data'].startswith('6701000d01')]
            h[-1].pop(indices[i])
            with self.subTest(missing=i),self.assertRaises(AssertionError):d.historical_reference(*h)
        h=history();raw=h[-1];i=next(i for i,r in enumerate(raw) if r['data']=='9100');raw[i],raw[i+1]=raw[i+1],raw[i]
        with self.assertRaises(AssertionError):d.historical_reference(*h)
    def test_history_not_relabelled_as_confirmed_or_another_synthesis(self):
        for kind in ('passed','confirmed','proof','extra_A0','close_receipt','growth','equipment','gold','inventory','other_pet'):
            h=history();r,p,s,c,raw=h
            if kind=='passed':r['status']='passed'
            if kind=='confirmed':s['pet_synthesis_operation']['status']='confirmed'
            if kind=='proof':p['actual_A0_count']=2
            if kind=='extra_A0':r['requests'].append(deepcopy(r['requests'][-1]))
            if kind=='close_receipt':c['final_state']['pet_synthesis_operation']['status']='confirmed'
            if kind=='growth':s['world']['synthesis_techniques'][1]=3
            if kind=='equipment':s['world']['pets']['1:0']['equipment_items'][0]=1
            if kind=='gold':s['world']['player']['gold']+=1
            if kind=='inventory':s['world']['inventory']['pocket']['2']['count']-=1
            if kind=='other_pet':s['world']['pets']['1:6']['hp']-=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.historical_reference(*h)
    def test_exact_four_post_budget_and_poison_close(self):
        b=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.RESYNC,d.LOGOUT):b.claim(path,{}, {})
        for path in d.POSTS:
            with self.assertRaises(AssertionError):b.claim(path,{}, {})
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{})
        with self.assertRaises(AssertionError):b.claim(d.d.OPEN,{},{})
        with self.assertRaises(AssertionError):b.claim(d.RESYNC,{},{})
        b.claim(d.LOGOUT,{},{})
        for path in (d.SELECT,d.RESYNC,d.LOGOUT):
            with self.subTest(path=path),self.assertRaises(AssertionError):d.Budget().claim(path,{},{})
    def test_forbidden_economic_and_movement_posts(self):
        s=fresh()
        for path in (d.d.EXECUTE,d.d.OPEN,d.d.QUERY,d.d.CLOSE,d.d.MOVE,'/api/pets/revive/scroll','/api/pets/summon','/api/inventory/use'):
            with self.subTest(path=path),self.assertRaises(AssertionError):d.expected_post(path,s,310,{})
        self.assertEqual(d.expected_post(d.RESYNC,s,310,{}),{'epoch':310})
    def test_isolation_requires_no_current_or_historical_receipt(self):
        d.isolated(fresh())
        for field in ('service','candidate','result','pending','uncertain','receipt','operations'):
            s=fresh()
            if field=='receipt':s['pet_synthesis_operation']={'status':'conflict','prior_session':True}
            elif field=='operations':s['pet_synthesis_operations']=[{'status':'confirmed'}]
            else:s['pet_synthesis_service'][field]=True
            with self.subTest(field=field),self.assertRaises(AssertionError):d.isolated(s)
    def test_actual_entry_raw_is_complete_and_rejects_each_missing_asset_packet(self):
        s=d.read(d.ROOT/d.RECOVERED);raw=history()[-1]
        self.assertEqual(d.d.entry_raw(s,raw)['pet_count'],6)
        for code in ('66','67','68','44'):
            a=deepcopy(raw);i=next(i for i,x in enumerate(a) if x['epoch']==308 and x['data'].startswith(code));a.pop(i)
            with self.subTest(code=code),self.assertRaises(AssertionError):d.d.entry_raw(s,a)
    def test_no_replayed_packets_or_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);s=fresh()
            with patch.object(d.d.paid,'transport',return_value={'zone_connections':1,'handoffs':[]}):
                r.audit(s)
                for code in (0x91,0xbe,0xa3,0x9c,0xc2):
                    a=deepcopy(s);a['packet_counts']['zone:receive:'+str(code)]=1
                    with self.subTest(code=code),self.assertRaises(AssertionError):r.audit(a)
                for code in (0x72,0xa0,0xc1,0x9b,0xc3,0x8c,0x81):
                    a=deepcopy(s);a['packet_counts']['zone:send:'+str(code)]=1
                    with self.subTest(write=code),self.assertRaises(AssertionError):r.audit(a)
    def test_entry_uses_fresh66_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);s=fresh();s['world']['player']['cell']=[131,97]
            s['latest'][0].update(cell=[131,97],target=[131,97],position_valid=True);s['latest'][0].pop('request_id',None)
            # Synthetic coordinate mutation only. Entry raw validator has its own actual-packet test.
            r.sync_events=lambda x:None;r.inspect=lambda x:x;r.snapshot=lambda *x:None;r.view=lambda x:None;r.shot=lambda x:None
            r.report['events']=[dict(type='owner_pets',epoch=310,opcode=0x67,pets=s['world']['pets']) for _ in range(6)]
            with patch.object(d.d.q,'entry_events',return_value={}),patch.object(d.d.core,'technique_entry',return_value={}),patch.object(d.d,'current_raw',return_value=[]),patch.object(d.d,'entry_raw',return_value={'cell':[131,97]}):r.entry(s,initial=True)
            self.assertEqual(r.reference['player']['cell'],[131,97]);self.assertEqual(r.report['entries'][0]['raw']['cell'],[131,97])
    def test_mock_resync_no_receipt_or_business_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);before=fresh();after=deepcopy(before);after['epoch']=311;after['retry']=1
            r.inspect=lambda x:x;r.state=lambda:before;r.sync_events=lambda x:None;r.snapshot=lambda *x:None
            r.entry=lambda x:None;r.display=lambda x:None;r.wait_auth=lambda **kw:(after,{'accepted':True});r.page=Mock()
            def dispatch(*x):r.armed=None;r.report['requests'].append({'path':d.RESYNC});return {'resyncing':True,'epoch':310}
            r.page.evaluate.side_effect=dispatch;r.recover();self.assertTrue(r.report['recovery_verified'])
            after['pet_synthesis_operation']={'status':'confirmed'};r.epoch=r.attempt=310;r.retry=0;r.report['requests']=[]
            with self.assertRaises(AssertionError):r.recover()
    def test_ownership_change_prevents_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.owned=True;s=fresh();s['epoch']=999;r.state=lambda:s;r.page=Mock()
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called();self.assertTrue(r.owned)
    def test_raw_prefix_append_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'raw';prefix=b'{"epoch":1,"received_ms":1,"data":"9100"}\n';p.write_bytes(prefix)
            a=args();a.raw_capture=str(p);a.raw_prefix_bytes=len(prefix);a.raw_prefix_sha256=hashlib.sha256(prefix).hexdigest()
            self.assertEqual(d.d.current_raw(a),[])
            p.write_bytes(prefix+b'{"epoch":310,"received_ms":2,"data":"4400"}\n');self.assertEqual(len(d.d.current_raw(a)),1)
            p.write_bytes(prefix[:-1]);
            with self.assertRaises(AssertionError):d.d.current_raw(a)
    def test_fresh_root_lease_preflight_and_changed_binding_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp).resolve();a=args();a.exclusive_root_lease=True
            a.offline_state=str(folder/'offline.json');a.root_lease=str(folder/'lease.json');a.raw_capture=str(folder/'raw')
            a.raw_prefix_bytes=0;a.raw_prefix_sha256=hashlib.sha256(b'').hexdigest();Path(a.raw_capture).write_bytes(b'')
            offline=d.read(d.ROOT/d.CLOSE)['final_state'];offline['pet_synthesis_operation']=None;offline['pet_synthesis_operations']=[]
            offline['retry']=0;offline['transport']['last_close']=None
            # Synthetic fresh gateway attestation, no connection or replay occurs.
            Path(a.offline_state).write_text(json.dumps(offline));a.offline_state_sha256=d.sha(Path(a.offline_state))
            a.source_digest=d.digest({})
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
                source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
                before_offline_epoch=309,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
                historical_evidence_sha256=d.PINS,raw_capture=a.raw_capture,raw_prefix_bytes=0,raw_prefix_sha256=a.raw_prefix_sha256,
                purpose='T670 synthetic offline unit only',expected_end='owned offline')
            def write_lease(value):
                Path(a.root_lease).write_text(json.dumps(value));a.root_lease_sha256=d.sha(Path(a.root_lease))
            write_lease(lease)
            with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                self.assertEqual(d.preflight(a)[1]['epoch'],308)
                for key in ('source_digest','gateway_pid','before_offline_epoch','historical_evidence_sha256','raw_prefix_bytes'):
                    bad=deepcopy(lease);bad[key]=None;write_lease(bad)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(a)
                write_lease(lease);a.before_epoch=308
                with self.assertRaises(AssertionError):d.preflight(a)
                a.before_epoch=309;offline['pet_synthesis_operation']={'status':'conflict','prior_session':True}
                Path(a.offline_state).write_text(json.dumps(offline));a.offline_state_sha256=d.sha(Path(a.offline_state))
                with self.assertRaises(AssertionError):d.preflight(a)
    def test_normal_display_reads_real_fields_without_any_post(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);s=fresh();pet=s['world']['pets']['1:0'];r.inspect=lambda x:x;r.state=lambda:s
            r.panel=lambda x:None;r.shot=lambda x:None;r.snapshot=lambda *x:None;r.page=Mock()
            labels={'#pet-detail':f"{pet['name']} · Lv.16 · HP 0/116 累计经验：23569 · 本级基线：23569 · 下级阈值：30753",
                '#pet-pocket-grid [data-slot="1"]':'槽 1 空槽','#pet-pocket-count':'宠物口袋 6/20'}
            def locator(selector):
                node=Mock();node.inner_text.return_value=labels.get(selector,f"槽 0 · {pet['name']} · 等级 16")
                node.input_value.return_value='';node.is_disabled.return_value=True;node.evaluate.return_value=False
                return node
            r.page.locator.side_effect=locator;r.page.evaluate.return_value={'pet':pet,'source':pet,'choices':{}}
            r.display('synthetic_mock');self.assertTrue(r.report['result_display_verified']);self.assertEqual(r.report['requests'],[])
            row=r.report['displays'][0];self.assertEqual(row['server_pet'],pet)
            self.assertFalse(row['synthesis_options']['main']['option_disabled']);self.assertTrue(row['synthesis_options']['main']['control_disabled'])
            r.page.evaluate.return_value={'pet':pet,'source':None,'choices':{}}
            with self.assertRaises(AssertionError):r.display('synthetic_bad_source')
    def test_help_digest_offline(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ex:d.main(['--help'])
            self.assertEqual(ex.exception.code,0);self.assertEqual(d.main(['--print-source-digest']),0)
        with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-result-recovery-live'])


if __name__=='__main__':unittest.main()
