"""No new server samples: archived sources and explicit control-flow fixtures."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import gzip,hashlib,json,struct,unittest
from unittest.mock import patch
import fireball_growth_once as flow
from fireball_growth_assets import GrowthAssets,recovery_history
from fireball_growth_motion_ledger import MotionLedger
from test_fireball_growth_actual_replay import read_case

ROOT=Path(__file__).resolve().parents[2]


class RecoveryOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=ROOT/'docs/evidence/t1782-normal-recall22';b=(d/'report.json.gz').read_bytes()
        assert hashlib.sha256(b).hexdigest()==json.loads((d/'PINS.json').read_text())['report.json.gz']
        r=json.loads(gzip.decompress(b));cls.initial=next(s['state']for s in r['steps']if s['step']=='growth_before_close')

    def test_actual_low_source_is_only_noncombat_recovery_scope(self):
        s=deepcopy(self.initial)
        self.assertEqual(s['world']['pets']['1:1']['stats'][10:14],[91,29,211,62])
        self.assertIs(flow.fresh_scope(s,map_id='023',recovery_only=True),s)
        for options in ({},{'wounded023_growth':True},{'prepared_active':True},{'recall_only':True}):
            with self.subTest(options=options),self.assertRaises(AssertionError):flow.fresh_scope(s,map_id='023',**options)
        for patch_pet in ({'level':23},{'hp':0},{'variant':1},{'generation':True}):
            bad=deepcopy(s);bad['world']['pets']['1:1'].update(patch_pet)
            with self.assertRaises(AssertionError):flow.fresh_scope(bad,map_id='023',recovery_only=True)

    def test_asset_and_motion_modes_reject_attack_before_callbacks(self):
        # Scope guards can be exercised without pretending a new entry proof.
        assets=GrowthAssets.__new__(GrowthAssets);assets.recovery_only=True;assets.recall_only=False
        motion=MotionLedger.__new__(MotionLedger);motion.recovery_only=True;motion.recall_only=False
        for stage in ('before_attack','attack_prewrite','attack_observation','settled'):
            with self.assertRaisesRegex(AssertionError,'Recovery-only'):
                assets.check(stage,None,None,None,[],[])
            with self.assertRaisesRegex(AssertionError,'Recovery-only'):
                motion._stage(stage,None)

    def test_no_battle_history_keeps_damage_and_decrease(self):
        initial=self.initial;now=initial['bridge_ms'];epoch=initial['epoch']
        def row(body,t=1):return dict(epoch=epoch,received_ms=now+t,data=body.hex())
        hp=lambda value,t=1:row(bytes((0xbd,0,10))+value.to_bytes(2,'little'),t)
        result=recovery_history(initial,[hp(93)],None,None)
        self.assertEqual(result['final_stats'][10:12],[93,29])
        for rows in ([hp(90),hp(93,2)],[hp(212)],[row(bytes((0xbd,0,0,1,0)))],
                     [row(bytes((0xb6,0))+bytes(8))],[row(bytes((0xbe,))+bytes(4))],
                     [row(bytes((0xbc,0))+struct.pack('<14H',*initial['world']['pets']['1:1']['stats'])+b'\0')]):
            with self.subTest(rows=rows),self.assertRaises(AssertionError):recovery_history(initial,rows,None,None)
        owner=initial['world']['player']['entity_id']
        for identity in (owner,(3<<13)|owner):
            dead=bytes((0x6e,))+identity.to_bytes(2,'little')+bytes((1,))+bytes(7)
            with self.assertRaisesRegex(AssertionError,'death'):recovery_history(initial,[row(dead),hp(93,2)],None,None)
            hit=struct.pack('<BHHBHH',0x7c,(4<<13)|197,identity,0,1,0)
            with self.assertRaisesRegex(AssertionError,'damage'):recovery_history(initial,[row(hit),hp(93,2)],None,None)

    def test_real_summon_prefix_and_equal_BC_are_still_strict(self):
        r,rows,events=read_case('t1718-second-map023-growth');op=r['growth_cycles'][0]['summon']
        before=op['before'];initial=next(x['state']for x in r['steps']if x['step']=='growth_cycle_0_fresh_candidate_unvalidated')
        motion=MotionLedger(initial,rows,events,map_id='023',recovery_only=True)
        assets=GrowthAssets(initial,rows,events,entry_check=lambda *a:dict(archived_entry_trusted=True),motion_check=motion.check,map_id='023',recovery_only=True)
        assets.check('fresh',initial,initial,None,rows,events)
        body=op['body'];arm={k:v for k,v in body.items()if k!='request_id'}
        assets.check('before_summon',before,before,arm,rows,events)
        for c in r['business_prewrite_checks']:
            if c['kind']=='summon':assets.prewrite('summon',c['before'],c['body'],rows,events)
        d=next(v for v in r['dispatch_business']if v['kind']=='summon')
        motion.register('summon',d['before'],body,op['reply'],http_status=200)
        p=assets.check('summon',before,op['after'],body,rows,events)
        self.assertTrue(p['full_assets_verified'] and p['motion']['full_motion_verified'])

    def test_recovered_or_timed_out_always_recalls_without_scan(self):
        for full in (True,False):
            s=deepcopy(self.initial);now=[0];panels=[]
            class Page:
                def locator(self,selector):return SimpleNamespace(select_option=lambda value:None,text_content=lambda:'当前首空口袋槽 1')
                def wait_for_timeout(self,ms):
                    now[0]+=ms
                    if full:
                        pet=s['world']['pets']['0:0'];pet['hp']=pet['stats'][10]=211;pet['stats'][11]=62
                def evaluate(self,*args):raise AssertionError('Recovery must not scan targets')
            class Owned:
                page=Page()
                def __init__(self):self.report={'requests':[]}
                def state(self):return deepcopy(s)
                def save(self):pass
                def panel(self,name):panels.append(name)
                def click(self,selector,path,expected,**kwargs):
                    assert path in (flow.SUMMON,flow.RECALL)
                    summon=path==flow.SUMMON;body=dict(deepcopy(expected),request_id='synthetic-'+str(len(self.report['requests'])))
                    self.report['requests'].append(dict(path=path,body=body,http_status=200))
                    p=s['world']['pets'].pop('1:1'if summon else'0:0');p.update(storage=0 if summon else 1,slot=0 if summon else 1)
                    s['world']['pets']['0:0'if summon else'1:1']=p
                    s['world']['pet_operation']=dict(kind='pet_summon'if summon else'pet_recall',request_id=body['request_id'],epoch=s['epoch'],pocket_slot=1,active_slot=0,source_generation=body['expected_source']['generation'],status='confirmed')
                    return {'status':'pending'}
            x=Owned();hooks=SimpleNamespace(check=lambda *a:dict(full_assets_verified=True,motion=dict(full_motion_verified=True)),rows=lambda s:[],events=lambda s:[],settle=lambda *a:None,clock=lambda:now[0],wait_idle=lambda:None)
            with patch.object(flow,'ROOT_REVIEWED',True),patch.object(flow,'one_command',lambda *a:None),patch.object(flow.OwnedSession,'snapshot',lambda *a:a[-1]):
                result=flow.run_growth_once(x,hooks=hooks,enabled=True,map_id='023',recovery_only=True)
            self.assertEqual(panels,['pets','pets']);self.assertEqual(result['attack_count'],0)
            self.assertEqual([q['path']for q in x.report['requests']],[flow.SUMMON,flow.RECALL])
            self.assertEqual(result['passive_recovery_status'],'full_from_server'if full else'deadline_without_attack')
            self.assertEqual(now[0],1000 if full else 240000)


if __name__=='__main__':unittest.main()
