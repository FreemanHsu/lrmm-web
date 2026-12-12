"""T752 synthetic offline family checks; no lower-level live cast claim."""
import _paths
import asyncio
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import fireball_profiles as ball
import monster_stun_profiles as stun
from fireball_intent import Fireball
from monster_stun_intent import MonsterStun
from skill_cast import fireball_damage_alarm, fireball_request, monster_stun_request
from skill_packet_capture import skill_capture
import standalone
import test_monster_stun_session as fixture
from test_fireball_codec import packet

FAMILIES = ((8, ball, Fireball, (15,25,35,50,65), (5500,5000,4500,4000,3500)),
            (4, stun, MonsterStun, (40,50,60,70,80,90), (6000,6000,5500,6500,6000,6500)))
TARGET = dict(key='4:27', resource=89, entry_generation=1)


class TargetFamilyPureTests(unittest.TestCase):
    def test_exact_eleven_rows_pinned_to_current_and_original_evidence(self):
        root = Path(__file__).resolve().parents[2]
        raw = (root / ball.CONFIGURATION_EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), ball.CONFIGURATION_SHA256)
        self.assertEqual(ball.CONFIGURATION_SHA256, stun.CONFIGURATION_SHA256)
        report = json.loads(raw)
        self.assertTrue(report['complete']); self.assertTrue(report['console_logged_out'])
        self.assertEqual(report['rows'], report['expected_original'])
        self.assertEqual(len(report['rows']), 11)
        source = root / 'docs/evidence/t749-original-source/source.json'
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         '50a4ce9c185731af066cb05b479c783b60adc7d7fdf5a9ec4e549c9e850ad5e8')
        for row in report['rows']:
            module = ball if row[0] == 8 else stun
            p = module.profile(row[1])
            self.assertEqual((p['mp_cost'],p['max_distance'],p['cooldown_ms']), (row[2],row[3],row[7]))
            if row[0] == 4: self.assertEqual(p['duration_ms'], row[6])

    def test_every_level_mp_floor_adjacent_debit_and_profile_copy(self):
        for skill,module,cls,costs,cooldowns in FAMILIES:
            for level,cost in enumerate(costs,1):
                with self.subTest(skill=skill,level=level):
                    p = module.profile(level)
                    self.assertEqual(p['cooldown_ms'], cooldowns[level-1])
                    with self.assertRaises(ValueError): cls('x',TARGET,cost-1,0,profile=p)
                    pure = cls('x',TARGET,cost,0,profile=p)
                    p['mp_cost']=1;p['level']=99
                    self.assertEqual(pure.public()['expected']['cost'],cost)
                    self.assertEqual(pure.public()['level'],level)
                    pure.observe_owner_stats({11:cost+1},1)
                    pure.observe_owner_stats({11:0},2)
                    self.assertFalse(pure.public()['mp_observed'])
                    pure.observe_owner_stats({11:cost},3)
                    pure.observe_owner_stats({11:0},4)
                    alarm=dict(caster_kind=3,target_kind=4,target_id=27,skill=skill,raw_result=1,damage=3)
                    self.assertEqual(pure.observe_alarm(alarm,5),'confirmed')

    def test_internal_profile_strict_schema_and_unknown_levels(self):
        class Integer(int): pass
        for skill,module,cls,costs,_ in FAMILIES:
            for level in (None,True,False,1.0,'1',0,-1,len(costs)+1,Integer(1),[]):
                self.assertIsNone(module.profile(level))
            good=module.profile(1)
            invalid=[{},good|dict(level=True),good|dict(mp_cost=True),good|dict(mp_cost=999),
                     good|dict(extra=1),good|dict(target='self'),good|dict(cooldown_ms=1)]
            invalid += [{k:v for k,v in good.items() if k!=key} for key in good]
            for value in invalid:
                with self.assertRaises(ValueError): cls('x',TARGET,100,0,profile=value)
            self.assertEqual(module.profile(1),good)

    def test_all_fireball_levels_tail_only_success_and_never_98(self):
        for level in range(1,6):
            for result in range(256):
                raw=packet(result=result)
                parsed=fireball_damage_alarm(raw,level)
                captured=skill_capture(raw,fireball_level=level)
                self.assertEqual('damage' in parsed,result==1)
                self.assertEqual(captured['data'][-4:],raw.hex()[-4:] if result==1 else '0000')
            for raw in (packet(skill=4),packet(caster=2),packet(target=3)):
                self.assertNotIn('damage',fireball_damage_alarm(raw,level))
                self.assertEqual(skill_capture(raw,fireball_level=level)['data'][-4:],'0000')
            self.assertIsNone(skill_capture(fireball_request(27),fireball_level=level))
            self.assertIsNone(skill_capture(monster_stun_request(27),fireball_level=level))


class TargetFamilySessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.MonsterStunSessionTests.asyncSetUp(self)
        self.b._fireball_profile = standalone.StandaloneBridge._fireball_profile.__get__(self.b)
        self.skill=4

    asyncTearDown=fixture.MonsterStunSessionTests.asyncTearDown
    receive=fixture.MonsterStunSessionTests.receive
    entity=fixture.MonsterStunSessionTests.entity
    stop_monster=fixture.MonsterStunSessionTests.stop_monster
    result=fixture.MonsterStunSessionTests.result
    mp=fixture.MonsterStunSessionTests.mp
    queued=fixture.MonsterStunSessionTests.queued
    observation=fixture.MonsterStunSessionTests.observation
    end=fixture.MonsterStunSessionTests.end
    alarm=fixture.MonsterStunSessionTests.alarm

    def alarm_packet(self,**kwargs):
        return fixture.MonsterStunSessionTests.alarm_packet(self,**(dict(skill=self.skill)|kwargs))

    async def submit(self,**changes):
        return await self.b.api_post('/api/skill/'+('fireball' if self.skill==8 else 'monster-stun'),self.obj|changes)

    async def select(self,skill,level):
        self.skill=skill
        rows=deepcopy(self.b.world['skills'])
        for row in rows:
            if row['skill']==skill: row['level']=level
        await self.receive(bytes((0x4a,len(rows)))+b''.join(struct.pack('<BBH4x',r['skill'],r['level'],r['allocated_sp']) for r in rows))
        self.obj['expected']=dict(skill=skill,level=level,mp=100)
        self.profile=(ball if skill==8 else stun).profile(level)
        self.frames.clear()

    async def test_production_hooks_require_unique_actual_complete_level(self):
        for skill,module,_,costs,_ in FAMILIES:
            hook=getattr(self.b,'_'+('fireball' if skill==8 else 'monster_stun')+'_profile')
            for level in range(1,len(costs)+1):
                await self.select(skill,level)
                self.assertEqual(hook(),module.profile(level))
            rows=deepcopy(self.b.world['skills'])
            for value in (True,0,99,None):
                self.b.world['skills']=[dict(skill=skill,level=value)]
                self.assertIsNone(hook())
            self.b.world['skills']=[dict(skill=skill,level=1)]*2
            self.assertIsNone(hook())
            self.b.world['skills']=rows
            self.b.world['skills_snapshot_complete']=False
            self.assertIsNone(hook())
            self.b.world['skills_snapshot_complete']=True

    async def test_profile_mismatch_and_http_private_parameters_rejected(self):
        for skill,module,_,_,_ in FAMILIES:
            await self.select(skill,1)
            hook='_'+('fireball' if skill==8 else 'monster_stun')+'_profile'
            for p in (module.profile(2),module.profile(1)|dict(mp_cost=1),{}):
                with patch.object(self.b,hook,return_value=p),self.assertRaises(ValueError):await self.submit()
            for changes in (dict(expected=self.obj['expected']|dict(level=2)),dict(profile=module.profile(1)),dict(cost=1)):
                with self.assertRaises(ValueError):await self.submit(**changes)
            self.assertEqual(self.frames,[])

    async def test_low_fireball_capture_bound_to_current_operation_and_redacts_after_upgrade(self):
        await self.select(8,1)
        self.b.capture_packets=True
        journal=standalone.RUNTIME/'transition-packets.ndjson'
        await self.submit();await self.alarm(damage=23)
        records=[json.loads(line) for line in journal.read_text().splitlines()]
        self.assertEqual(records[-1]['data'][-4:],'1700')
        self.assertEqual(records[-1]['redactions'],[])
        await self.select(8,2);await self.alarm(damage=456)
        record=json.loads(journal.read_text().splitlines()[-1])
        self.assertEqual(record['data'][-4:],'0000')
        self.assertTrue(record['redactions'])
        self.assertEqual(self.entity()['hp'],77)
        self.assertEqual(self.result()['level'],1)
        self.assertEqual(self.result()['status'],'unconfirmed')



