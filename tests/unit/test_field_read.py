"""Field dialogue at original landmarks, synthetic transport only."""
import csv
import unittest

import _paths
import test_npc_session as fixtures
from npc_policy import FIELD_READS, SPECIAL_READS, capabilities, field_read_current


def source(filename):
    with (_paths.ROOT / 'research/s0/d' / filename).open(encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


class FieldReads(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.NpcSessionTests.asyncSetUp(self)
        self.b.width = self.b.height = 256
        self.b.flags = bytes(65536)
        self.npc = self.b.world['entities']['5:3']

    async def asyncTearDown(self):
        await fixtures.NpcSessionTests.asyncTearDown(self)

    def place(self, resource):
        zone, x, y = (FIELD_READS | SPECIAL_READS)[resource]
        self.b.world['map'] = zone
        self.npc.update(resource=resource, entry_generation=9, cell=[x, y])
        self.obj.update(expected_resource=resource, npc_generation=9)
        self.b.latest[0].update(cell=[x-3, y], target=[x-3, y])

    def test_initial_branches(self):
        scripts = {339:'D050.0.1', 308:'D009.0.4', 309:'D009.0.3', 310:'D009.0.2'}
        self.assertEqual(set(scripts) | {215,1149,235,298,323,324,325,331,332,333}, set(FIELD_READS))
        for rid, script in scripts.items():
            row, = [r for r in source('npcs.tsv') if int(r['id']) == rid]
            self.assertEqual((row['functions'], int(row['header']), row['status']), (script, rid, 'verified'))
            self.assertEqual((row['zone'].zfill(3), int(row['x']), int(row['y'])), FIELD_READS[rid])
            end = 140 if rid == 339 else 23
            calls = [r['api'] for r in source('calls.tsv') if r['function'] == script
                     and min(map(int, r['positions'].split(','))) < end]
            self.assertEqual(calls, ['GetItemCount']*13 + ['GetSwitchCount']*2 if rid == 339 else ['GetSwitchCount'])
            self.assertEqual(capabilities()[str(rid)], {'open':True, 'choices':[]})

    async def test_cactus_choice_is_not_a_read_even_with_jane_quest(self):
        self.b.world['player'].update(type=1,level=50)
        self.b.world['quests']={'120':2,'121':2,'122':1}
        self.b.world['quests_snapshot_complete']=True
        prompt='你可以在附近的绿洲看到一些植物，你会做些什么呢？'
        packet=bytes([0xa7,3,0,2,0,0])+prompt.encode('gb18030')+bytes([0,2,0])+(
            '我要收集点东西'.encode('gb18030'))+bytes([0])
        for seq,rid in enumerate((310,309,308),1):
            self.place(rid)
            request=dict(self.obj,request_id=f'cactus-{rid}')
            await self.b.api_post('/api/npc/open',request)
            await self.b.on_packet(packet,seq)
            self.assertEqual(self.b.dialog['options'][0]['text'],'我要收集点东西')
            with self.assertRaisesRegex(ValueError,'选项'):
                await self.b.api_post('/api/npc/select',dict(request,choice=2,
                    revision=self.b.dialog['revision'],request_id=f'gather-{rid}'))
            await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=request['request_id']))
        self.assertEqual(self.sent,[bytes.fromhex('a603000100')]*3)
        self.assertEqual(self.b.world['quests'],{'120':2,'121':2,'122':1})

    async def test_trial_canyon_and_cavern_first_page_only(self):
        # The pass helper in D006 is defined before the first menu, but only
        # called on choices 2 and 12. The other two entries are Lua 5.1 PCs.
        cases = {1149:('D006.1',12,['GetItemCount']),
                 235:('D025.0.11',36,['GetHeroName']),
                 298:('D028.0.1',30,['GetHeroLv','GetItemCount'])}
        pins = {'D006':'666941c00336ed79be89911e73f52cc321b13a23d3f187a6fcb4a8d86a672dce',
                'D025':'4dabc8e6db928c6918d1f1676d9fd3faeb16ef5e21f2f7d5a0d7c857e02b81ae',
                'D028':'096fc71e2df3ff0ea9de3751f83b3a201556a8c85aba5b876ccef3a95f76cdac',
                'D051':'3f10405fad8d8114af440e5c6447bc146e09366316980762508feefed9f9f0b3'}
        self.assertEqual({r['id']:r['sha256'] for r in source('scripts.tsv') if r['id'] in pins},pins)
        for sequence,(rid,(script,end,first)) in enumerate(cases.items(),1):
            row, = [r for r in source('npcs.tsv') if int(r['id'])==rid]
            self.assertEqual((row['functions'],int(row['header']),row['status']),(script,rid,'verified'))
            self.assertEqual((row['zone'].zfill(3),int(row['x']),int(row['y'])),FIELD_READS[rid])
            calls = [r for r in source('calls.tsv') if r['function']==script]
            self.assertEqual([r['api'] for r in calls if min(map(int,r['positions'].split(',')))<=end], first)
            self.assertEqual(capabilities()[str(rid)],dict(open=True,choices=[]))
            self.place(rid)
            obj = dict(self.obj,request_id='first-'+str(rid))
            await self.b.api_post('/api/npc/open',obj)
            menu = b'\xa7\3\0\5\0\0Menu\0'+b''.join(bytes([i,0])+b'Go\0' for i in (2,3,7,12))
            await self.b.on_packet(menu,sequence)
            for choice in (2,3,7,12):
                with self.assertRaisesRegex(ValueError,'选项'):
                    await self.b.api_post('/api/npc/select',dict(obj,choice=choice,revision=self.b.dialog['revision'],
                                          request_id=f'blocked-{rid}-{choice}'))
            await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=obj['request_id']))
        # The canyon's other speaker may take quest materials on first contact.
        rows = [(r['api'],r['positions']) for r in source('calls.tsv')
                if r['function']=='D051.0.1' and r['api'] in ('AddItemCount','EndQuest')]
        self.assertEqual(rows,[('AddItemCount','47'),('AddItemCount','52'),('EndQuest','61')])
        self.b.world['map']='131'
        self.npc.update(resource=313,cell=[141,83])
        self.b.latest[0].update(cell=[138,83],target=[138,83])
        with self.assertRaisesRegex(ValueError,'NPC服务'):
            await self.b.api_post('/api/npc/open',dict(self.obj,expected_resource=313))
        self.assertEqual(self.sent,[b'\xa6\3\0\1\0']*3)

    async def test_expedition_first_menu_only(self):
        rows = {int(row['id']):row for row in source('npcs.tsv')}
        for i,rid in enumerate((323,324,325),1):
            row = rows[rid]
            self.assertEqual((row['functions'],row['status'],int(row['header'])),
                             (f'D092.0.{i}','verified',rid))
            self.assertEqual((row['zone'].zfill(3),int(row['x']),int(row['y'])),FIELD_READS[rid])
            self.assertEqual(capabilities()[str(rid)],dict(open=True,choices=[]))
            self.place(rid)
            obj = dict(self.obj,request_id=f'expedition-{rid}')
            await self.b.api_post('/api/npc/open',obj)
            ids = range(2,6 if rid==323 else 7)
            packet = bytes([0xa7,3,0,1+len(ids),0,0])+b'Menu\0'
            await self.b.on_packet(packet+b''.join(bytes([j,0])+b'Go\0' for j in ids),i)
            self.assertEqual([option['id'] for option in self.b.dialog['options']],list(ids))
            for choice in (*ids,12):
                with self.assertRaisesRegex(ValueError,'选项'):
                    await self.b.api_post('/api/npc/select',dict(obj,choice=choice,
                        revision=self.b.dialog['revision'],request_id=f'no-travel-{rid}-{choice}'))
            await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=obj['request_id']))
        self.assertEqual(self.sent,[bytes.fromhex('a603000100')]*3)
        for rid in (326,327,328,329,330,1147,1800):
            self.assertNotIn(str(rid),capabilities())

    async def test_kambu_ticket_check_does_not_authorize_entry(self):
        rows = {int(r['id']):r for r in source('npcs.tsv')}
        for rid in range(331,339):
            row = rows[rid]
            self.assertEqual((row['functions'],row['status'],int(row['header'])),
                             (f'D093.0.{rid-330}','verified',rid))
            if rid>333:
                self.assertNotIn(str(rid),capabilities())
                self.assertEqual(int(row['zone']),rid-325)
                continue
            self.assertEqual((row['zone'].zfill(3),int(row['x']),int(row['y'])),FIELD_READS[rid])
            self.assertEqual(capabilities()[str(rid)],dict(open=True,choices=[]))
            self.place(rid)
            obj = dict(self.obj,request_id=f'kambu-{rid}')
            await self.b.api_post('/api/npc/open',obj)
            await self.b.on_packet(b'\xa7\3\0\2\0\0Ticket\0\2\0Next\0',rid)
            for choice in range(2,8):
                with self.assertRaisesRegex(ValueError,'选项'):
                    await self.b.api_post('/api/npc/select',dict(obj,choice=choice,
                        revision=self.b.dialog['revision'],request_id=f'no-kambu-{rid}-{choice}'))
            await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=obj['request_id']))
        self.assertEqual(self.sent,[bytes.fromhex('a603000100')]*3)

    async def test_same_sprite_changed_before_open_is_not_sent(self):
        self.place(323)
        send = self.b.client.send_guarded
        async def replace_guide(data, guard):
            self.npc.update(resource=324, entry_generation=10, cell=[91,162])
            await send(data, guard)
        self.b.client.send_guarded = replace_guide
        reply = await self.b.api_post('/api/npc/open',self.obj)
        self.assertEqual(reply['status'],'unconfirmed')
        self.assertTrue(self.b.dialog_session.uncertain)
        self.assertFalse(self.sent)

    async def test_no_stale_or_wrong_location(self):
        for rid in FIELD_READS | SPECIAL_READS:
            self.place(rid)
            self.assertTrue(field_read_current(self.b.world, self.npc, 9))
            for value in (True, 9.0, 8, None):
                with self.assertRaises(ValueError):
                    await self.b.api_post('/api/npc/open', dict(self.obj, npc_generation=value))
            self.b.world['map'] = '111'
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/open', self.obj)
            self.place(rid)
            self.npc['cell'][0] += 1
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/open', self.obj)
        self.assertFalse(self.sent)

    def test_special_locations_and_first_effects(self):
        for rid, script, boundary, calls in [(229,'D025.0.2',36,['GetHeroName']),
                                            (233,'D025.0.6',36,['GetHeroName']),
                                            *((r,f'D020.0.{r-289}',74,[]) for r in range(290,295))]:
            row, = [r for r in source('npcs.tsv') if int(r['id']) == rid]
            self.assertEqual((row['functions'], int(row['header']), row['status']), (script, rid, 'verified'))
            self.assertEqual((row['zone'].zfill(3), int(row['x']), int(row['y'])), SPECIAL_READS[rid])
            self.assertEqual([r['api'] for r in source('calls.tsv') if r['function'] == script
                              and min(map(int, r['positions'].split(','))) <= boundary], calls)

    async def test_priest_can_only_display_level_choices(self):
        self.place(215)
        self.assertEqual(capabilities()['215'], dict(open=True, choices=[]))
        await self.b.api_post('/api/npc/open', self.obj)
        choices = (2,3,4,5,6,12,13,22,32,42,52,101,102,103,104,105)
        # Even a menu that advertises the deeper acceptance ids grants nothing.
        await self.b.on_packet(bytes([0xa7,3,0,1+len(choices),0,0])+b'Menu\0'+
            b''.join(bytes([i,0])+b'Option\0' for i in choices),1)
        self.assertEqual(tuple(o['id'] for o in self.b.dialog['options']), choices)
        for i in choices:
            with self.assertRaisesRegex(ValueError, '选项'):
                await self.b.api_post('/api/npc/select', dict(self.obj, choice=i,
                    revision=self.b.dialog['revision'], request_id=f'no-{i}'))
        self.assertEqual(self.sent,[bytes.fromhex('a603000100')])

    async def test_pet_exchange_never_authorizes_a_category(self):
        for rid, first in ((742,2),(981,1000)):
            self.place(rid)
            for eligible in (False,True):
                request=dict(self.obj,request_id=f'qualification-{rid}-{eligible}')
                await self.b.api_post('/api/npc/open',request)
                ids=list(range(first,first+8)) if eligible else []
                packet=bytes([0xa7,3,0,1+len(ids),0,0])+b'Level 150\0'
                await self.b.on_packet(packet+b''.join(i.to_bytes(2,'little')+b'Category\0' for i in ids),len(self.sent))
                self.assertEqual([o['id'] for o in self.b.dialog['options']],ids)
                for i in ids:
                    with self.assertRaisesRegex(ValueError,'选项'):
                        await self.b.api_post('/api/npc/select',dict(request,choice=i,
                            revision=self.b.dialog['revision'],request_id=f'blocked-{rid}-{i}'))
                await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=request['request_id']))
        self.assertEqual(self.sent,[bytes.fromhex('a603000100')]*4)

    async def test_no_pk_or_city_choice_even_with_menu(self):
        await self.check_blocked_menu(229)

    async def test_rudis_blocks_generic_city_and_pk_choice(self):
        await self.check_blocked_menu(233)

    async def check_blocked_menu(self, rid):
        self.place(rid)
        await self.b.api_post('/api/npc/open', self.obj)
        await self.b.on_packet(b'\xa7\3\0\7\0\0Menu\0'+b''.join(bytes([i,0])+b'Go\0' for i in range(2,8)),1)
        for i in range(2,8):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select',dict(self.obj,choice=i,revision=1,request_id='move'))
        self.assertEqual(self.sent,[b'\xa6\3\0\1\0'])

    async def test_only_category_no_award_wrong_title_or_new_speaker(self):
        self.place(290)
        entries = [(0,'我带来了好消息。我给你们带来了免费的装备'),(2,'体验道具一'),(3,'体验道具二'),(4,'体验道具三')]
        menu = b'\xa7\3\0\4'+b''.join(bytes([i,0])+t.encode('gb18030')+b'\0' for i,t in entries)
        await self.b.api_post('/api/npc/open',self.obj)
        await self.b.on_packet(menu,1)
        flow = self.b.dialog_session
        obj = dict(self.obj,request_id='page',choice=2,revision=flow.revision)
        self.npc['entry_generation'] = 10
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select',dict(obj,npc_generation=10))
        self.npc['entry_generation'] = 9
        label = flow.dialog['options'][0]
        label['text'] = 'changed'
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select',obj)
        label['text'] = '体验道具一'
        await self.b.api_post('/api/npc/select',obj)
        await self.b.on_packet(b'\xa7\3\0\2\0\0Title\0\x0c\0Item\0',2)
        for i in (2,3,4,*range(12,32)):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select',dict(obj,revision=flow.revision,choice=i,request_id='award'))
        self.assertEqual(self.sent,[b'\xa6\3\0\1\0', b'\xa6\3\0\2\0'])

    async def test_other_towns_are_read_only_for_every_category_and_award_id(self):
        entries=[(0,'我带来了好消息。我给你们带来了免费的装备'),(2,'体验道具一'),(3,'体验道具二'),(4,'体验道具三')]
        def packet(rows):
            return bytes([0xa7,3,0,len(rows)])+b''.join(
                bytes([i,0])+text.encode('gb18030')+b'\0' for i,text in rows)
        for rid in range(291,295):
            for category,items in ((2,range(12,20)),(3,range(20,26)),(4,range(26,32))):
                with self.subTest(resource=rid,category=category):
                    self.place(rid)
                    flow=self.b.dialog_session
                    tag=f'{rid}-{category}'
                    start=len(self.sent)
                    await self.b.api_post('/api/npc/open',dict(self.obj,request_id='open-'+tag))
                    await self.b.on_packet(packet(entries),1)
                    self.assertEqual(flow.dialog['speaker_generation'],9)
                    request=dict(self.obj,revision=flow.revision,choice=category,request_id='menu-'+tag)
                    self.npc['entry_generation']=10
                    with self.assertRaises(ValueError):
                        await self.b.api_post('/api/npc/select',dict(request,npc_generation=10))
                    self.npc['entry_generation']=9
                    await self.b.api_post('/api/npc/select',request)
                    await self.b.on_packet(packet([(0,'请记住。每样物品，你只能领取一次！')]+
                        [(i,'Q版技能术' if i==12 else '样本') for i in items]),2)
                    self.assertNotIn('speaker_generation',flow.dialog)
                    self.assertIsNone(self.b.trial.view(self.b))
                    for i in (2,3,4,*items):
                        with self.assertRaises(ValueError):
                            await self.b.api_post('/api/npc/select',dict(request,revision=flow.revision,
                                choice=i,request_id=f'award-{tag}-{i}'))
                    self.assertEqual(self.sent[start:],[bytes([0xa6,3,0,1,0]),bytes([0xa6,3,0,category,0])])
                    await self.b.api_post('/api/npc/close',dict(epoch=1,request_id='menu-'+tag))

    async def test_first_page_only(self):
        # Hess can consume materials on the first contact. No generic open.
        self.place(339)
        self.b.world['map'] = '057'
        self.npc.update(resource=322, cell=[70,126])
        self.b.latest[0].update(cell=[71,126], target=[71,126])
        with self.assertRaisesRegex(ValueError,'赫斯'):
            await self.b.api_post('/api/npc/open', dict(self.obj, expected_resource=322))
        self.place(339)
        await self.b.api_post('/api/npc/open', self.obj)
        await self.b.on_packet(fixtures.NpcSessionTests.packet(self), 1)
        for choice in (2, 3, 4, 5, 6, 7, 256):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(self.obj, choice=choice,
                    revision=self.b.dialog['revision'], request_id='second-'+str(choice)))
        self.assertEqual(self.sent, [bytes.fromhex('a603000100')])
