"""Pure body/terminal tests; name-policy validation is an explicit test seam."""
import _paths
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
from character_creation_draft import CharacterCreationDraft, HEAD_OPTIONS
from character_creation_intent import CharacterCreationIntent


class CreationIntentTests(unittest.TestCase):
    def draft(self, character_type=0):
        templates=[dict(type=i,str=4+i,dex=5+i,aim=6+i,luck=7+i,points=5) for i in range(4)]
        draft=CharacterCreationDraft(8,9,1,[],templates)
        draft.select_type(character_type);draft.allocate('str',5)
        return draft

    def intent(self, draft=None, name='Probe1707', request_id='test-request'):
        with patch('character_creation_intent.validate_creation_name', side_effect=lambda value,policy:value.encode('ascii')) as validate:
            result=CharacterCreationIntent(request_id,draft or self.draft(),name,object())
            validate.assert_called_once()
            return result

    def test_original27_byte_record_and_deterministic_short_name_fill(self):
        intent=self.intent()
        self.assertEqual(intent.payload,bytes.fromhex('05 00 0900 0500 0600 0700 0000 7921 01')+b'Probe1707\0\0\0')
        self.assertEqual(len(intent.payload),27)
        self.assertEqual(intent.public()['status'],'prepared')

    def test_full12_name_has_no_added13th_byte(self):
        result=self.intent(name='123456789012')
        self.assertEqual(result.payload[-12:],b'123456789012')
        self.assertEqual(len(result.payload),27)

    def test_all_types_and_heads_preserve_actual_template_attributes(self):
        for kind in range(4):
            draft=self.draft(kind)
            for head in HEAD_OPTIONS[kind]:
                draft.select_head(head)
                result=self.intent(draft)
                self.assertEqual(struct.unpack('<B6H',result.payload[1:14]),(kind,9+kind,5+kind,6+kind,7+kind,0,head))
                self.assertEqual(result.payload[14],1)

    def test_unallocated_invalidated_or_non_model_rejected(self):
        draft=self.draft();draft.allocate('str',-1)
        with self.assertRaises(ValueError):self.intent(draft)
        draft=self.draft();draft.invalidate()
        with self.assertRaises(ValueError):self.intent(draft)
        with self.assertRaises(ValueError):self.intent({'valid':True})

    def test_real_policy_validation_cannot_be_bypassed_by_sending_ascii(self):
        with self.assertRaises(ValueError):
            CharacterCreationIntent('test',self.draft(),'123456',object())

    def test_name_filter_failure_does_not_mutate_draft(self):
        draft=self.draft();before=draft.public()
        with patch('character_creation_intent.validate_creation_name',side_effect=ValueError('blocked')):
            with self.assertRaises(ValueError):CharacterCreationIntent('test',draft,'Probe',object())
        self.assertEqual(draft.public(),before)

    def test_strict_request_id_and_current_begin_only_once(self):
        for rid in ('','a'*81,'bad space',None,1,True):
            with self.assertRaises(ValueError):self.intent(request_id=rid)
        result=self.intent()
        for identity in ((True,9),(8,True),(7,9),(8,10)):
            with self.assertRaises(ValueError):result.begin(*identity)
        result.begin(8,9)
        with self.assertRaises(ValueError):result.begin(8,9)

    def test_public_and_payload_immutable_under_draft_or_view_change(self):
        draft=self.draft();result=self.intent(draft);body=result.payload;public=result.public()
        public['name']='changed';draft.select_type(3)
        self.assertEqual(result.payload,body)
        self.assertEqual(result.public()['name'],'Probe1707')

    def test_each_known_result_latches_and_zero_never_means_saved(self):
        for code,status in enumerate(('created_unverified','name_taken','slot_occupied')):
            result=self.intent();result.begin(8,9)
            self.assertEqual(result.observe(bytes([5,code]),8,9),status)
            self.assertEqual(result.observe(bytes([5,(code+1)%3]),8,9),status)
            self.assertEqual(result.finish_unconfirmed(),status)
            self.assertFalse(result.public()['listed'])

    def test_old_context_and_unknown_code_leave_pending(self):
        result=self.intent();result.begin(8,9)
        for identity in ((True,9),(8,True),(7,9),(8,10)):
            self.assertIsNone(result.observe(b'\x05\0',*identity))
        for body in (b'',b'\x05',b'\x05\x03',b'\x05\0\0',b'\x06\0'):
            with self.assertRaises(ValueError):result.observe(body,8,9)
        self.assertEqual(result.public()['status'],'pending')

    def test_ambiguous_result_never_reopens_or_accepts_late_success(self):
        result=self.intent();result.begin(8,9)
        self.assertEqual(result.finish_unconfirmed(),'unconfirmed')
        self.assertEqual(result.observe(b'\x05\0',8,9),'unconfirmed')
        with self.assertRaises(ValueError):result.begin(8,9)

    def test_list_only_corroborates_exact_slot_name_type_and_no_durable_claim(self):
        row=dict(slot=1,name='Probe1707',type=0,level=1,stats=[1,2,3],status=0,status_time=0,pets=[])
        result=self.intent();result.begin(8,9);result.observe(b'\x05\0',8,9)
        for wrong in (dict(row,slot=2),dict(row,name='Other'),dict(row,type=1)):
            self.assertFalse(result.observe_list([wrong],8,9))
        self.assertFalse(result.observe_list([row],7,9))
        self.assertTrue(result.observe_list([row],8,9))
        self.assertEqual(result.public()['status'],'created_unverified')
        self.assertTrue(result.public()['listed'])
        before=deepcopy(result.public())
        with self.assertRaises(ValueError):result.observe_list([row,row],8,9)
        self.assertEqual(result.public(),before)