async def success(self,skill,level):
    await self.select(skill,level)
    await self.submit()
    self.assertEqual(len(self.frames),1)
    from protocol import crypt
    frame=self.frames[0]
    self.assertEqual(crypt(frame[3:],frame[2],self.b.client.zone.mix)[4:],
                     (fireball_request if skill==8 else monster_stun_request)(27))
    await self.mp(101)
    await self.mp(101-self.profile['mp_cost'])
    await self.alarm(damage=23)
    receipt=self.result()
    self.assertEqual((receipt['status'],receipt['level'],receipt['expected']['cost']),('confirmed',level,self.profile['mp_cost']))
    self.assertEqual(self.b.skill_cooldown_until,receipt['started_ms']+self.profile['cooldown_ms'])
    self.assertEqual(self.entity()['hp'],77 if skill==8 else 100)
    if skill==4:
        self.assertEqual(self.observation()['active_skills'],[4])
        await self.end(effect=99)
        self.assertEqual(self.observation()['ended_skills'],[4]);self.assertFalse(self.observation()['complete'])
    self.assertEqual(await self.submit(),receipt)

async def failure(self,skill,level,result):
    await self.select(skill,level);await self.submit();await self.alarm(result=result)
    receipt=self.result()
    clean_miss = skill == 8 and result == 0
    self.assertEqual(receipt['status'],'rejected' if clean_miss else 'unconfirmed')
    self.assertEqual(receipt['level'],level)
    self.assertEqual(self.b.skill_cooldown_until,receipt['started_ms']+self.profile['cooldown_ms'])
    self.assertNotIn('damage',receipt)
    self.assertEqual(bool(self.aborted), not clean_miss)

async def changed(self,skill,queued):
    await self.select(skill,1)
    if queued: lock,task=await self.queued()
    else: await self.submit()
    old=deepcopy(self.obj)
    await self.select(skill,2)
    if queued:
        lock.release();await task
    await self.mp(100-(ball if skill==8 else stun).profile(2)['mp_cost'])
    await self.alarm()
    receipt=self.result()
    self.assertEqual((receipt['status'],receipt['level'],receipt['expected']['cost']),
                     ('unconfirmed',1,(ball if skill==8 else stun).profile(1)['mp_cost']))
    self.assertFalse(receipt['mp_observed']);self.assertFalse(receipt['success_observed'])
    self.assertEqual(len(self.frames),0) # select clears previously sent frames
    self.assertEqual(self.entity()['hp'],100)
    self.assertIsNone(self.b.fireball_capture_level(self.alarm_packet(skill=8)))
    self.b.reset_skill_entry()
    with self.assertRaises(ValueError): await self.submit(request_id=old['request_id'])
    self.assertEqual(self.result()['level'],1)
    if skill==4:
        await self.end();self.assertFalse(self.observation()['complete'])
        self.assertFalse(self.result()['success_observed'])


async def recovered(self,skill):
    await self.select(skill,1);await self.submit();await self.alarm(damage=23)
    old=deepcopy(self.result())
    timer=self.timers.pop()
    self.b.epoch+=1
    self.b.world=deepcopy(self.b.world)
    self.b.reset_skill_entry()
    self.assertTrue(self.result()['prior_session'])
    self.assertEqual(self.result()['status'],'unconfirmed')
    await self.select(skill,2)
    await self.mp(100-(ball if skill==8 else stun).profile(2)['mp_cost'])
    await self.alarm(damage=23)
    if skill==4: await self.end()
    with patch(('fireball_session' if skill==8 else 'monster_stun_session')+'.REPLY_TIMEOUT',0):
        await timer
    result=self.result()
    self.assertEqual(result['level'],1)
    self.assertEqual(result['expected'],old['expected'])
    self.assertEqual(result['status'],'unconfirmed')
    self.assertFalse(result['mp_observed'])
    self.assertTrue(result['prior_session'])
    self.assertFalse(self.aborted)
    with self.assertRaises(ValueError):await self.submit(epoch=self.b.epoch)


def add_tests():
    for skill,module,_,costs,_ in FAMILIES:
        for level in range(1,len(costs)+1):
            async def good(self,s=skill,l=level):await success(self,s,l)
            setattr(TargetFamilySessionTests,f'test_skill_{skill}_level_{level}_success',good)
            for result in (0,14):
                async def bad(self,s=skill,l=level,r=result):await failure(self,s,l,r)
                setattr(TargetFamilySessionTests,f'test_skill_{skill}_level_{level}_result_{result}',bad)
        async def recover(self,s=skill):await recovered(self,s)
        setattr(TargetFamilySessionTests,f'test_skill_{skill}_cross_level_recovery_history',recover)
        for queued in (False,True):
            async def change(self,s=skill,q=queued):await changed(self,s,q)
            setattr(TargetFamilySessionTests,f'test_skill_{skill}_level_change_queued_{queued}',change)
add_tests()

if __name__=='__main__':unittest.main()
