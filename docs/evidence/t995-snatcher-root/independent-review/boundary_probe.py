import probe,struct,unittest,json
from pathlib import Path
out=Path('/private/tmp/t996-exclusive')
class Boundaries(probe.Base):
    async def test_actual_bc_cannot_substitute_hp_bd(self):
        await self.submit()
        stats=self.b.world['player']['stats'][:];stats[11]=20
        await self.receive(struct.pack('<BB14HHB',0xbc,3,*stats,0,self.b.world['player']['budget']))
        await self.alarm()
        self.assertEqual(self.result()['status'],'pending')
        self.assertFalse(self.result()['hp_observed'])
        self.assertTrue(self.result()['mp_observed'])
        await self.hp()
        self.assertEqual(self.result()['status'],'confirmed')
    async def test_real_write_drain_receives_three_proofs_before_send_returns(self):
        async def during_drain():
            await self.hp();await self.mp();await self.alarm()
        self.drain_hook=during_drain
        result=await self.submit()
        self.assertEqual(result['status'],'confirmed')
        self.assertEqual(len(self.frames),1)
        self.assertFalse(self.aborted)
        self.assertEqual(self.entity()['hp'],77)
    async def test_watermark_rejects_same_sequence_and_then_accepts_fresh_proofs(self):
        await self.submit()
        self.b.observe_owner_snatcher_hp(100)
        self.b.observe_skill_stats({11:20})
        self.b.observe_skill_alarm(self.alarm_packet())
        self.assertFalse(self.result()['hp_observed'])
        self.assertFalse(self.result()['mp_observed'])
        self.assertFalse(self.result()['success_observed'])
        self.assertEqual(self.entity()['hp'],100)
        await self.hp();await self.mp();await self.alarm()
        self.assertEqual(self.result()['status'],'confirmed')
suite=unittest.TestSuite(Boundaries(n) for n in ['test_actual_bc_cannot_substitute_hp_bd','test_real_write_drain_receives_three_proofs_before_send_returns','test_watermark_rejects_same_sequence_and_then_accepts_fresh_proofs'])
with (out/'boundary.log').open('w') as f:r=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
a=dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors));(out/'boundary-result.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a))
