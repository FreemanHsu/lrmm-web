"""03 on the actual selection receive loop; all channels are local fakes."""
import _paths
import asyncio
import struct
import unittest
import test_client_character_selection as selection_tests
from manager_template_request import ManagerTemplateRequest
from client import ProtocolError

BODY = b'\x03\x01' + struct.pack('<B5H', 0, 4, 4, 4, 4, 5) + b'XY'


class SelectionTemplateTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = selection_tests.ClientSelectionTests.asyncSetUp
    asyncTearDown = selection_tests.ClientSelectionTests.asyncTearDown
    scenario = selection_tests.ClientSelectionTests.scenario
    start_waiting = selection_tests.ClientSelectionTests.start_waiting

    async def requested(self, client, manager):
        request = asyncio.create_task(client.selection_templates())
        self.tasks.append(request)
        for _ in range(100):
            if any(p == b'\x03' for p, _ in manager.attempts):
                return request
            await asyncio.sleep(0)
        self.fail('03 was not sent on original Manager')

    async def test03_same_connection_then_selected06_and_cache(self):
        c,m,z,entered,choice,run = await self.start_waiting()
        request = await self.requested(c,m)
        m.incoming.put_nowait(b'\x09\x15\0\0\0')
        m.incoming.put_nowait(BODY)
        result = await asyncio.wait_for(request,1)
        self.assertEqual(result,[dict(type=0,str=4,dex=4,aim=4,luck=4,points=5)])
        result[0]['str'] = 999
        self.assertEqual((await c.selection_templates())[0]['str'],4)
        self.assertEqual([p[0] for p,_ in m.attempts],[0,2,3])
        self.assertIsNone(c.zone)
        choice.set_result({'slot':2,'name':'Chosen'})
        await asyncio.wait_for(entered.wait(),1)
        self.assertEqual([p[0] for p,_ in m.attempts],[0,2,3,6])
        with self.assertRaises(ProtocolError): await c.selection_templates()

    async def test_cancel_waiter_does_not_cancel_read_or_resend(self):
        c,m,z,entered,choice,run = await self.start_waiting()
        first = await self.requested(c,m)
        first.cancel()
        with self.assertRaises(asyncio.CancelledError): await first
        second = asyncio.create_task(c.selection_templates());self.tasks.append(second)
        m.incoming.put_nowait(BODY)
        self.assertEqual((await asyncio.wait_for(second,1))[0]['points'],5)
        self.assertEqual(sum(p==b'\x03' for p,_ in m.attempts),1)
        choice.set_result({'slot':2,'name':'Chosen'})
        await asyncio.wait_for(entered.wait(),1)

    async def test_close_pending_templates_cancels_request_without06(self):
        c,m,z,entered,choice,run = await self.start_waiting()
        request = await self.requested(c,m)
        await c.close()
        with self.assertRaises(ProtocolError): await asyncio.wait_for(run,1)
        with self.assertRaises(asyncio.CancelledError): await request
        self.assertEqual([p[0] for p,_ in m.attempts],[0,2,3])

    async def test_unsolicited03_and_malformed03_fail_without_entry(self):
        for solicited,body in ((False,BODY),(True,BODY[:-1])):
            c,m,z,entered,choice,run = await self.start_waiting()
            request = await self.requested(c,m) if solicited else None
            m.incoming.put_nowait(body)
            with self.assertRaises(ValueError): await asyncio.wait_for(run,1)
            if request:
                with self.assertRaises(asyncio.CancelledError): await request
            self.assertIsNone(c.zone)

    async def test_selection_during03_waits_for_full_template_response(self):
        c,m,z,entered,choice,run = await self.start_waiting()
        request = await self.requested(c,m)
        choice.set_result({'slot':2,'name':'Chosen'})
        for _ in range(10): await asyncio.sleep(0)
        self.assertEqual([p[0] for p,_ in m.attempts],[0,2,3])
        m.incoming.put_nowait(BODY)
        await asyncio.wait_for(request,1)
        await asyncio.wait_for(entered.wait(),1)


class TemplateRequestTests(unittest.IsolatedAsyncioTestCase):
    async def test_inactive_cached_request_does_not_leak_into_new_lobby(self):
        req=ManagerTemplateRequest()
        waiter=asyncio.create_task(req.get());await asyncio.sleep(0)
        req.sent=True;req.accept(BODY)
        await waiter;req.close()
        with self.assertRaises(ValueError): await req.get()

    async def test_duplicate_response_rejected(self):
        req=ManagerTemplateRequest()
        waiter=asyncio.create_task(req.get());await asyncio.sleep(0)
        req.sent=True;req.accept(BODY);await waiter
        with self.assertRaises(ValueError): req.accept(BODY)
        req.close()
