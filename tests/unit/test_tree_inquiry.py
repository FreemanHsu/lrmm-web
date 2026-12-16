"""Original quest 4–11 questions. Synthetic wire replies, no gameplay credit."""
import unittest
import test_field_read as field
from npc_policy import INQUIRIES, capabilities


def menu(options, title=b'Story'):
    entries = [(0, title)] + [(i, label.encode('gb18030')) for i, label in options]
    return bytes([0xa7, 3, 0, len(entries)]) + b''.join(
        i.to_bytes(2, 'little') + text + b'\0' for i, text in entries)


class TreeInquiry(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = field.FieldReads.asyncSetUp
    asyncTearDown = field.FieldReads.asyncTearDown

    def place(self, resource):
        (zone, x, y), _, _, _ = INQUIRIES[resource]
        self.b.world['map'] = zone
        self.npc.update(resource=resource, entry_generation=9, cell=[x, y])
        self.obj.update(expected_resource=resource, npc_generation=9)
        self.b.latest[0].update(cell=[x-3, y], target=[x-3, y])

    def test_original_contact_and_question_bounds(self):
        rows = {int(r['id']): r for r in field.source('npcs.tsv')}
        calls = field.source('calls.tsv')
        ends = {266:16, 270:15, 259:62, 319:22, 202:19, 224:25, 286:23, 314:9, 271:83}
        self.assertEqual(set(ends), set(INQUIRIES))
        for rid, end in ends.items():
            location, script, choices, _ = INQUIRIES[rid]
            r = rows[rid]
            self.assertEqual((r['functions'], int(r['header']), r['status']), (script, rid, 'verified'))
            self.assertEqual((r['zone'].zfill(3), int(r['x']), int(r['y'])), location)
            self.assertEqual(tuple(capabilities()[str(rid)]['choices']), choices)
            observed = {c['api'] for c in calls if c['function'] == script
                        for pos in map(int, c['positions'].split(','))
                        if pos <= end or rid == 286 and 28 <= pos <= 37}
            self.assertIn('GetSwitchCount', observed)
            self.assertLessEqual(observed, {'GetSwitchCount', 'GetItemCount'})

    async def test_only_first_question_and_never_surrender_or_travel(self):
        seq = 0
        for rid, (_, _, allowed, menus) in INQUIRIES.items():
            for options in menus or [((2, '带我去找'),)]:
                # An arbitrary Story title can never identify a page at 271.
                choices = [i for i, _ in options if i in allowed and rid != 271]
                for choice in choices or [None]:
                    self.place(rid)
                    start = len(self.sent)
                    seq += 1
                    await self.b.api_post('/api/npc/open', dict(self.obj, request_id=f'open-{seq}'))
                    await self.b.on_packet(menu(options), seq)
                    self.assertEqual(self.b.dialog.get('inquiry_choices', []), choices)
                    obj = dict(self.obj, request_id=f'question-{seq}', revision=self.b.dialog['revision'])
                    for bad in {2, 3, 4, 5, 8, 12, 13, 101} - set(choices):
                        with self.assertRaises(ValueError):
                            await self.b.api_post('/api/npc/select', dict(obj, choice=bad))
                    self.assertEqual(self.sent[start:], [bytes.fromhex('a603000100')])
                    if choice:
                        await self.b.api_post('/api/npc/select', dict(obj, choice=choice))
                        seq += 1
                        await self.b.on_packet(menu(options), seq)
                        self.assertNotIn('inquiry_choices', self.b.dialog)
                        with self.assertRaises(ValueError):
                            await self.b.api_post('/api/npc/select', dict(obj, request_id=f'deeper-{seq}',
                                revision=self.b.dialog['revision'], choice=choice))
                        self.assertEqual(self.sent[start+1:], [bytes([0xa6, 3, 0, choice, 0])])
                    await self.b.api_post('/api/npc/close', dict(epoch=1, request_id=self.b.dialog['request_id']))

    async def test_friendship_requires_exact_page_and_never_enables_writes(self):
        self.place(271)
        async def receive(title, options):
            nonlocal seq
            seq += 1
            await self.b.on_packet(menu(options, title.encode('gb18030')), seq)
        async def choose(choice):
            await self.b.api_post('/api/npc/select', dict(self.obj, choice=choice,
                revision=self.b.dialog['revision'],request_id=f'choice-{seq}-{choice}'))
        first='咦？你想要什么？我现在很忙，没有时间跟你这样的孩子玩，离开我的视线'
        second='你怎么知道的？我的朋友卡勒尼给我的一份礼物。我不能给你，但如果你真的需要它，你一定要帮我'
        seq=0
        for title, options, expected in [
            (first, [(2,'你知道友谊的信物吗？')], [2]),
            ('你又是来这里拿友谊的信物的吗？', [(3,'是的')], [3]),
            ('你找到了所有的碎片了吗？', [(32,'是的，找到了'),(33,'没有'),(34,'任务信息')], [34]),
            (first, [(2,'是的')], []),
            ('不同对白', [(2,'你知道友谊的信物吗？')], []),
            (second, [(12,'什么？')], []),
            (first, [(2,'你知道友谊的信物吗？')]*2, [])]:
            await self.b.api_post('/api/npc/open', dict(self.obj, request_id=f'open-{seq}'))
            await receive(title, options)
            self.assertEqual(self.b.dialog.get('inquiry_choices', []), expected)
            for bad in {2,3,12,22,32,33,34} - set(expected):
                with self.assertRaises(ValueError):
                    await choose(bad)
            if expected:
                await choose(expected[0])
                if expected==[2]:
                    await receive(second, [(12,'什么？')])
                    self.assertEqual(self.b.dialog['inquiry_choices'], [12])
                    await choose(12)
                await receive('核对下一页', [(22,'一定')])
                self.assertNotIn('inquiry_choices',self.b.dialog)
                with self.assertRaises(ValueError):
                    await choose(22)
            await self.b.api_post('/api/npc/close', dict(epoch=1,request_id=self.b.dialog['request_id']))
        self.assertEqual([int.from_bytes(x[3:5],'little') for x in self.sent],
                         [1,2,12,1,3,1,34,1,1,1,1])

    async def test_changed_speaker_before_or_after_reply(self):
        self.place(259)
        for i in range(2):
            self.npc['entry_generation'] = 9
            await self.b.api_post('/api/npc/open', dict(self.obj, request_id=f'ask-{i}'))
            if i == 0:
                self.npc['entry_generation'] = 10
            await self.b.on_packet(menu([(3, '是的')]), i+1)
            self.assertEqual(self.b.dialog.get('inquiry_choices', []), [3] if i else [])
            self.npc['entry_generation'] = 10
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(self.obj, choice=3, request_id='wrong',
                    npc_generation=10, revision=self.b.dialog['revision']))
            await self.b.api_post('/api/npc/close', dict(epoch=1, request_id=f'ask-{i}'))
        self.assertEqual(self.sent, [bytes.fromhex('a603000100')]*2)

    async def test_refuse_changed_or_damaged_menu(self):
        self.place(259)
        valid = [(3, '是的')]
        for i, packet in enumerate([menu(valid*2), menu(valid, b'\x81'), menu(valid, b''),
                                    menu([(4, '是的')]), menu([(3, '确定')]), menu(valid+[(4,'是的')])]):
            await self.b.api_post('/api/npc/open', dict(self.obj, request_id=f'ask-{i}'))
            await self.b.on_packet(packet, i+1)
            self.assertNotIn('inquiry_choices', self.b.dialog)
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(self.obj, choice=3, request_id='wrong',
                    revision=self.b.dialog['revision']))
            await self.b.api_post('/api/npc/close', dict(epoch=1, request_id=f'ask-{i}'))
        self.assertEqual(self.sent, [bytes.fromhex('a603000100')]*6)

    async def test_clue_is_terminal_and_matches_original_step(self):
        self.place(259)
        reply = menu([], '*** 继续任务之前, 你需要到黑尔斯波入口去找奥丁(X：195，Y：76)'.encode('gb18030'))
        await self.b.api_post('/api/npc/open', self.obj)
        await self.b.on_packet(reply, 1)
        self.assertNotIn('inquiry_route', self.b.dialog)
        await self.b.api_post('/api/npc/close', dict(epoch=1, request_id=self.obj['request_id']))
        await self.b.api_post('/api/npc/open', dict(self.obj, request_id='again'))
        await self.b.on_packet(menu([(3, '是的')]), 2)
        self.assertNotIn('inquiry_route', self.b.dialog)
        await self.b.api_post('/api/npc/select', dict(self.obj, choice=3, request_id='ask',
                                                      revision=self.b.dialog['revision']))
        await self.b.on_packet(reply, 3)
        self.assertEqual(self.b.dialog['inquiry_route'], 'odin')
        self.assertEqual(self.b.dialog['speaker_generation'], 9)
        self.assertNotIn('inquiry_choices', self.b.dialog)
        self.assertEqual(len(self.sent), 3)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select', dict(self.obj, choice=3, request_id='again2',
                                                          revision=self.b.dialog['revision']))
        self.assertEqual(len(self.sent), 3)

    async def test_clue_rejects_non_exact_terminal_reply_and_replaced_contact(self):
        self.place(314)
        original = '芝士堡遗址去找村长老奶奶(X：150 Y：95)吧'.encode('gb18030')
        packets = [menu([], original+b' '), menu([], original+b'\x81'), menu([(2,'带我去找')], original),
                   menu([], original), menu([], original), menu([], original), menu([], original)]
        for i, packet in enumerate(packets):
            self.place(314)
            request = f'clue-{i}'
            await self.b.api_post('/api/npc/open', dict(self.obj, request_id=request))
            if i == 3:
                self.npc['entry_generation'] += 1
            if i == 4:
                self.b.world['map'] = '052'
            if i == 5:
                self.npc['cell'][0] += 1
            await self.b.on_packet(packet, i+1)
            self.assertEqual(self.b.dialog.get('inquiry_route'), 'elder' if i == 6 else None)
            self.assertNotIn('inquiry_choices', self.b.dialog)
            await self.b.api_post('/api/npc/close', dict(epoch=1, request_id=request))
        self.assertEqual(self.sent, [bytes.fromhex('a603000100')]*len(packets))
