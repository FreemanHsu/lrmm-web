"""Root production API, packet and snapshot wiring; synthetic offline traffic."""
import _paths
import copy
import json
import struct
import unittest

import test_pet_summon_session as fixture


class GrowthIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.aborted = False
        p = self.b.world['player']
        p['free_points'] = 3
        self.request = dict(epoch=self.b.epoch, request_id='root-growth', attribute='power',
                            expected={k:copy.deepcopy(p[k]) for k in ('level','free_points','stats')})

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    def bc(self, points):
        p = self.b.world['player']
        values = list(p['stats'])
        # Displayed stats are recomputed by the real server, not a client +1.
        values[1] += 3
        return struct.pack('<BB15HB', 0xbc, 3, *values, points, p['budget'])

    async def submit(self, request=None):
        return await self.b.api_post('/api/player/allocate', self.request if request is None else request)

    async def test_actual_api_packet_snapshot_and_shared_lock(self):
        self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.world['player']['free_points'], 3)
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        await self.b.on_packet(self.bc(2), 1000)
        snap = self.b.state()
        result = snap['growth_operation']
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(result['observed']['free_points'], 2)
        self.assertEqual(result['observed']['stats'], self.b.world['player']['stats'])
        self.assertEqual(snap['growth_operations'], [result])
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        self.b.check_shop_idle()
        terminal = [e for e in self.b.events if e['type']=='growth_operation' and e['operation']['status']=='confirmed']
        self.assertEqual(len(terminal), 1)
        self.assertEqual(terminal[0]['epoch'], self.b.epoch)
        result['observed']['stats'][1] = 65535
        self.assertNotEqual(self.b.state()['growth_operation'], result)

    async def test_bc_before_http_completion_is_terminal(self):
        async def early():
            await self.b.on_packet(self.bc(2), 1001)
        self.drain_hook = early
        result = await self.submit()
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.aborted)

    async def test_real_api_zero_points_and_arbitrary_index_send_nothing(self):
        self.b.world['player']['free_points'] = 0
        request = copy.deepcopy(self.request)
        request['expected']['free_points'] = 0
        with self.assertRaises(ValueError): await self.submit(request)
        self.b.world['player']['free_points'] = 3
        for change in ({'attribute':0}, {'attribute':'hp'}, {'index':255}, {'source':0}, {'count':2}):
            with self.assertRaises(ValueError): await self.submit(self.request | change)
        self.assertEqual(self.frames, [])

    async def test_same_points_refresh_is_not_success(self):
        await self.submit()
        await self.b.on_packet(self.bc(3), 1002)
        self.assertEqual(self.b.state()['growth_operation']['status'], 'pending')
        self.b.set_phase('reconnecting')
        self.assertEqual(self.b.state()['growth_operation']['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_concurrent_experience_cannot_confirm_pending_allocation(self):
        await self.submit()
        await self.b.on_packet(struct.pack('<BBQ',0xb6,3,2**53+1),1003)
        self.assertEqual(self.b.world['player']['experience'],str(2**53+1))
        self.assertEqual(self.b.state()['growth_operation']['status'],'conflict')
        self.assertTrue(self.aborted)
        await self.b.on_packet(self.bc(2),1004)
        self.assertEqual(self.b.state()['growth_operation']['status'],'conflict')
        self.assertEqual(len(self.frames),1)

    async def test_b8_without_pending_projects_next_selection_not_stale_level(self):
        p=self.b.world['player']
        notice=struct.pack('<BBHHQQ14H',0xb8,3,p['level']+1,8,2**53+1,2**53+99,*p['stats'])
        budget=p['budget']
        await self.b.on_packet(notice,1005)
        self.assertTrue(self.b.ready);self.assertFalse(self.aborted)
        self.assertEqual(p['free_points'],8);self.assertEqual(p['budget'],budget)
        self.assertEqual(p['base_experience'],str(2**53+1))
        with self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.frames,[])
        self.request['expected']={k:copy.deepcopy(p[k]) for k in ('level','free_points','stats')}
        self.assertEqual((await self.submit())['status'],'pending')

    async def test_same_level_same_value_b8_still_conflicts_pending(self):
        p=self.b.world['player']
        notice=struct.pack('<BBHHQQ14H',0xb8,3,p['level'],3,100,300,*p['stats'])
        await self.b.on_packet(notice,1006)
        await self.submit()
        await self.b.on_packet(notice,1007)
        self.assertEqual(self.b.state()['growth_operation']['status'],'conflict')
        self.assertTrue(self.aborted)

    async def test_transition_retains_latest_unknown_not_older_confirmed_history(self):
        await self.submit()
        await self.b.on_packet(self.bc(2),1008)
        self.request['request_id']='second-growth'
        self.request['expected']={k:copy.deepcopy(self.b.world['player'][k]) for k in ('level','free_points','stats')}
        await self.submit()
        old=self.b.growth_pending
        self.assertEqual(len(self.frames),2)
        old_epoch=self.b.epoch
        await self.b.on_packet(b'\xb0',1009)
        self.assertEqual(self.b.last_growth_operation['request_id'],'second-growth')
        self.assertEqual(self.b.last_growth_operation['status'],'unconfirmed')
        self.assertIsNone(self.b.growth_pending)
        self.assertFalse(any(e['type']=='growth_operation' and e['epoch']>old_epoch for e in self.b.events))
        fixture_path=_paths.ROOT/'tests/fixtures/transition-entry-fixture.json'
        for body in json.loads(fixture_path.read_text())['entry_packets']:
            await self.b.on_packet(bytes.fromhex(body),1010)
        self.assertTrue(self.b.ready)
        current=self.b.state()['growth_operation']
        self.assertEqual(current['request_id'],'second-growth')
        self.assertEqual(current['status'],'unconfirmed')
        self.assertTrue(current['prior_session'])
        self.assertEqual(current['epoch'],old_epoch)
        self.assertEqual(self.b.state()['growth_operations'],[])
        sent_after_entry=len(self.frames)  # Normal entry also sends its ready packet.
        self.b._finish_growth(old,'confirmed')
        self.assertEqual(self.b.state()['growth_operation'],current)
        self.assertEqual(len(self.frames),sent_after_entry)


if __name__ == '__main__': unittest.main()
