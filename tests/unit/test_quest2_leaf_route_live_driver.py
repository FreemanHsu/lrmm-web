"""Finite offline deltas for T612; no browser/network/config access."""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_quest2_leaf_route_live as d


def state():
    r=d.read(ROOT/d.REPORT);s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s.update(epoch=205,retry=0);s['world']['map_collision'].update(epoch=205)
    s['transport'].update(last_close=None,handoffs=[],zone_connections=1)
    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if ':send:' not in k and k not in ('zone:receive:117',)}
    s['packet_counts'].update({'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,
        'manager:send:2':1,'manager:send:6':1,'zone:send:100':1,'zone:send:105':1})
    return s


def gate(s,b1):
    a=deepcopy(s);a['epoch']+=1;target=d.GATES[s['world']['map']][2];a['world']['map']=target
    a['world']['map_collision'].update(map=target,epoch=a['epoch'],entry_generation=s['world']['map_collision']['entry_generation']+1)
    a['world']['player']['cell']=[30,80];a['latest'][0].update(cell=[30,80],target=[30,80])
    for k,n in {'zone:receive:176':1,'zone:receive:177':b1,'zone:receive:102':1,'zone:receive:104':1,
        'zone:receive:67':1,'zone:receive:103':6,'zone:send:105':1,'zone:send:100':b1,'zone:receive:101':b1}.items():
        a['packet_counts'][k]=a['packet_counts'].get(k,0)+n
    t=a['transport']
    if b1:
        old=t['zone_port'];t['zone_port']=20167 if old==20168 else 20168;t['zone_connections']+=1
        t['handoffs'].append(dict(from_port=old,to_port=t['zone_port'],received_ms=100+a['epoch'],authenticated_ms=101+a['epoch']))
    a['transitions'].append(dict(epoch=a['epoch'],from_map=s['world']['map'],to_map=target,new_zone_connection=bool(b1)))
    return a


def entry_events(s):
    p=s['world']['player'];return [dict(row,epoch=s['epoch']) for row in (
        dict(type='entry',map=s['world']['map'],cell=p['cell'],entity_id=p['entity_id']),
        dict(type='protocol',role='zone',direction='receive',opcode=102),
        dict(type='inventory',inventory=deepcopy(s['world']['inventory'])),
        dict(type='quests_state',quests=deepcopy(s['world']['quests']),complete=True))]


def run(out):
    a=argparse.Namespace(before_epoch=204,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))


def pet_change(s,offset):
    row=s['world']['pets']['1:0'];raw=bytearray.fromhex(row['record_hex']);raw[offset]^=1
    parsed=d.q.PetView.from_packet(b'\x67'+raw).public()
    s['world']['pets']['1:0']=dict(parsed['view'],generation=row['generation']+1,origin=parsed['origin'],
        projection_revision=parsed['revision'],provenance=parsed['provenance'],stats_current=parsed['stats_current'],
        record_hex=raw.hex(),raw_hash=parsed['origin']['raw_hash'])


