"""Read 115 on the ordinary NPC path. Synthetic transport, no live account."""
import unittest

import _paths
import test_npc_session as fixtures


class DittReview(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.NpcSessionTests.asyncSetUp(self)
        b = self.b
        b.entry_generation = 4
        b.motion_proof, b.motion_attack_tainted = True, False
        b.width = b.height = 256
        b.flags = bytes(65536)
        b.world.update(map='057', quests_snapshot_complete=True, quests={'115': 1},
                       map_collision=dict(status='active', map='057', revision=1, epoch=1, entry_generation=4))
        b.world['player'].update(name=b.client.character['name'], type=0, level=31)
        b.world['entities']['5:3'].update(resource=269, cell=[152, 47], entry_generation=9)
        b.latest[0].update(cell=[151, 47], target=[151, 47], position_valid=True)
        self.obj.update(npc_generation=9, expected_resource=269)

    asyncTearDown = fixtures.NpcSessionTests.asyncTearDown
    open = fixtures.NpcSessionTests.open

    async def test_open_read_only_and_close(self):
        await self.open()
        await self.b.on_packet(bytes.fromhex('a70300030000')+b'read\0\x0c\0give\0\x16\0finish\0', 1)
        self.assertEqual([o['id'] for o in self.b.dialog['options']], [12, 22])
        with self.assertRaises(ValueError):
            await self.open(dict(self.obj, request_id='again'))
        for choice in (1, 2, 3, 12, 22):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(self.obj, request_id='choice',
                                      choice=choice, revision=self.b.dialog['revision']))
        await self.b.api_post('/api/npc/close', dict(epoch=1, request_id='dialog-one'))
        self.assertEqual(self.sent, [bytes.fromhex('a603000100')])
        self.assertIsNone(self.b.dialog)
        self.assertEqual(self.b.world['quests'], {'115': 1})
        self.assertFalse(self.b.profession.rows)

    async def test_inconsistent_contact_or_progress(self):
        w = self.b.world
        for extra in (dict(npc_generation=8), dict(choice=12), dict(epoch=True), dict(revision=3)):
            with self.assertRaises(ValueError):
                await self.open(dict(self.obj, **extra))
        for target, key, alternatives in (
            (w, 'quests', [{}, {'115': True}, {'115': 2}, {'115': 1, '116': 1}, {'115': 1, '114': 2}]),
            (w, 'quests_snapshot_complete', [False, 1]), (w, 'map', ['056']),
            (w['player'], 'type', [1, 2, 3]), (self.b.client.character, 'type', [3]),
            (w['entities']['5:3'], 'cell', [[152, 48]]),
            (self.b.latest[0], 'cell', [[120, 47]])):
            before = target[key]
            for value in alternatives:
                target[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    await self.open()
            target[key] = before
        self.assertFalse(self.sent)

    def contact(self, resource, role, x, y):
        b = self.b
        b.world['player']['type'] = b.client.character['type'] = role
        # This synthetic entry needs the same owner binding as SessionTests.
        b.reset_starter_reward_entry()
        b.world['quests'] = {}
        b.world['entities']['5:3'].update(resource=resource, cell=[x,y])
        b.latest[0].update(cell=[x-1,y], target=[x-1,y])
        return dict(self.obj,expected_resource=resource,request_id=f'visit-{resource}-{role}')

    async def test_other_classes_only_read_the_first_reply(self):
        for intended,(npc,x,y) in enumerate(((269,152,47),(265,88,131),(322,70,126),(207,128,86))):
            for role in range(4):
                body = self.contact(npc,role,x,y)
                if role==intended:
                    if npc!=207:  # Boy's introduction is already an ordinary read.
                        with self.assertRaises(ValueError):
                            await self.open(body)
                    continue
                with self.subTest(npc=npc,role=role):
                    count = len(self.sent)
                    for patch in (dict(npc_generation=8),dict(choice=1),dict(revision=0)):
                        with self.assertRaises(ValueError):
                            await self.open(dict(body,**patch))
                    await self.open(body)
                    await self.b.on_packet(bytes.fromhex('a70300020000')+b'read\0\x02\0next\0',count+1)
                    self.assertIsNone(self.b.quest_action_view()['candidate'])
                    self.assertIsNone(self.b.profession.candidate)
                    with self.assertRaises(ValueError):
                        await self.b.api_post('/api/npc/select',dict(body,choice=2,revision=self.b.dialog['revision'],
                                                                    request_id='next-'+body['request_id']))
                    await self.b.api_post('/api/npc/close', dict(epoch=1,request_id=body['request_id']))
                    self.assertEqual(self.sent[count:],[bytes.fromhex('a603000100')])
                    self.assertEqual(self.b.world['quests'],{})
                    self.assertFalse(self.b.profession.rows)

    async def test_distant_greeting_never_requests_profession_preview(self):
        body = self.contact(207,1,128,86)
        self.b.latest[0].update(cell=[103,94], target=[111,93])
        with self.assertRaisesRegex(ValueError,'停稳.*问候'):
            await self.open(body)
        self.assertFalse(self.sent)
        self.assertFalse(self.b.dialog_session.pending)

    async def test_role_changed_before_hess_write(self):
        body = self.contact(322,1,70,126)
        send = self.b.client.send_guarded
        async def changed(payload, guard):
            self.b.world['player']['type'] = self.b.client.character['type'] = 2
            await send(payload,guard)
        self.b.client.send_guarded = changed
        self.assertEqual((await self.open(body))['status'],'unconfirmed')
        self.assertFalse(self.sent)
        self.assertTrue(self.b.dialog_session.uncertain)

    async def test_progress_changed_while_waiting_for_write_lock(self):
        send = self.b.client.send_guarded

        async def changed(payload, guard):
            self.b.world['quests']['115'] = 2
            await send(payload, guard)

        self.b.client.send_guarded = changed
        self.assertEqual((await self.open())['status'], 'unconfirmed')
        self.assertFalse(self.sent)
        self.assertTrue(self.b.dialog_session.uncertain)
