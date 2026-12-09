"""Real shared session/Connection lock with synthetic28 packets; no network."""
import _paths
import hashlib,json,itertools,unittest
from copy import deepcopy
from unittest.mock import patch
import test_self_effect_session as fixture
from owner_speed_profiles import original_profile, classify_configuration
from owner_speed_verified import CONFIGURATION_EVIDENCE,CONFIGURATION_SHA256,profile as verified
from self_effect_profiles import profile as legacy_verified
from self_effect_candidates import original_profile as candidate
from self_evasion_session import SelfEvasionSession
from self_evasion_intent import SelfEffect
from skill_cast import self_effect_request

class OwnerSpeedConfiguration(unittest.TestCase):
    def test_current_three_rows_independent_pin_and_legacy_permission_unchanged(self):
        raw=(_paths.ROOT/CONFIGURATION_EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),CONFIGURATION_SHA256)
        r=json.loads(raw);self.assertTrue(r['complete']);self.assertTrue(r['console_logged_out'])
        self.assertEqual(len(r['rows']),3)
        for row in r['rows']:
            level=row[1];p=original_profile(28,level);c=p.configuration()
            data=dict(zip(('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime'),row[:8]))
            prop=dict(zip(('skillIndex','targetRangeClass','positiveEffect','effectIndex','effectingStat','maxLevel'),row[8:14]))
            self.assertEqual(row[14:20],[8,1,8,1,1,1]);self.assertEqual(row[-1],3)
            prop.update(targetClass='t1111110',pkTargetClass='t1111110',rquireUpdateType=row[20],learningGold=row[21],learningSP=row[22],upgradeType=row[23])
            self.assertEqual(c,dict(skill_data=data,skill_property=prop))
            self.assertEqual(classify_configuration(data,prop,data_count=row[18],property_count=row[19]),p)
            self.assertEqual(verified(28,level),p.session_parameters());self.assertIsNone(legacy_verified(28,level))
        for skill in (True,28.0,23,24,26,27,30):
            self.assertIsNone(candidate(skill,1));self.assertIsNone(verified(skill,1))
            with self.assertRaises(ValueError):self_effect_request(7,b'FAKE!',skill)

    def test_unknown_results_cannot_confirm_even_after_mp_and_effect(self):
        for raw in (0,14,255):
            op=SelfEffect('speed',7,0,mp=100,cost=70,effect=13,max_mp=100,skill=28,level=3)
            op.observe_alarm(dict(caster_kind=3,target_kind=3,target_id=7,skill=28,raw_result=raw),1)
            op.observe_stats({11:30},2)
            op.observe_effect(dict(kind=3,entity=7,action=0,effects=[dict(skill=28,effect=13)]),3)
            self.assertNotEqual(op.status,'confirmed')

class OwnerSpeedSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUpBase=fixture.SelfEffectSessionTests.asyncSetUpBase
    asyncTearDown=fixture.SelfEffectSessionTests.asyncTearDown
    receive=fixture.SelfEffectSessionTests.receive
    result=fixture.SelfEffectSessionTests.result
    mp=fixture.SelfEffectSessionTests.mp
    alarm=fixture.SelfEffectSessionTests.alarm
    effect=fixture.SelfEffectSessionTests.effect
    expire=fixture.SelfEffectSessionTests.expire
    queued=fixture.SelfEffectSessionTests.queued
    async def asyncSetUp(self):
        await fixture.SelfEffectSessionTests.asyncSetUp(self)
        del self.b._self_effect_profile # Production dispatch, independently verified28 provider.
        self.select(28,3)
    def select(self,skill,level):
        self.profile=candidate(skill,level)
        self.b.world['skills']=[dict(skill=skill,level=level,allocated_sp=63),dict(skill=6,level=5,allocated_sp=70)]
        self.obj=dict(epoch=self.b.epoch,request_id='speed-'+str(level),expected=dict(skill=skill,level=level,mp=self.b.world['player']['stats'][11]))
    async def submit(self,**changes):
        return await self.b.api_post('/api/skill/self-effect',self.obj|changes)
    async def test_three_levels_all_orders_require_triple_evidence_and_cache_one_write(self):
        for level in range(1,4):
            for order in itertools.permutations(('mp','alarm','effect')):
                self.b.world['player']['stats'][11]=100;self.b.skill_cooldown_until=0;self.select(28,level)
                self.obj['request_id']+='-'+'-'.join(order)
                with patch('bridge.now',return_value=10000):
                    await self.submit()
                    events=dict(mp=lambda:self.mp(100-self.profile.mp_cost),alarm=lambda:self.alarm(skill=28),effect=lambda:self.effect(skill=28,effect=13))
                    for i,k in enumerate(order):
                        await events[k]();self.assertEqual(self.result()['status'],'confirmed'if i==2 else'pending')
                    n=len(self.writes);self.assertEqual(await self.submit(),self.result());self.assertEqual(len(self.writes),n)
                    self.assertEqual(self.b.skill_cooldown_until,10000+self.profile.cooldown_ms)
                await self.effect(action=1,skill=28,effect=13)
        self.assertEqual(len(self.writes),18)
    async def test_both_opposition_slots_block_any_skill_and_empty_after45_allows(self):
        for slot in (12,13):
            for skill in (27,28,99):
                await self.effect(skill=skill,effect=slot)
                with self.assertRaisesRegex(ValueError,'效果槽'):await self.submit()
                await self.effect(action=1,skill=skill,effect=slot)
        self.assertEqual(self.frames,[]);await self.submit();self.assertEqual(len(self.writes),1)
    async def test_opposition_start_during_real_write_lock_is_zero98(self):
        lock,task=await self.queued();await self.effect(skill=27,effect=12);lock.release()
        self.assertEqual((await task)['status'],'unconfirmed');self.assertEqual(self.frames,[]);self.assertTrue(self.aborted)
    async def test_missing45_and_recovery66_never_complete_old_receipt(self):
        await self.submit();await self.mp(30);await self.alarm(skill=28);self.assertEqual(self.result()['status'],'pending')
        self.b.epoch+=1;self.b.world=deepcopy(self.b.world);self.b.world['player']['effects']=[dict(kind=28,slot=13)]
        self.b.reset_skill_entry();self.b.reset_skill_effect_entry()
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.world['skill_effects']['effects'],[dict(skill=28,effect=13)])
    async def test_wrong_alarm_and_end_before_late_mp_cannot_reopen(self):
        await self.submit();await self.alarm(skill=7);await self.effect(skill=28,effect=13)
        await self.effect(action=1,skill=28,effect=13);await self.mp(30);await self.alarm(skill=28)
        self.assertEqual(self.result()['status'],'confirmed');self.assertEqual(self.b.world['skill_effects']['effects'],[])
    async def test_config_unknown_duplicate_skill_and_http_target_are_zero_writes(self):
        self.assertEqual(len(self.b.self_effect_capability_view()['profiles']),29)
        with patch.object(self.b,'_self_effect_profile',return_value=None):
            with self.assertRaises(ValueError):await self.submit()
        for extra in ({'target':'self'},{'entity':7},{'profile':self.profile.session_parameters()}):
            with self.assertRaises(ValueError):await self.submit(**extra)
        self.b.world['skills'].append(dict(skill=28,level=3,allocated_sp=63))
        with self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.frames,[])
    async def test_shared_pending_blocks_existing_self_and_target_families(self):
        await self.submit()
        with self.assertRaises(ValueError):self.b.check_skill_idle()
        for path,body in [('/api/skill/self-evasion',self.obj|{'request_id':'other','expected':dict(skill=1,level=1,mp=100)}),('/api/skill/owner-bind',dict(epoch=self.b.epoch,request_id='other',expected=dict(skill=10,level=1,mp=100),target=dict(key='4:23',resource=1,entry_generation=1)))]:
            with self.assertRaises(ValueError):await self.b.api_post(path,body)
        self.assertEqual(len(self.writes),1)
