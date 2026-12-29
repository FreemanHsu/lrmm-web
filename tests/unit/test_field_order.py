"""Check retry boundaries without Chrome, DB fixtures or a network connection."""
from contextlib import nullcontext
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import Mock

from tests.e2e.pets.field_order import checked_order


class FieldOrders(unittest.TestCase):
    def setUp(self):
        self.expected = dict(action='attack', target='same')
        self.stale = dict(code='STALE_ASSETS', committed=False)
        self.ok = dict(request_id='b', version=12)
        self.page = Mock()
        self.battle = Mock()
        self.battle.ui.BASE = 'local'
        self.battle.world.state.return_value = dict(map='006')
        self.battle.health.return_value = (77, 112)
        self.valid = Mock(return_value=True)

    def send(self, *responses, revisions=(11,)):
        self.page.context.request.get.side_effect = [
            Obj(status=200, json=lambda v=n: dict(world=dict(game=dict(version=v))))
            for n in revisions
        ]
        acks = []
        for status, req, version, _, target in responses:
            body = dict(self.expected, request_id=req, asset_version=version, target=target)
            ack = Obj(status=status, request=Obj(post_data_json=body))
            acks.append(nullcontext(Obj(value=ack)))
        self.page.expect_response.side_effect = acks
        self.battle.command.side_effect = [entry[3] for entry in responses]
        return checked_order(self.page, self.battle, 'battle-attack', self.expected, self.valid)

    def test_new_click_after_explicit_rejection_and_updated_view(self):
        self.assertEqual(self.send((409,'a',10,self.stale,'same'),(200,'b',11,self.ok,'same')), self.ok)
        self.assertEqual(self.battle.command.call_count, 2)
        self.valid.assert_called_once_with()
        self.assertEqual(self.page.wait_for_function.call_args.kwargs['arg'], 11)

    def test_no_click_when_patrol_has_gone(self):
        self.valid.return_value = False
        self.assertIsNone(self.send((409,'a',10,self.stale,'same')))
        self.assertEqual(self.battle.command.call_count, 1)

    def test_moving_target_is_delegated_to_original_approach(self):
        gone = dict(code='INVALID_TARGET', committed=False)
        self.assertEqual(self.send((409,'a',10,gone,'same')), gone)
        self.page.context.request.get.assert_not_called()

    def test_unknown_outcome_or_unrelated_request_must_fail(self):
        for status, body, target in [
            (500,self.stale,'same'), (409,dict(code='STALE_ASSETS'),'same'),
            (409,dict(self.stale,committed=True),'same'), (409,self.stale,'changed'),
            (409,dict(code='OTHER',committed=False),'same'), (200,self.ok,'same')
        ]:
            with self.subTest(status=status,body=body,target=target), self.assertRaises(AssertionError):
                self.send((status,'a',10,body,target))
        self.page.context.request.get.assert_not_called()

    def test_reject_same_version_reused_key_wrong_action_or_moved_character(self):
        with self.assertRaises(AssertionError):
            self.send((409,'a',10,self.stale,'same'),revisions=(10,))
        for req, version, target in [('a',11,'same'), ('b',10,'same'), ('b',11,'other')]:
            with self.assertRaises(AssertionError):
                self.send((409,'a',10,self.stale,'same'),(200,req,version,dict(self.ok,request_id=req),target))
        self.battle.world.state.side_effect = [dict(map='006'), dict(map='057')]
        with self.assertRaises(AssertionError):
            self.send((409,'a',10,self.stale,'same'))

    def test_rejections_are_bounded(self):
        with self.assertRaisesRegex(AssertionError,'three consecutive'):
            self.send(*[(409,req,10+i,self.stale,'same') for i,req in enumerate('abc')],revisions=(11,12,13))
        self.assertEqual(self.battle.command.call_count,3)
