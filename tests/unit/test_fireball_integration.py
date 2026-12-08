"""Production API/provider, RX capture and inherited session dispatch."""
import _paths
import json
import unittest
import standalone
import test_fireball_session as fixture
from fireball_profiles import profile

class FireballIntegrationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.FireballSessionTests.asyncSetUp
    asyncTearDown=fixture.FireballSessionTests.asyncTearDown
    receive=fixture.FireballSessionTests.receive
    entity=fixture.FireballSessionTests.entity
    stop_monster=fixture.FireballSessionTests.stop_monster
    result=fixture.FireballSessionTests.result
    alarm_packet=fixture.FireballSessionTests.alarm_packet
    alarm=fixture.FireballSessionTests.alarm
    mp=fixture.FireballSessionTests.mp

    async def test_api_and_capability_and_duplicate_return(self):
        self.assertEqual(standalone.StandaloneBridge._fireball_profile(self.b),profile())
        self.assertEqual(self.b.state()['fireball_capability'],profile())
        result=await self.b.api_post('/api/skill/fireball',self.obj)
        self.assertEqual(result['status'],'pending');self.assertEqual(len(self.frames),1)
        await self.mp();await self.alarm()
        self.assertEqual(self.result()['status'],'confirmed');self.assertEqual(self.entity()['hp'],77)
        self.assertEqual(await self.b.api_post('/api/skill/fireball',self.obj),self.result())
        self.assertEqual(len(self.frames),1);self.assertEqual(self.entity()['hp'],77)

    async def test_capture_success_only_bound_pending_and_never_duplicate_projection(self):
        self.b.capture_packets=True
        await self.b.api_post('/api/skill/fireball',self.obj)
        body=self.alarm_packet(damage=0xbeef)
        await self.receive(body)
        journal=standalone.RUNTIME/'transition-packets.ndjson'
        record=json.loads(journal.read_text().splitlines()[-1])
        self.assertEqual(record['data'],body.hex());self.assertEqual(record['redactions'],[])
        self.assertEqual(self.entity()['hp'],0);self.assertEqual(self.entity()['status'],0,'damage alone never fabricates6E')
        await self.mp();self.assertEqual(self.result()['status'],'confirmed')
        await self.receive(body)
        record=json.loads(journal.read_text().splitlines()[-1])
        self.assertEqual(record['data'][-4:],'0000');self.assertEqual(len(record['redactions']),1)
        self.assertEqual(self.entity()['hp'],0)

    async def test_http_extra_private_or_damage_fields_rejected(self):
        for obj in (self.obj|{'identity':'not-accepted'},self.obj|{'damage':1},self.obj|{'target':self.obj['target']|{'uid':1}}):
            with self.assertRaises(ValueError):await self.b.api_post('/api/skill/fireball',obj)
        self.assertEqual(self.frames,[])
if __name__=='__main__':unittest.main()
