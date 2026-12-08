"""Synthetic growth/recall + real dispatcher tests; no live-game claim."""
import _paths
import copy
import struct
import unittest
from owner_pet_session import _rows
from starter_reward_snapshot import _pets
from pet_growth import parse_pet_growth
from pet_lifecycle import PetLifecycle
from pet_recall import PetRecall
from pet_view import PetView
from test_pet_recall import packet, final_packet, conversion
import test_pet_summon_session as session


def xp(slot=0, value=2**53+11):
    return struct.pack('<BBQ', 0xb6, slot, value)


def level(slot=0, value=39):
    return struct.pack('<BBHHQQ14H', 0xb8, slot, value, 0xbeef,
                       2**53+3, 2**64-1, *range(200, 214))


class PetGrowthTests(unittest.TestCase):
    def test_reward_snapshot_old_schema_and_current_growth_remain_strict(self):
        life=PetLifecycle(7);life.apply(packet(),7,1)
        rows=_rows(life.snapshot()['records']);old=copy.deepcopy(rows)
        for field in ('experience','base_experience','next_experience'):old['0:0'].pop(field)
        self.assertEqual(_pets(old)[0],old)
        self.assertEqual(_pets(rows)[0],rows)
        for seq,body in enumerate((xp(),level(),struct.pack('<BB14HB',0xbc,0,*range(300,314),9)),2):
            life.apply(body,7,seq);current=_rows(life.snapshot()['records'])
            self.assertEqual(_pets(current)[0],current)
        for change in (dict(experience=True),dict(experience='01'),dict(experience=str(2**64)),
                       dict(level=True),dict(provenance='invented')):
            bad=copy.deepcopy(current);bad['0:0'].update(change)
            with self.assertRaises(ValueError):_pets(bad)
        for field in ('experience','base_experience','next_experience'):
            bad=copy.deepcopy(current);del bad['0:0'][field]
            with self.assertRaises(ValueError):_pets(bad)
        bad=copy.deepcopy(rows);bad['0:0']['experience']='8'
        with self.assertRaises(ValueError):_pets(bad)

    def test_exact_lengths_slots_and_reserved_header_not_points(self):
        for body in (xp(), level()):
            for n in range(len(body)):
                with self.assertRaises(ValueError):parse_pet_growth(body[:n])
            with self.assertRaises(ValueError):parse_pet_growth(body+b'\0')
            for slot in (3, 4, 255):
                with self.assertRaises(ValueError):parse_pet_growth(body[:1]+bytes([slot])+body[2:])
        notice=parse_pet_growth(level());self.assertEqual(notice['reserved_hex'],'efbe')
        self.assertNotIn('free_points',notice)
        self.assertNotIn('experience',notice)

    def test_entry_u64_projection_and_origin_never_rewritten(self):
        body=packet();p=PetView.from_packet(body);before=p.public()
        for name,offset in [('experience',37),('base_experience',45),('next_experience',53)]:
            self.assertEqual(before['view'][name],str(int.from_bytes(body[1+offset:9+offset],'little')))
        after=p.updated_experience(2**64-1).updated_level(39,3,99,list(range(14)))
        new=after.public();self.assertEqual(p.public(),before)
        self.assertEqual(new['origin'],before['origin'])
        self.assertEqual(new['view']['experience'],str(2**64-1))
        self.assertEqual((new['view']['stats'][11],new['view']['stats'][13]),(11,13))
        self.assertEqual(new['view']['budget'],before['view']['budget'])
        self.assertEqual(new['view']['synergy'],before['view']['synergy'])
        self.assertEqual((new['revision'],new['provenance'],new['stats_current']),(2,'level',True))
        for v in (True,-1,2**64,'1'):
            with self.assertRaises(ValueError):p.updated_experience(v)
        with self.assertRaises(ValueError):PetView.from_packet(packet(1)).updated_experience(1)

    def test_lifecycle_current_retired_stale_and_atomic_failure(self):
        life=PetLifecycle(7);life.apply(packet(),7,1)
        generation=life.snapshot()['records']['0:0']['generation']
        life.apply(xp(),7,2);life.apply(level(),7,3)
        row=life.snapshot()['records']['0:0']
        self.assertEqual(row['generation'],generation)
        self.assertEqual(row['projection']['view']['experience'],str(2**53+11))
        before=life.snapshot()
        for body,epoch,seq in [(b'',6,4),(b'',7,3)]:life.apply(body,epoch,seq)
        self.assertEqual(life.snapshot(),before)
        for body in (xp(1),level()[:-1]):
            with self.assertRaises(ValueError):life.apply(body,7,4)
            self.assertEqual(life.snapshot(),before)
        life.apply(b'\x53\0',7,4);life.apply(xp(value=9),7,5)
        self.assertEqual(life.snapshot()['retired']['0']['projection']['view']['experience'],'9')

    def test_recall_after_growth_compares_current_fields_not_old_origin(self):
        for changed in (False,True):
            life=PetLifecycle(7);life.apply(packet(),7,1)
            life.apply(xp(value=700),7,2);life.apply(level(),7,3)
            intent=PetRecall('growth-recall',0,life)
            out=bytearray(final_packet());struct.pack_into('<H',out,36,39)
            struct.pack_into('<3Q',out,38,701 if changed else 700,2**53+3,2**64-1)
            struct.pack_into('<14H',out,63,*range(200,214))
            for seq,body in enumerate((b'\x53\0',conversion(),bytes(out)),4):
                before=copy.copy(life);life.apply(body,7,seq)
                result=intent.observe(body,before,life,7,seq)
            self.assertEqual(result,'conflict' if changed else 'confirmed')


class PetGrowthIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):await session.PetSummonSessionTests.asyncSetUp(self)
    async def asyncTearDown(self):await session.PetSummonSessionTests.asyncTearDown(self)

    async def test_production_growth_updates_only_owned_pet_and_current_sse(self):
        await self.b.on_packet(packet(0,0),200)
        owner=copy.deepcopy(self.b.world['player']);pet=copy.deepcopy(self.b.world['pets']['0:0'])
        motion=copy.deepcopy(self.b.latest);self.b.events.clear()
        await self.b.on_packet(xp(),201);await self.b.on_packet(level(),202)
        now=self.b.world['pets']['0:0']
        self.assertEqual(now['origin'],pet['origin']);self.assertEqual(now['record_hex'],pet['record_hex'])
        self.assertEqual(now['experience'],str(2**53+11));self.assertEqual(now['level'],39)
        self.assertEqual(self.b.world['player'],owner);self.assertEqual(self.b.latest,motion)
        events=[e for e in self.b.events if e['type']=='owner_pets']
        self.assertEqual(len(events),2);self.assertEqual(events[-1]['pets']['0:0'],now)
        self.assertFalse(any(e['type'] in ('growth_notice_unsupported','player_growth') for e in self.b.events))
        self.b.set_phase('reconnecting');before=copy.deepcopy(self.b.world['pets'])
        await self.b.on_packet(xp(value=999),203)
        self.assertEqual(self.b.world['pets'],before)

    async def test_bad_pet_growth_keeps_projection_atomic(self):
        await self.b.on_packet(packet(0,0),200)
        before=copy.deepcopy(self.b.world['pets'])
        with self.assertRaises(ValueError):await self.b.on_packet(level()[:-1],201)
        self.assertEqual(self.b.world['pets'],before)
