import sys, unittest, struct
from copy import deepcopy
sys.path.insert(0, '/Users/jun/Repos/lrmm-web/tests/unit')
import test_owner_haste_session as f

class Review(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = f.OwnerHasteSessionTests.asyncSetUp
    asyncSetUpBase = f.OwnerHasteSessionTests.asyncSetUpBase
    asyncTearDown = f.OwnerHasteSessionTests.asyncTearDown
    select = f.OwnerHasteSessionTests.select
    submit = f.OwnerHasteSessionTests.submit
    receive = f.OwnerHasteSessionTests.receive
    result = f.OwnerHasteSessionTests.result
    budget = f.OwnerHasteSessionTests.budget
    mp = f.OwnerHasteSessionTests.mp
    effect = f.OwnerHasteSessionTests.effect
    alarm = f.OwnerHasteSessionTests.alarm

    async def test_budget_only_proves_none_of_three(self):
        await self.submit(); await self.budget(7)
        r=self.result()
        self.assertEqual(r['status'], 'pending')
        for k in ('mp_observed', 'success_observed', 'effect_observed'): self.assertIs(r[k], False)
        await self.alarm(skill=29); await self.effect(skill=29,effect=14)
        self.assertEqual(self.result()['status'], 'pending')

    async def test_same_packet_mp_and_budget_through_actual_mro(self):
        await self.submit()
        p=self.b.world['player']; stats=list(p['stats']);stats[11]=30
        await self.receive(bytes([0xbc,3])+struct.pack('<14HHB',*stats,p['free_points'],7))
        self.assertTrue(self.result()['mp_observed'])
        self.assertEqual(self.b._evasion_operation['role']['budget'],7)
        await self.alarm(skill=29);await self.effect(skill=29,effect=14)
        self.assertEqual(self.result()['status'],'confirmed')

    async def test_wrong_actor_budget_is_not_admitted(self):
        await self.submit();op=self.b._evasion_operation
        before=deepcopy(op['role']);p=self.b.world['player']
        await self.receive(bytes([0xbc,4])+struct.pack('<14HHB',*p['stats'],p['free_points'],7))
        self.assertEqual(op['role'],before)
        self.assertFalse(self.result()['mp_observed'])

    async def test_malformed_bc_never_rebases(self):
        await self.submit();op=self.b._evasion_operation;before=deepcopy(op['role'])
        with self.assertRaises(ValueError):await self.receive(b'\xbc\x03'+bytes(30))
        self.assertEqual(op['role'],before)

    async def test_rx_floor_does_not_rebase(self):
        await self.submit();op=self.b._evasion_operation;before=deepcopy(op['role'])
        self.b.skill_rx_seq=op['pure'].barrier
        self.b.observe_evasion_owner_budget(7)
        self.assertEqual(op['role'],before)

# Each changed context gets its own fresh fixture; no reuse after conflict.
contexts={
 'epoch': lambda b:setattr(b,'epoch',b.epoch+1),
 'character': lambda b:b.client.character.update(slot=b.client.character['slot']+1),
 'world': lambda b:setattr(b,'world',deepcopy(b.world)),
 'client': lambda b:setattr(b,'client',deepcopy(b.client)),
 'zone': lambda b:setattr(b.client,'zone',object()),
 'generation': lambda b:setattr(b,'entry_generation',b.entry_generation+1),
 'owner_context': lambda b:setattr(b,'owner_pet_context',None),
}
# Client is shallow-copied to preserve fake IO fixtures without deep-copying locks.
from copy import copy
contexts['client']=lambda b:setattr(b,'client',copy(b.client))
for name,mutate in contexts.items():
    async def test(self,mutate=mutate):
        await self.submit();op=self.b._evasion_operation;before=deepcopy(op['role'])
        mutate(self.b);self.b.skill_rx_seq+=1;self.b.observe_evasion_owner_budget(7)
        self.assertEqual(op['role'],before)
        self.assertEqual(op['pure'].status,'pending')
    setattr(Review,'test_context_'+name,test)

assets={
 'gold':lambda b:b.world['player'].update(gold=b.world['player']['gold']-1),
 'free_points':lambda b:b.world['player'].update(free_points=b.world['player']['free_points']+1),
 'sp':lambda b:b.world.update(skill_points=b.world['skill_points']+1),
 'learned':lambda b:b.world['skills'][0].update(allocated_sp=66),
 'inventory':lambda b:b.world['inventory']['pocket'].clear(),
 'map':lambda b:b.world.update(map='999'),
}
for name,mutate in assets.items():
    async def test(self,mutate=mutate):
        await self.submit();mutate(self.b);await self.budget(7)
        self.assertEqual(self.result()['status'],'conflict')
        self.assertTrue(self.aborted)
    setattr(Review,'test_asset_'+name,test)

if __name__=='__main__': unittest.main(verbosity=2)
