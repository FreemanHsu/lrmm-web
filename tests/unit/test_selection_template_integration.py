"""Template HTTP intentions with cancellable waits and replacement lobbies."""
import _paths
import asyncio
from copy import deepcopy
import unittest
import test_character_selection_integration as selection_tests

TEMPLATES=[dict(type=i,str=4,dex=4,aim=4,luck=4,points=5) for i in range(4)]


class TemplateIntegrationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=selection_tests.CharacterSelectionIntegrationTests.asyncSetUp
    asyncTearDown=selection_tests.CharacterSelectionIntegrationTests.asyncTearDown
    wait_for=selection_tests.CharacterSelectionIntegrationTests.wait_for
    lobby=selection_tests.CharacterSelectionIntegrationTests.lobby
    body=selection_tests.CharacterSelectionIntegrationTests.body

    async def start_request(self):
        lobby=await self.lobby()
        future=asyncio.get_running_loop().create_future()
        async def templates(): return await asyncio.shield(future)
        self.instances[-1].selection_templates=templates
        guard={key:lobby[key] for key in ('epoch','selection_id')}
        task=asyncio.create_task(self.bridge.api_post('/api/characters/templates',guard))
        await self.wait_for(lambda:self.bridge._creation_templates is not None)
        return lobby,guard,future,task

    async def test_public_authoritative_loading_ready_cached_and_select_guard(self):
        lobby,guard,future,task=await self.start_request()
        try:
            self.assertEqual(self.bridge.character_selection['creation_templates']['status'],'loading')
            with self.assertRaises(ValueError): await self.bridge.api_post('/api/characters/select',self.body(lobby))
            shared=asyncio.create_task(self.bridge.api_post('/api/characters/templates',guard))
            future.set_result(deepcopy(TEMPLATES))
            result=await task
            self.assertEqual(await shared,result)
            self.assertEqual(result,dict(status='ready',templates=TEMPLATES))
            result['templates'][0]['str']=999
            self.assertEqual((await self.bridge.api_post('/api/characters/templates',guard))['templates'][0]['str'],4)
            await self.bridge.api_post('/api/characters/select',self.body(lobby))
            await self.instances[-1].entered.wait()
            self.assertIsNone(self.bridge._creation_templates)
        finally:
            task.cancel();await asyncio.gather(task,return_exceptions=True)

    async def test_cancel_not_blocked_by_network_and_late_result_cannot_replace_new_lobby(self):
        lobby,guard,future,task=await self.start_request()
        try:
            await asyncio.wait_for(self.bridge.api_post('/api/characters/cancel',guard),.2)
            new=await self.lobby()
            future.set_result(deepcopy(TEMPLATES))
            with self.assertRaises(asyncio.CancelledError): await task
            self.assertEqual(self.bridge.character_selection,new)
            self.assertIsNone(self.bridge._creation_templates)
            with self.assertRaises(ValueError): await self.bridge.api_post('/api/characters/templates',guard)
        finally:
            task.cancel();await asyncio.gather(task,return_exceptions=True)

    async def test_shape_and_bool_rejected_before_client_read(self):
        lobby=await self.lobby()
        guard={key:lobby[key] for key in ('epoch','selection_id')}
        for bad in (None,[],{},dict(guard,slot=1),dict(guard,epoch=True),dict(guard,selection_id=True)):
            with self.assertRaises(ValueError): await self.bridge.api_post('/api/characters/templates',bad)
        self.assertEqual(self.bridge.character_selection,lobby)

    async def test_failed_read_is_unavailable_not_unbounded_retry(self):
        lobby,guard,future,task=await self.start_request()
        future.set_exception(EOFError('synthetic'))
        with self.assertRaises(EOFError): await task
        self.assertEqual(self.bridge.character_selection['creation_templates']['status'],'unavailable')
        with self.assertRaises(ValueError): await self.bridge.api_post('/api/characters/templates',guard)
        with self.assertRaises(ValueError): await self.bridge.api_post('/api/characters/select',self.body(lobby))