class LeafRouteTests(unittest.TestCase):
    def test_actual_accepted_baseline_and_all_four_route_branches(self):
        reference=d.historical();self.assertEqual(reference['player']['cell'],[113,87]);self.assertEqual(len(reference['inventory']['pocket']),13)
        for first in (0,1):
            for second in (0,1):
                a=state();d.audit(a,moves=0,gates=0)
                for gates,b1 in enumerate((first,second),1):
                    b=gate(a,b1);self.assertEqual(d.transition(a,b)['b1'],b1)
                    d.assets(reference,b,cross_entry=True);d.audit(b,moves=0,gates=gates);a=b
                self.assertEqual(a['transport']['zone_connections'],1+first+second)
    def test_b1_unknown_auth_port_counts_map_and_retry_rejected(self):
        a=state();b=gate(a,1)
        for mutate in (lambda s:s['transport']['handoffs'][-1].update(from_port=20167),
            lambda s:s['transport']['handoffs'][-1].update(authenticated_ms=0),
            lambda s:s['transport'].update(zone_port=12345),lambda s:s.update(retry=1),
            lambda s:s['world'].update(map='023'),lambda s:s['packet_counts'].update({'zone:receive:176':0}),
            lambda s:s['packet_counts'].update({'zone:send:100':1}),
            lambda s:s['packet_counts'].update({'zone:receive:101':1}),
            lambda s:s['packet_counts'].update({'zone:receive:177':2})):
            bad=deepcopy(b);mutate(bad)
            with self.assertRaises(AssertionError):d.transition(a,bad)
        b=gate(a,0);b['packet_counts']['zone:send:100']+=1
        with self.assertRaises(AssertionError):d.transition(a,b)
    def test_t373_all_assets_strict_inside_entry_and_entry_evidence(self):
        ref=d.historical();s=state();pet_change(s,96);d.assets(ref,s,cross_entry=True)
        with self.assertRaises(AssertionError):d.assets(ref,s)
        for offset in (95,100):
            bad=state();pet_change(bad,offset)
            with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)
        for missing in range(4):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.page=Mock();r.collect=Mock();r.view=Mock();r.shot=Mock();r.report['events']=entry_events(s);r.report['events'].pop(missing)
                with self.assertRaises(AssertionError):r.entry(s,initial=True)
                self.assertEqual(r.reference['pets'],ref['pets'])
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.collect=Mock();r.view=Mock();r.shot=Mock();r.report['events']=entry_events(s)
            r.entry(s,initial=True);self.assertEqual(r.reference['pets'],s['world']['pets'])
            pet_change(s,96)
            with self.assertRaises(AssertionError):r.inspect(s)
        for mutate in (lambda s:s['world']['inventory']['pocket']['0'].update(count=999),
            lambda s:s['world']['player'].update(gold=0),lambda s:s['world']['quests'].update({'2':2}),
            lambda s:s['world']['pets']['1:0'].update(hp=1)):
            bad=state();mutate(bad)
            with self.assertRaises(AssertionError):d.assets(ref,bad,cross_entry=True)
    def test_real_metadata_holes_and_both_native_paths(self):
        for name,bounds in [('017',[193,204,24,27]),('059',[25,26,62,71])]:
            s=state();s['world']['map']=name;s['world']['map_collision']['map']=name
            c=s['world']['map_collision'];c['flags_b64']=base64.b64encode(bytes(65536)).decode()
            meta=bytearray(131072);target=[bounds[0],bounds[2]];index=2*(target[0]*256+target[1]);meta[index:index+2]=b'\x65\0'
            # A different gate cannot be traversed; rectangular holes are not candidates.
            meta[2*((target[0]+1)*256+target[1]):2*((target[0]+1)*256+target[1])+2]=b'\x66\0'
            c['metadata_b64']=base64.b64encode(meta).decode();start=[target[0]+3,target[1]+4]
            s['latest'][0].update(cell=start,target=start);s['bridge_ms']=s['latest'][0]['received_ms']
            plan=d.navigation(s,target,gate=101);self.assertEqual(plan['target'],target)
            self.assertLessEqual(len(plan['path']),17);self.assertLessEqual(len(plan['request_path_from_reported']),49)
            meta[index:index+2]=b'\0\0';c['metadata_b64']=base64.b64encode(meta).decode()
            with self.assertRaises(subprocess.CalledProcessError):d.navigation(s,target,gate=101)
    def test_actual75_no_simulation_ack_and_finite_write_budget(self):
        s=state();a=deepcopy(s);result=dict(request_id=1,epoch=205)
        a['latest'][0].update(request_id=1,target=[114,87],received_ms=s['latest'][0]['received_ms']+1)
        a['packet_counts']['zone:receive:117']=1;d.movement(s,a,[114,87],result)
        a['packet_counts']['zone:receive:117']=0
        with self.assertRaises(AssertionError):d.movement(s,a,[114,87],result)
        b=d.Budget();claim=lambda p:b.claim(p,{},{});claim(d.LOGIN);claim(d.SELECT)
        for _ in range(160):claim(d.MOVE)
        with self.assertRaises(AssertionError):claim(d.MOVE)
        claim(d.LOGOUT)
        b=d.Budget();claim(d.LOGIN);claim(d.SELECT);claim(d.RESYNC)
        with self.assertRaises(AssertionError):claim(d.MOVE)
        for p in (d.q.OPEN,d.q.ACTION,'/api/combat/attack','/api/pets/summon'):
            with self.assertRaises(AssertionError):d.expected_post(p,s,205,{})
    def test_recovery_original_attempt205_not_public207_and_no_replay(self):
        for hops in ((0,0),(1,0),(0,1),(1,1)):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=gate(gate(state(),hops[0]),hops[1]);r.epoch=207;r.current_map='023';r.gates=2;r.entry_pending=False
                r.state=Mock(return_value=s);r.page=Mock();r.collect=Mock();r.entry=Mock()
                new=deepcopy(s);new.update(epoch=208,retry=1);new['world']['map_collision'].update(epoch=208,entry_generation=s['world']['map_collision']['entry_generation']+1)
                close=dict(epoch=205,complete=True,roles=['login','manager']+['zone']*(1+sum(hops)))
                new['transport'].update(last_close=close,handoffs=[],zone_connections=1)
                def resync(*args):r.armed=None;r.report['requests'].append(dict(path=d.RESYNC));return dict(resyncing=True,epoch=207)
                r.report['views']=[dict(epoch=208,map='023',pending=0)]
                r.page.evaluate.side_effect=resync;r.wait=Mock(return_value=new);r.recover()
                self.assertEqual((r.attempt,r.epoch,r.retry),(208,208,1));self.assertEqual(r.report['recovery']['prior_connection_close'],close)
                r.page.evaluate.assert_called_once()
    def test_cleanup_authentic_b1_close_attempt_not_public_and_foreign_hold(self):
        for count in (0,1,2):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=gate(gate(state(),int(count>0)),int(count>1));r.epoch=207;r.gates=2;r.current_map='023';r.owned=True
                r.budget.counts={d.LOGIN:1,d.SELECT:1};r.state=Mock(return_value=s);r.page=Mock()
                terminal=d.read(ROOT/d.OFFLINE);terminal.update(epoch=208,retry=0)
                terminal['transport']['last_close']=dict(epoch=205,complete=True,roles=['login','manager']+['zone']*(1+count))
                r.wait=Mock(return_value=terminal);r.cleanup();self.assertFalse(r.owned)
                self.assertEqual(r.report['close_identity']['attempt'],205);r.page.evaluate.assert_called_once()
        for mutate in (lambda s:s.update(retry=1),lambda s:s['world']['player'].update(name='foreign'),
            lambda s:s['transport']['handoffs'][-1].update(authenticated_ms=0),lambda s:s['packet_counts'].update({'zone:receive:177':2})):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=gate(state(),1);mutate(s);r.epoch=206;r.current_map='059';r.owned=True;r.state=Mock(return_value=s);r.page=Mock()
                with self.assertRaises(AssertionError):r.cleanup()
                r.page.evaluate.assert_not_called()
    def test_wait_old_entry_strict_and_no_new_unknown_map(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.entry_pending=False;r.recover_pending=True;r.page=Mock();r.state=Mock(return_value=s)
            pet_change(s,96)
            with self.assertRaises(AssertionError):r.wait(lambda s:True)
            s['epoch']+=1;s['retry']+=1;self.assertEqual(r.wait(lambda s:True),s)
            s['world']['map']='003'
            with self.assertRaises(AssertionError):r.wait(lambda s:True)
    def test_preflight_freeze_204_lease(self):
        with tempfile.TemporaryDirectory() as out:
            current=d.head();source=d.hashes();lease=Path(out)/'lease.json'
            lease.write_text(json.dumps(dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
                loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=204,offline_state_sha256=d.PINS[d.OFFLINE],
                account_ref='configured test account (not emitted)',purpose='T612 offline fixture',expected_end='fixture')))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(source),before_epoch=204,
                gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),offline_state_sha256=d.PINS[d.OFFLINE],root_lease=str(lease),root_lease_sha256=d.sha(lease))
            d.preflight(a)
            for k,v in [('before_epoch',201),('gateway_pid',True),('source_digest','0'*64)]:
                bad=deepcopy(a);setattr(bad,k,v)
                with self.assertRaises(AssertionError):d.preflight(bad)


    def test_cancelled207_requires_exact_failed_login_and_root_cancel(self):
        self.assertEqual(d.cancelled_login_evidence(),d.CANCEL_PINS[d.CANCEL_OFFLINE])
        with patch.object(d,'sha',return_value='0'*64),self.assertRaises(AssertionError):d.cancelled_login_evidence()
        originals={p:d.read(ROOT/p) for p in d.CANCEL_PINS}
        changes=[(d.FAILED_REPORT,lambda r:r['budget']['counts'].update({d.SELECT:1})),
            (d.FAILED_REPORT,lambda r:r['terminal_state']['packet_counts'].update({'zone:send:100':1})),
            (d.CANCEL_PROOF,lambda r:r['body'].update(selection_id=4)),
            (d.CANCEL_OFFLINE,lambda r:r['transport']['last_close'].update(epoch=205)),
            (d.CANCEL_OFFLINE,lambda r:r['packet_counts'].update({'manager:send:6':1}))]
        for path,change in changes:
            rows=deepcopy(originals);change(rows[path])
            with patch.object(d,'read',side_effect=lambda p:rows[p.relative_to(ROOT).as_posix()]),self.assertRaises(AssertionError):
                d.cancelled_login_evidence()
    def test_preflight207_preserves_baseline_and_starts208_without_retry_permission(self):
        with tempfile.TemporaryDirectory() as out:
            current=d.head();source=d.hashes();lease=Path(out)/'lease.json';offline_sha=d.CANCEL_PINS[d.CANCEL_OFFLINE]
            lease.write_text(json.dumps(dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
                loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=207,offline_state_sha256=offline_sha,
                account_ref='configured test account (not emitted)',purpose='T612 cancelled-login followup',expected_end='fixture')))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(source),before_epoch=207,
                gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.CANCEL_OFFLINE),offline_state_sha256=offline_sha,
                root_lease=str(lease),root_lease_sha256=d.sha(lease))
            _,reference=d.preflight(a);self.assertEqual(reference,d.historical())
            r=d.Run(a,source,reference,Path(out));self.assertEqual((r.attempt,r.epoch,r.retry),(208,208,0))
            # normal() must accept fresh207, then stop before the mocked login dispatch.
            fresh=d.read(ROOT/d.CANCEL_OFFLINE);fresh.update(retry=0);fresh['transport']['last_close']=None
            r.page=Mock();r.state=Mock(return_value=fresh);r.click=Mock(side_effect=RuntimeError('stop before login'))
            with self.assertRaisesRegex(RuntimeError,'stop before login'):r.normal()
            self.assertEqual(r.report['steps'][-1]['step'],'fresh_gateway')
            retry=state();retry.update(epoch=208,retry=1);r.state=Mock(return_value=retry)
            with self.assertRaisesRegex(AssertionError,'Unexpected automatic recovery'):r.wait(lambda s:True)
            for key,value in [('before_epoch',206),('offline_state_sha256',d.PINS[d.OFFLINE])]:
                bad=deepcopy(a);setattr(bad,key,value)
                with self.assertRaises(AssertionError):d.preflight(bad)

if __name__=='__main__':unittest.main()
