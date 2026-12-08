"""T851 offline boundaries; historical state is a shape fixture, never a live baseline."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/browser'))
sys.path.insert(0, str(ROOT / 'gateway'))
spec = importlib.util.spec_from_file_location('mp_live_driver', ROOT / 'tests/browser/test_mp_consumable_live.py')
driver = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver)


def state():
    report = json.loads((ROOT / 'docs/evidence/t836-stack-family-actual01/report.json').read_text())
    s = deepcopy(next(r['state'] for r in report['steps'] if r['step'] == 'fresh_entry'))
    s['world']['consumable_capabilities'] = {'profiles': [dict(profile_id=driver.DELAYED_PROFILE,
        item=4376, target=3, quantity=1, stat_index=11, stat='mp', maximum_stat='max_mp', amount=20, client_delay_ms=231)]}
    s['world']['consumable_delay_state'] = dict(profile_id='same-item-client-delay-v1', epoch=s['epoch'],
        blocked_ms=0, capacity_remaining_ms=0, remaining_ms={})
    s['shop_session'] = {'catalog': dict(npc=4, mode=0, tax_ratio=100,
        items=[dict(slot=10,kind=2,resource=4376,base_price=50)])}
    return s


def delta(item):
    return bytes((0x85,item['slot'],1)) + struct.pack('<HHBBIBB',item['item'],item['count'],
        item['option'],item['option_level'],item['duration'],item['synergy'],item['synergy_level'])


class DelayedDriverTests(unittest.TestCase):
    def test_fresh_capability_cannot_be_name_inference_or_old_profile(self):
        original=state();driver.delayed_state(original)
        for key,value in [('item',4373),('amount',600),('stat','hp'),('client_delay_ms',0),
                          ('client_delay_ms',True),('profile_id','ordinary-character-stat-zero-delay-v1')]:
            s=deepcopy(original);s['world']['consumable_capabilities']['profiles'][0][key]=value
            with self.assertRaises(AssertionError):driver.delayed_state(s)

    def test_delay_state_missing_bad_epoch_capacity_or_numeric_type_stops(self):
        for key,value in [('epoch',1),('blocked_ms',True),('capacity_remaining_ms',968),
                          ('remaining_ms',{'04376':1}),('remaining_ms',{'4376':-1}),('remaining_ms',[]),
                          ('profile_id','other')]:
            s=state();s['world']['consumable_delay_state'][key]=value
            with self.assertRaises(AssertionError):driver.delayed_state(s)
        s=state();del s['world']['consumable_delay_state']
        with self.assertRaises(AssertionError):driver.delayed_state(s)

    def test_fresh_price_and_first_empty_slot_not_historical_inventory(self):
        s=state();s['world']['inventory']['pocket'].pop('3')
        s['shop_session']['catalog']['items'][0]['base_price']=73
        row,total,item=driver.delayed_purchase(s)
        self.assertEqual((row['slot'],total,item['slot'],item['count']),(10,146,3,2))
        s['world']['player']['gold']=146;driver.delayed_purchase(s)
        s['world']['player']['gold']=145
        with self.assertRaises(AssertionError):driver.delayed_purchase(s)

    def test_existing_target_bad_catalog_and_over_budget_never_plan_purchase(self):
        for mutate in (
            lambda s:s['world']['inventory']['pocket'].update({'70':{'item':4376}}),
            lambda s:s['shop_session']['catalog'].update(tax_ratio=101),
            lambda s:s['shop_session']['catalog']['items'][0].update(base_price=501),
            lambda s:s['shop_session']['catalog']['items'][0].update(base_price=True),
            lambda s:s['shop_session']['catalog']['items'][0].update(resource=4373),
        ):
            s=state();mutate(s)
            with self.assertRaises(AssertionError):driver.delayed_purchase(s)

    def test_fresh_assets_allow_only_exact_target_and_gp_cost(self):
        s=state();reference=driver.stable_assets(s['world']);_,total,item=driver.delayed_purchase(s)
        s['world']['inventory']['pocket'][str(item['slot'])]=deepcopy(item)
        s['world']['player']['gold']-=total
        driver.assert_assets(reference,s,item=item,spent=total)
        for mutate in (
            lambda w:w['player'].update(gold=w['player']['gold']+1),
            lambda w:w['inventory']['pocket']['0'].update(count=99),
            lambda w:next(iter(w['pets'].values()))['stats'].__setitem__(11,1),
            lambda w:w.update(skill_points=w['skill_points']+1),
        ):
            bad=deepcopy(s);mutate(bad['world'])
            with self.assertRaises(AssertionError):driver.assert_assets(reference,bad,item=item,spent=total)

    def test_only_post_use85_and_owner_bd_can_prove_use_not68_or_bc(self):
        _,_,item=driver.delayed_purchase(state());after=dict(item,count=1)
        bd=bytes.fromhex('bd030b0f00');good=delta(after)
        driver.delayed_use_proof([good,bd],item,15)
        driver.delayed_use_proof([bd,good],item,15)
        for rows in ([good],[bd],[b'\x68',bd],[good,b'\xbc\x03'],
                     [delta(dict(after,count=2)),bd],[good,good,bd],
                     [good,bytes.fromhex('bd020b0f00')],[good,bytes.fromhex('bd030a0f00')]):
            with self.assertRaises(AssertionError):driver.delayed_use_proof(rows,item,15)

    def test_receipt_identity_epoch_and_both_evidence_required(self):
        _,_,item=driver.delayed_purchase(state())
        op=dict(status='confirmed',kind='use_stat',request_id='test',source_slot=item['slot'],
                item=item,profile_id=driver.DELAYED_PROFILE,stat_index=11,stat='mp',
                observed=dict(source=True,stat=True,value=15))
        driver.delayed_receipt(op,'test',4,item,15,actual_epoch=4)
        for key,value in [('status','unconfirmed'),('request_id','old'),('prior_session',True),
                          ('observed',dict(source=False,stat=True,value=15)),('source_slot',79)]:
            bad=deepcopy(op);bad[key]=value
            with self.assertRaises(AssertionError):driver.delayed_receipt(bad,'test',4,item,15,actual_epoch=4)

        for actual_epoch in (None,3,5):
            with self.assertRaises(AssertionError):driver.delayed_receipt(op,'test',4,item,15,actual_epoch=actual_epoch)

    def test_capture_uses_current_epoch_and_byte_offset(self):
        with TemporaryDirectory() as d:
            raw=Path(d)/'p';raw.write_text(json.dumps({'epoch':4,'data':'bd030b0f00'})+'\n')
            offset=raw.stat().st_size
            with raw.open('a') as f:
                f.write(json.dumps({'epoch':5,'data':'bd030b0f00'})+'\n')
            self.assertEqual(driver.delayed_packets(raw,offset,5),[bytes.fromhex('bd030b0f00')])
            self.assertEqual(driver.delayed_packets(raw,offset,4),[])

    def test_exact_zone_write_budget_and_zero_economic_recovery(self):
        s=state();before=deepcopy(s['packet_counts'])
        for opcode,n in [(114,2),(155,1),(157,1),(132,1)]:s['packet_counts']['zone:send:'+str(opcode)]=n
        driver.delayed_budget(before,s,moves=2,opened=1,bought=1,used=1)
        s['packet_counts']['zone:send:132']=2
        with self.assertRaises(AssertionError):driver.delayed_budget(before,s,moves=2,opened=1,bought=1,used=1)
        with self.assertRaises(AssertionError):driver.delayed_budget(before,s,recovered=True)
        driver.delayed_budget(before,state(),recovered=True)

    def test_http_budget_rejects_second_use_and_recovery_replay(self):
        paths=['/api/login','/api/characters/select','/api/move','/api/shop/open','/api/shop/buy',
               '/api/shop/close','/api/inventory/use-stat','/api/resync','/api/logout',
               '/api/login','/api/characters/select','/api/logout']
        driver.delayed_http([{'path':p} for p in paths])
        for extra in ['/api/inventory/use-stat','/api/shop/buy','/api/resync','/api/skill/self-heal']:
            with self.assertRaises(AssertionError):driver.delayed_http([{'path':p} for p in paths+[extra]])

    def test_old_default_still_requires_original_baseline(self):
        class Session:page=None
        with TemporaryDirectory() as d,patch.object(driver,'BASELINE',Path(d)/'missing'):
            with self.assertRaises(FileNotFoundError):driver.run(Session())

    def test_delayed_does_not_read_old_baseline(self):
        class ReachedPage(Exception):pass
        class Page:
            def goto(self,*a,**k):raise ReachedPage()
        class Session:page=Page()
        with TemporaryDirectory() as d,patch.object(driver,'BASELINE',Path(d)/'missing'):
            raw=Path(d)/'packets';raw.touch()
            with self.assertRaises(ReachedPage):driver.run(Session(),delayed=True,raw=raw)

    def test_help_and_missing_opt_in_have_no_browser_dependency(self):
        path=str(ROOT/'tests/browser/test_mp_consumable_live.py')
        result=subprocess.run([sys.executable,'-B',path,'--help'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0);self.assertIn('--delayed',result.stdout)
        result=subprocess.run([sys.executable,'-B',path,'--delayed'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('Explicit root-owned',result.stderr)


if __name__=='__main__':unittest.main()
