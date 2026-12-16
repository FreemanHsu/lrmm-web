"""Two isolated, synthetic accounts and one exchange of an ordinary potion."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import tempfile
import unittest

import _paths
from guild_delivery import Delivery, participant
from guild_store_item import StoreRoundTrip
import test_guild_store_item as old

EMPTY = old.EMPTY
FULL = old.listing(17)
MEMBERS = ((1,12,'East',False),(2,10,'West',False),(4,10,'South',False))


def actor(giving, members=MEMBERS, slot=None):
    from types import SimpleNamespace
    owner,rank,slot0 = ('East',12,2) if giving else ('West',10,0)
    party = SimpleNamespace(name=owner,owner=(11 if giving else 22,slot0 if slot is None else slot))
    rows = [(i,g,n,n==owner) for i,g,n,_ in members]
    return participant((21,4,party,owner,7,'Pines',rank),rows,'West')


def bag(count=12):
    result = old.world(count)
    pocket = result['inventory']['pocket']
    pocket['6'] = dict(pocket.pop('21'),slot=6)
    result['player']['gold'] = 230
    return result


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        for d in ('sender','receiver','exchange'):
            (self.root/d).mkdir()
        self.shared = self.root/'exchange'/'progress.json'
        self.a,self.b = actor(True),actor(False)

    def load(self,giving):
        return Delivery(self.root/('sender' if giving else 'receiver')/'delivery.json',self.shared)

    def ready(self):
        self.load(False).prepare(self.b,100,101,5,bag(),EMPTY)

    def send(self):
        self.ready()
        a = self.load(True)
        t = a.begin('give',self.a,20,21,4,old.world(),EMPTY)
        a.observe(t,self.a,21,4,old.change(),old.world(9))
        a.observe(t,self.a,21,4,FULL,old.world(9))
        return a

    def give(self):
        self.send()
        self.load(True).verify(self.a,22,old.world(9),FULL)

    def take(self):
        self.give()
        b = self.load(False)
        t = b.begin('take',self.b,104,105,6,bag(),FULL)
        b.observe(t,self.b,105,6,EMPTY,bag())
        b.observe(t,self.b,105,6,old.change(13,slot=6),bag(13))
        return b

    def test_opposite_orders_distinct_epochs_slots_and_independent_saves(self):
        self.take()
        b = self.load(False)
        self.assertEqual(b.verify(self.b,106,bag(13),EMPTY),'received')
        self.assertEqual(self.load(True).verify(self.a,23,old.world(9),EMPTY),'reviewed')
        with self.assertRaises(ValueError):
            self.load(False).check_idle()
        self.assertEqual(self.load(False).verify(self.b,107,bag(13),EMPTY),'delivered')
        self.load(True).release_sender(self.a,24,old.world(9))
        for giving in (True,False):
            self.load(giving).check_idle()
            with self.assertRaises(ValueError):
                self.load(giving).prepare(self.b,111,111,9,bag(),EMPTY)
        for token in ('West','East','South','Pines','inventory','gold','pocket','owner','members'):
            self.assertNotIn(token,self.shared.read_text())
        self.assertEqual(old.world()['inventory']['pocket']['21']['count']+12,9+13)

    def reviewed(self):
        self.take()
        self.load(False).verify(self.b,106,bag(13),EMPTY)
        self.load(True).verify(self.a,23,old.world(9),EMPTY)

    def test_sender_does_not_unlock_on_first_final_before_peer(self):
        self.reviewed()
        with self.assertRaises(ValueError):
            self.load(True).check_idle()
        with self.assertRaises(ValueError):
            self.load(True).release_sender(self.a,24,old.world(9))
        with self.assertRaises(ValueError):
            self.load(False).verify(self.b,107,bag(12),EMPTY)
        for who in (True,False):
            with self.assertRaises(ValueError):
                self.load(who).check_idle()

    def test_sender_release_pins_new_login_roster_balance_slot_and_reservation(self):
        self.reviewed()
        self.load(False).verify(self.b,107,bag(13),EMPTY)
        other = actor(True,MEMBERS[:2]+((8,10,'South',False),))
        changed = old.world(9)
        changed['player']['gold'] -= 1
        for key,login,world in [(self.a,23,old.world(9)),(other,24,old.world(9)),
                                (self.a,24,changed),(self.b,24,old.world(9))]:
            with self.assertRaises(ValueError):
                self.load(True).release_sender(key,login,world)
        progress = self.load(True).progress
        saved = progress.value
        for bad in [dict(slot=18),dict(reservation='a'*64),dict(stage='delivered')]:
            progress.write(dict(saved,**bad))
            with self.assertRaises(ValueError):
                self.load(True).release_sender(self.a,24,old.world(9))
        with self.assertRaises(ValueError):
            self.load(True).check_idle()

    def test_shared_receipt_replaced_between_launch_and_roster(self):
        self.reviewed()
        self.load(False).verify(self.b,107,bag(13),EMPTY)
        a = self.load(True)
        progress = self.load(False).progress
        progress.write(dict(progress.value,reservation='b'*64))
        with self.assertRaises(ValueError):
            a.release_sender(self.a,24,old.world(9))
        self.assertIsNone(self.load(True).store.value['closed'])

    def test_failed_receiver_publication_never_releases_sender(self):
        self.reviewed()
        b = self.load(False)
        with patch.object(b.progress,'write',side_effect=OSError('disk')):
            with self.assertRaises(OSError):
                b.verify(self.b,107,bag(13),EMPTY)
        for who in (True,False):
            with self.assertRaises(ValueError):
                self.load(who).check_idle()
        with self.assertRaises(ValueError):
            self.load(True).release_sender(self.a,24,old.world(9))

    def test_missing_receiver_and_uncertain_delivery_do_not_authorize_take(self):
        a = self.load(True)
        with self.assertRaises(ValueError):
            a.begin('give',self.a,20,21,4,old.world(),EMPTY)
        self.ready()
        a = self.load(True)
        t = a.begin('give',self.a,20,21,4,old.world(),EMPTY)
        a.observe(t,self.a,21,4,FULL,old.world())
        a.interrupt()
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,22,old.world(9),FULL)
        with self.assertRaises(ValueError):
            self.load(False).begin('take',self.b,104,105,6,bag(),FULL)
        with self.assertRaises(ValueError):
            self.load(True).check_idle()

    def test_old_personal_cycle_cannot_be_used_as_cross_account_proof(self):
        c = StoreRoundTrip(self.root/'sender'/'guild-store-item.json')
        t = c.begin('deposit',old.KEY,1,1,1,old.world(),EMPTY)
        c.observe(t,old.KEY,1,1,old.change(),old.world(9))
        c.observe(t,old.KEY,1,1,FULL,old.world(9))
        c.verify(old.KEY,2,old.world(9),FULL)
        with self.assertRaises(ValueError):
            self.load(False).begin('take',self.b,104,105,6,bag(),FULL)

    def test_relogin_mismatch_is_permanent(self):
        self.take()
        b = self.load(False)
        with self.assertRaises(ValueError):
            b.verify(self.b,106,bag(12),EMPTY)
        with self.assertRaises(ValueError):
            self.load(False).verify(self.b,107,bag(13),EMPTY)
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,23,old.world(9),EMPTY)

    def test_no_take_from_wrong_slot_stack_grade_identity_or_entry(self):
        self.give()
        for name,login,world,listing in [
            (self.b,101,bag(),FULL),(self.b,104,bag(),old.listing(18)),
            (self.b,104,bag(),old.listing(17,count=2)),(self.b,104,bag(13),FULL),
            (self.a,104,bag(),FULL),(actor(False,slot=2),104,bag(),FULL),
            (actor(False,MEMBERS[:2]+((88,10,'South',False),)),104,bag(),FULL)]:
            with self.assertRaises(ValueError):
                self.load(False).begin('take',name,login,105,6,world,listing)
        with self.assertRaises(ValueError):
            actor(False,(MEMBERS[0],(2,11,'West',False),MEMBERS[2]))
        with self.assertRaises(ValueError):
            self.load(False).prepare(self.b,104,105,6,bag(),EMPTY)

    def test_duplicate_ticket_and_rolled_membership(self):
        self.ready()
        a = self.load(True)
        ticket = a.begin('give',self.a,20,21,4,old.world(),EMPTY)
        a.observe(ticket,self.a,21,4,FULL,old.world())
        with self.assertRaises(ValueError):
            a.observe(ticket,self.a,21,4,FULL,old.world())
        with self.assertRaises(ValueError):
            a.observe(ticket,self.a,21,4,old.change(),old.world(9))
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,22,old.world(9),FULL)

    def test_new_session_after_pair_required_before_take(self):
        self.send()
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,21,old.world(9),FULL)
        with self.assertRaises(ValueError):
            self.load(False).begin('take',self.b,104,105,6,bag(),FULL)

    def test_wrong_membership_or_other_online_member(self):
        with self.assertRaises(ValueError):
            participant(old.SCOPE,old.ROWS,'West')
        changed = deepcopy(self.a)
        changed['members'][0][0] = True
        self.ready()
        with self.assertRaises(ValueError):
            self.load(True).begin('give',changed,20,21,4,old.world(),EMPTY)

    def test_losing_writer_cannot_arm_another_give(self):
        self.ready()
        first,stale = self.load(True),self.load(True)
        first.begin('give',self.a,20,21,4,old.world(),EMPTY)
        with self.assertRaises(ValueError):
            stale.begin('give',self.a,20,21,4,old.world(),EMPTY)
        self.assertTrue(stale.store.faulted)
        self.assertIsNone(stale.live)

    def test_failed_private_durability_never_arms_the_recipient(self):
        a = self.send()
        with patch.object(a.store,'write',side_effect=OSError('disk')):
            with self.assertRaises(OSError):
                a.verify(self.a,22,old.world(9),FULL)
        with self.assertRaises(ValueError):
            self.load(False).begin('take',self.b,104,105,6,bag(),FULL)

    def test_failed_publication_keeps_both_frozen(self):
        self.take()
        self.load(False).verify(self.b,106,bag(13),EMPTY)
        a = self.load(True)
        with patch.object(a.progress,'write',side_effect=OSError('disk')):
            with self.assertRaises(OSError):
                a.verify(self.a,23,old.world(9),EMPTY)
        for giving in (True,False):
            with self.assertRaises(ValueError):
                self.load(giving).check_idle()
        self.assertIsNone(self.load(True).store.value['closed'])
        with self.assertRaises(ValueError):
            self.load(False).verify(self.b,107,bag(13),EMPTY)

    def test_stale_receiver_cannot_change_original_reservation(self):
        self.give()
        path = self.root/'receiver'/'delivery.json'
        saved = path.read_bytes()
        b = self.load(False)
        p = b.progress.value
        b.progress.write(dict(p,reservation='f'*64))
        with self.assertRaises(ValueError):
            b.begin('take',self.b,104,105,6,bag(),FULL)
        self.assertEqual(path.read_bytes(),saved)

    def test_recipient_partial_or_unrelated_delta_blocks_both_sides(self):
        self.give()
        b = self.load(False)
        t = b.begin('take',self.b,104,105,6,bag(),FULL)
        with self.assertRaises(ValueError):
            b.observe(t,self.b,105,6,old.change(13,slot=21),bag(13))
        for giving in (False,True):
            with self.assertRaises(ValueError):
                self.load(giving).check_idle()
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,23,old.world(9),EMPTY)

    def test_no_release_before_independent_final_clerk_checks(self):
        self.take()
        self.load(False).verify(self.b,106,bag(13),EMPTY)
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,22,old.world(9),EMPTY)
        with self.assertRaises(ValueError):
            self.load(True).verify(self.a,23,old.world(9),FULL)
        with self.assertRaises(ValueError):
            self.load(False).verify(self.b,107,bag(13),EMPTY)
