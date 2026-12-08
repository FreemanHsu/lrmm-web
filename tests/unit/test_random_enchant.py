"""T804 original random branch synthetic evidence; never a random live sample."""
import _paths
import copy
import itertools
import unittest
from equipment_enchant import EquipmentEnchant, enchant_result
from test_equipment_enchant import record
import test_equipment_enchant_session as session_helpers


class RandomEnchantTests(unittest.TestCase):
    def make(self, item=201, count=2):
        m,t=record(311,17,count),record(item,3)
        return EquipmentEnchant('random-enchant',17,m,3,t), {'17':m,'3':t}

    def event(self, intent, pocket, code, event):
        if event=='result':
            return intent.observe_result(pocket,dict(result=code,target_slot=3 if code==1 else None))
        if event=='material':
            m=intent.public()['material']
            if m['count']==1:pocket.pop('17',None)
            else:pocket['17']=dict(m,count=m['count']-1)
            return intent.observe(pocket,17)
        if code==3:pocket.pop('3',None)
        else:pocket['3']=dict(intent.public()['target'],**({'option':1,'option_level':1} if code==1 else {}))
        return intent.observe(pocket,3)

    def test_all_evidenced_outcomes_receipt_orders_and_counts(self):
        for item in (201,5910):
            for code in ((1,2,3) if item==201 else (1,2)):
                for count in (1,2,999):
                    for order in itertools.permutations(('result','material','target')):
                        with self.subTest(item=item,code=code,count=count,order=order):
                            intent,pocket=self.make(item,count)
                            for i,event in enumerate(order):
                                self.assertEqual(self.event(intent,pocket,code,event),'confirmed' if i==2 else None)
                            out=intent.public()
                            self.assertEqual(out['observed'],dict(material=True,target=True,result=dict(result=code,target_slot=3 if code==1 else None)))
                            self.assertEqual(out['expected_after']['target'],pocket.get('3'))
                            self.assertEqual(out['expected_after']['material'],pocket.get('17'))
                            frozen=copy.deepcopy(out)
                            for event in order:self.event(intent,pocket,code,event)
                            self.assertEqual(intent.public(),frozen)

    def test_original_deletion_repeated_empty_target85(self):
        intent,pocket=self.make()
        for event in ('target','material','result','target'):
            self.event(intent,pocket,3,event)
        self.assertEqual(intent.public()['status'],'confirmed')

    def test_unchanged_target_must_have_actual85_not_snapshot_or_c4(self):
        intent,pocket=self.make()
        self.event(intent,pocket,2,'material')
        self.event(intent,pocket,2,'result')
        self.assertEqual(intent.public()['status'],'pending')
        self.assertIsNone(intent.observe(pocket))
        self.assertFalse(intent.public()['observed']['target'])
        self.assertEqual(intent.observe(pocket,full=True),'unconfirmed')
        self.event(intent,pocket,2,'target')
        self.assertEqual(intent.public()['status'],'unconfirmed')

    def test_success_cannot_use_before_target85(self):
        intent,pocket=self.make()
        self.assertIsNone(intent.observe(pocket,3))
        self.event(intent,pocket,1,'material');self.event(intent,pocket,1,'result')
        self.assertEqual(intent.public()['status'],'pending')
        self.assertEqual(self.event(intent,pocket,1,'target'),'confirmed')

    def test_refusal_before_and_after_consumption(self):
        for changed in (False,True):
            intent,pocket=self.make()
            if changed:self.event(intent,pocket,2,'material')
            self.assertEqual(self.event(intent,pocket,0,'result'),'conflict' if changed else 'rejected')

    def test_forbidden_destroy_mismatched_result_and_reverted_assets(self):
        intent,pocket=self.make(5910)
        self.assertEqual(self.event(intent,pocket,3,'result'),'conflict')
        for badcode in (2,3):
            intent,pocket=self.make();self.event(intent,pocket,1,'target')
            self.assertEqual(self.event(intent,pocket,badcode,'result'),'conflict')
        intent,pocket=self.make();self.event(intent,pocket,3,'target')
        self.assertEqual(self.event(intent,pocket,1,'target'),'conflict')
        intent,pocket=self.make();self.event(intent,pocket,2,'material')
        pocket['17']=record(311,17,2)
        self.assertEqual(intent.observe(pocket,17),'conflict')

    def test_fixed_profile_cannot_claim_random_result(self):
        for code in (2,3):
            intent=EquipmentEnchant('fixed',17,record(875,17),3,record(201,3))
            self.assertEqual(intent.observe_result({'17':record(875,17),'3':record(201,3)},enchant_result(bytes((196,code,0)))),'conflict')

    def test_random_codec_lengths_kinds_and_unknowns(self):
        for code in (2,3):
            self.assertEqual(enchant_result(bytes((196,code,0))),dict(result=code,target_slot=None))
            for raw in (bytes((196,code,0,3)),bytes((196,code,1)),bytes((196,code))):
                with self.assertRaises(ValueError):enchant_result(raw)


class RandomEnchantSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncTearDown=session_helpers.EquipmentEnchantSessionTests.asyncTearDown
    update=session_helpers.EquipmentEnchantSessionTests.update
    fresh=session_helpers.EquipmentEnchantSessionTests.fresh
    result=session_helpers.EquipmentEnchantSessionTests.result
    use=session_helpers.EquipmentEnchantSessionTests.use
    async def asyncSetUp(self):
        await session_helpers.EquipmentEnchantSessionTests.asyncSetUp(self)
        self.material['item']=311
        self.obj['expected_material']=copy.deepcopy(self.material)
        self.b.world['inventory']['pocket']['18']=copy.deepcopy(self.material)

    async def test_random_retained_and_destroyed_dispatch_dual85_and_no_replay(self):
        for code in (2,3):
            await self.fresh()
            await self.use()
            await self.b.on_packet(self.update(18,dict(self.material,count=1)),100)
            await self.b.on_packet(bytes((196,code,0)),101)
            self.assertEqual(self.result()['status'],'pending')
            await self.b.on_packet(self.update(19,None if code==3 else self.target),102)
            self.assertEqual(self.result()['status'],'confirmed')
            self.assertEqual((await self.use())['status'],'confirmed')
            self.assertEqual(self.sent,[bytes.fromhex('c3001312')])
