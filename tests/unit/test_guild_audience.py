"""Channel scope after a member was removed, with no membership operation enabled."""
import _paths
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest

import test_guild_duty as duty
import test_guild_departure as departure
import test_guild_members as m


PIN = [8,'Pines',[[1,12,'East'],[2,10,'West'],[3,10,'South']]]
CHAT = b'\xc8\x0cWest\0hello\0'


class Audience(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        b=self.base=duty.Duty('test_race_invalidates_and_exact_relogin')
        b.addCleanup=self.addCleanup
        await b.asyncSetUp()
        self.g,self.h=b.g,b.h
        self.g.clear()
        self.g.duty.enabled=False
        self.g.channel=True
        self.h.sent.clear()
        self.h.social_allowed_names |= {'Observer'}

    def configure(self,rows=PIN,**extra):
        self.g.configure_audience(dict(LRMM_GUILD_AUDIENCE=json.dumps(rows),**extra),
                                  self.h.social_allowed_names)

    def body(self):
        return dict(epoch=self.h.epoch,entry_generation=self.h.entry_generation,
                    revision=self.g.revision,text='会内核对',request_id='d'*36)

    async def test_change_notice_without_a_local_business_request_invalidates_chat(self):
        g,h=self.g,self.h
        self.configure()
        for notice in (b'\xc8\x07\0',b'\xc8\x0f\0',b'\xc8\x08',b'\xc8\x0a',b'\xc8\x1b'):
            with self.subTest(notice=notice):
                await self.base.fetch(g,departure.three())
                body=self.body()
                g.observe(h,CHAT)
                self.assertTrue(g.model.messages)
                g.observe(h,notice)
                self.assertIsNone(g.view(h)['guild_view'])
                self.assertEqual(g.view(h)['guild_members']['status'],'changed')
                with self.assertRaises(ValueError):
                    await g.send(h,body)
                h.epoch+=1
                h.world['map_collision']=duty.collision(h)
                g.clear()

    async def test_no_pin_defaults_to_the_original_founders(self):
        await self.base.fetch(self.g,departure.three())
        self.assertFalse(self.g.view(self.h)['guild_view']['channel'])

    async def test_exact_roster_authorizes_chat_only_and_recheck_drops_old_messages(self):
        g,h=self.g,self.h
        self.configure()
        for owner,rank in [('East',12),('West',10)]:
            h.world['player'].update(name=owner)
            h.world['player']['guild']['rank']=rank
            h.client.character.update(name=owner)
            h.party_context.name=owner
            h.charter.last.update(owner=owner)
            g.clear()
            await self.base.fetch(g,departure.three())
            state=g.view(h)
            self.assertTrue(state['guild_view']['channel'])
            self.assertEqual(set(g.founders),set(h.charter.last['founders']))
            self.assertFalse(state['guild_members']['duties'])
            self.assertFalse(state['guild_members']['transfer'])
            self.assertNotIn('vault',state['guild_members'])
            self.assertEqual(set(state),{'guild_view','guild_members'})
            self.assertNotIn('North',str(state))
            g.observe(h,b'\xc8\x0cNorth\0private\0')
            self.assertFalse(g.model.messages)
            g.observe(h,CHAT)
            self.assertEqual(list(g.model.messages),[('West','hello')])
            body=self.body()
            await g.send(h,body)
            self.assertTrue(h.sent[-1].startswith(b'\xc8\x0c'+owner.encode()+b'\0'))
            await self.base.fetch(g,departure.three())
            self.assertFalse(g.model.messages)
            with self.assertRaises(ValueError):
                await g.send(h,body)

    def test_bad_configuration_and_combined_operations_fail_closed(self):
        for mutate in (lambda p:p.__setitem__(0,True),lambda p:p.__setitem__(1,'bad\\'),
                       lambda p:p[2].append([4,10,'North']),lambda p:p[2].pop(),
                       lambda p:p[2][0].__setitem__(0,0),lambda p:p[2][0].__setitem__(0,2),
                       lambda p:p[2][0].__setitem__(1,10),lambda p:p[2][1].__setitem__(1,12),
                       lambda p:p[2][1].__setitem__(2,'unknown'),lambda p:p[2][1].__setitem__(2,'South')):
            rows=deepcopy(PIN)
            mutate(rows)
            with self.assertRaises(ValueError):
                self.configure(rows)
        for key in ('DUTY','NAME','TRANSFER','ADMISSION','DEPARTURE','INVITE','STORE'):
            with self.assertRaises(ValueError):
                self.configure(**{'LRMM_GUILD_'+key:'1'})
        self.g.channel=False
        with self.assertRaises(ValueError):
            self.configure()

    async def test_mismatch_keeps_list_readable_and_never_falls_back_to_four(self):
        g,h=self.g,self.h
        page=departure.three()
        for pin,roster in (([9,*PIN[1:]],page),([8,'Ponds',PIN[2]],page),(PIN,duty.page()),
                           (PIN,page.replace(m.B,m.person(6,10,'West'))),
                           (PIN,page.replace(m.B,m.person(2,11,'West'))),
                           ([8,'Pines',[*PIN[2][:2],[3,10,'Observer']]],
                            page.replace(m.person(3,10,'South'),m.person(3,10,'Observer')))):
            self.configure(pin)
            await self.base.fetch(g,roster)
            self.assertFalse(g.view(h)['guild_view']['channel'])
            g.observe(h,CHAT)
            self.assertFalse(g.model.messages)
            with self.assertRaises(ValueError):
                await g.send(h,self.body())

    async def test_leader_checks_removed_member_preimage_and_member_number(self):
        g,h=self.g,self.h
        self.configure()
        prior=dict(action='remove',owner='East',leader='East',slot=1,guild=8,name='Pines',
                   target='North',verified=True,before=deepcopy(PIN[2])+[[4,10,'North']])
        g.departure.record=prior
        await self.base.fetch(g,departure.three())
        self.assertTrue(g.view(h)['guild_view']['channel'])
        g.observe(h,CHAT)
        self.assertTrue(g.model.messages)
        prior['before'][1][0]=27
        self.assertIsNone(g.view(h)['guild_view'])
        with self.assertRaises(ValueError):
            await g.send(h,self.body())
        await self.base.fetch(g,departure.three())
        self.assertFalse(g.view(h)['guild_view']['channel'])

    async def test_list_change_during_query_cannot_revive_a_previous_channel(self):
        g,h=self.g,self.h
        self.configure()
        await self.base.fetch(g,departure.three())
        q=self.body()
        await g.query(h,{k:q[k] for k in ('epoch','entry_generation','revision')})
        g.observe(h,b'\xc8\x07\0')
        g.observe(h,departure.three())
        self.assertIsNone(g.view(h)['guild_view'])
        self.assertEqual(g.view(h)['guild_members']['status'],'changed')
        with self.assertRaises(ValueError):
            await g.send(h,q)

    async def test_write_guard_checks_membership_journal_and_connection_again(self):
        g,h=self.g,self.h
        self.configure()
        client,zone=h.client,h.client.zone
        # Match the standalone party context's connection and zone identity checks.
        h._party_current=lambda p:p is h.party_context and h.client is client and h.client.zone is zone
        for key in ('client','zone','journal'):
            h.client=client
            h.client.zone=zone
            g.clear()
            h.modify=lambda:None
            await self.base.fetch(g,departure.three())
            self.assertTrue(g.view(h)['guild_view']['channel'])
            count=len(h.sent)
            def alter():
                if key=='client':
                    h.client=SimpleNamespace(**vars(client))
                elif key=='zone':
                    h.client.zone=object()
                else:
                    g.departure.record={'verified':False}
            h.modify=alter
            with self.assertRaises(ValueError):
                await g.send(h,self.body())
            self.assertEqual(len(h.sent),count)
            g.observe(h,CHAT)
            self.assertFalse((g.view(h)['guild_view'] or {}).get('messages'))
