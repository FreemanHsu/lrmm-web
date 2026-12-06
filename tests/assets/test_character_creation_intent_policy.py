"""Original name policy plus27B intention, no Manager or database traffic."""
import sys
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tools')]
from build_character_name_policy import extract_fixed_entries
from character_name_policy import CharacterNamePolicy
from character_creation_draft import CharacterCreationDraft, HEAD_OPTIONS
from character_creation_intent import CharacterCreationIntent


class OriginalCreationIntentPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy=CharacterNamePolicy(extract_fixed_entries())

    def test_actual_pinned_policy_positive_names_all_original_types_and_heads(self):
        # Values match the archived real03, supplied explicitly; no invented
        # server response and no claim of sending this request to the server.
        templates=[dict(type=i,str=4,dex=4,aim=4,luck=4,points=5) for i in range(4)]
        for kind in range(4):
            draft=CharacterCreationDraft(1,1,1,[],templates)
            draft.select_type(kind);draft.allocate('str',5)
            for head in HEAD_OPTIONS[kind]:
                draft.select_head(head)
                for name in ('12','170712345678'):
                    intent=CharacterCreationIntent('offline-policy-check',draft,name,self.policy)
                    self.assertEqual(len(intent.payload),27)
                    self.assertEqual(intent.payload[-12:],name.encode('ascii').ljust(12,b'\0'))
                    self.assertEqual(intent.public()['status'],'prepared')

    def test_actual_blocked_entry_never_yields_intent(self):
        entry=next(word for word in self.policy.blocked if 2<=len(word)<=12)
        draft=CharacterCreationDraft(1,1,1,[],[dict(type=i,str=4,dex=4,aim=4,luck=4,points=5) for i in range(4)])
        draft.allocate('str',5)
        with self.assertRaises(ValueError):
            CharacterCreationIntent('offline-policy-check',draft,entry.decode('ascii'),self.policy)
