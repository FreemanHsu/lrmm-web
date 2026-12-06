"""T172 independent offline review; no resources, config, transport or cache.

Positive body/state tests use an explicit name-validation seam. They do not
claim to integrate the fixed source policy; rejection tests use its real gate.
"""
import _paths
from copy import deepcopy
import unittest
from unittest.mock import patch

import character_name_policy as names
from character_creation_draft import CharacterCreationDraft, HEAD_OPTIONS, STATS
from character_creation_intent import CharacterCreationIntent


class IntegerSubclass(int):
    pass


class StringSubclass(str):
    pass


class CreationIntentIndependentReviewTests(unittest.TestCase):
    EPOCH = 17
    SELECTION = 29
    # Explicit synthetic candidates, never a substitute production policy.
    CANDIDATES = {"A" + "7" * (length - 1): ("A" + "7" * (length - 1)).encode("ascii")
                  for length in range(2, 13)}
    SEAM_POLICY = object()

    def draft(self, kind=0, slot=0):
        templates = [dict(type=i, str=256 + i, dex=1024 + i,
                          aim=4096 + i, luck=16384 + i, points=10)
                     for i in range(4)]
        draft = CharacterCreationDraft(self.EPOCH, self.SELECTION, slot, [], templates)
        draft.select_type(kind)
        for stat, amount in zip(STATS, (1, 2, 3, 4)):
            draft.allocate(stat, amount)
        return draft

    def intent(self, draft=None, name="A7", request_id="review-172"):
        def explicit_candidate(value, policy):
            self.assertIs(policy, self.SEAM_POLICY)
            self.assertIn(value, self.CANDIDATES)
            return self.CANDIDATES[value]

        with patch("character_creation_intent.validate_creation_name",
                   side_effect=explicit_candidate) as gate:
            intent = CharacterCreationIntent(request_id, draft or self.draft(),
                                             name, self.SEAM_POLICY)
            gate.assert_called_once_with(name, self.SEAM_POLICY)
        return intent

    def pending(self):
        intent = self.intent()
        intent.begin(self.EPOCH, self.SELECTION)
        return intent

    def row(self, **changes):
        row = dict(slot=0, name="A7", type=0, level=1, stats=[11, 22, 33],
                   status=0, status_time=0, pets=[])
        row.update(changes)
        return row

    def stale_contexts(self):
        return ((16, 29), (17, 28), (18, 30), (True, 29), (17, True),
                (17.0, 29), (17, 29.0), ("17", 29), (17, "29"),
                (IntegerSubclass(17), 29), (17, IntegerSubclass(29)),
                (None, 29), (17, None))

    def test_wire_oracle_all_slots_types_heads_and_ascii_lengths(self):
        # Independent byte concatenation, not the production struct format.
        for kind in range(4):
            for head in HEAD_OPTIONS[kind]:
                for slot in range(3):
                    draft = self.draft(kind, slot)
                    draft.select_head(head)
                    values = (257 + kind, 1026 + kind, 4099 + kind,
                              16388 + kind, 0, head)
                    record = bytes([kind]) + b"".join(v.to_bytes(2, "little") for v in values)
                    for name, encoded in self.CANDIDATES.items():
                        with self.subTest(kind=kind, head=head, slot=slot, length=len(encoded)):
                            result = self.intent(draft, name)
                            expected = b"\x05" + record + bytes([slot]) + encoded + b"\0" * (12-len(encoded))
                            self.assertEqual(result.payload, expected)
                            self.assertEqual(len(result.payload), 27)
                            self.assertEqual(result.payload[10:12], b"\0\0")
                            self.assertEqual(result.payload[15:], expected[15:])

    def test_full_u16_budget_has_no_wrapping_or_delta_encoding(self):
        templates = [dict(type=i, str=0, dex=0, aim=0, luck=0, points=65535)
                     for i in range(4)]
        draft = CharacterCreationDraft(self.EPOCH, self.SELECTION, 2, [], templates)
        for stat, amount in zip(STATS, (32768, 16384, 8192, 8191)):
            draft.allocate(stat, amount)
        result = self.intent(draft)
        self.assertEqual(result.payload[2:12], bytes.fromhex("0080 0040 0020 ff1f 0000"))
        self.assertEqual(result.payload[14], 2)

    def test_rejected_draft_never_reaches_name_gate(self):
        incomplete = self.draft()
        incomplete.allocate("luck", -1)
        invalid = self.draft()
        invalid.invalidate()
        for draft in (incomplete, invalid, {"valid": True}, object()):
            with self.subTest(draft_type=type(draft).__name__):
                with patch("character_creation_intent.validate_creation_name") as gate:
                    with self.assertRaises(ValueError):
                        CharacterCreationIntent("review", draft, "A7", self.SEAM_POLICY)
                    gate.assert_not_called()

    def test_actual_policy_gate_rejects_forged_content_without_resources(self):
        before = self.draft().public()
        forged_policies = [None, {}, {"blocked": ()}, object()]
        for blocked in ((), (b"Synthetic",) * 12, [b"Synthetic"] * 12,
                        (b"",) * 12, (b"Synthetic",) * 11):
            forged = object.__new__(names.CharacterNamePolicy)
            object.__setattr__(forged, "blocked", blocked)
            forged_policies.append(forged)
        for policy in forged_policies:
            for name in ("A7", "123456789012"):
                draft = self.draft()
                with self.subTest(policy_type=type(policy).__name__, name=name):
                    with self.assertRaises(ValueError):
                        CharacterCreationIntent("review", draft, name, policy)
                    self.assertEqual(draft.public(), before)

    def test_validator_failure_propagates_without_changing_draft(self):
        draft = self.draft()
        before = draft.public()
        with patch("character_creation_intent.validate_creation_name",
                   side_effect=ValueError("synthetic rejection")) as gate:
            with self.assertRaisesRegex(ValueError, "synthetic rejection"):
                CharacterCreationIntent("review", draft, "A7", self.SEAM_POLICY)
            gate.assert_called_once_with("A7", self.SEAM_POLICY)
        self.assertEqual(draft.public(), before)

    def test_request_identity_is_strict_and_has_exact_boundary(self):
        for request_id in ("A", "A" * 80, "a_B-7"):
            self.assertEqual(self.intent(request_id=request_id).public()["request_id"], request_id)
        for request_id in ("", "A" * 81, "A\n", "A/B", "A B", "名字", True,
                           17, None, b"review", StringSubclass("review")):
            with self.subTest(request_id=repr(request_id)):
                with patch("character_creation_intent.validate_creation_name") as gate:
                    with self.assertRaises(ValueError):
                        CharacterCreationIntent(request_id, self.draft(), "A7", self.SEAM_POLICY)
                    gate.assert_not_called()

    def test_begin_rejection_is_atomic_and_valid_begin_is_single_use(self):
        intent = self.intent()
        prepared = intent.public()
        for context in self.stale_contexts():
            with self.subTest(context=context):
                with self.assertRaises(ValueError):
                    intent.begin(*context)
                self.assertEqual(intent.public(), prepared)
        intent.begin(self.EPOCH, self.SELECTION)
        pending = intent.public()
        with self.assertRaises(ValueError):
            intent.begin(self.EPOCH, self.SELECTION)
        self.assertEqual(intent.public(), pending)

    def test_unstarted_intent_does_not_accept_result_or_list(self):
        intent = self.intent()
        before = intent.public()
        self.assertEqual(intent.observe(b"\x05\0", self.EPOCH, self.SELECTION), "prepared")
        self.assertFalse(intent.observe_list([self.row()], self.EPOCH, self.SELECTION))
        self.assertEqual(intent.finish_unconfirmed(), "prepared")
        self.assertEqual(intent.public(), before)

    def test_stale_result_is_ignored_before_parsing_and_can_never_confirm(self):
        intent = self.pending()
        before = intent.public()
        for context in self.stale_contexts():
            for body in (b"\x05\0", object()):
                self.assertIsNone(intent.observe(body, *context))
                self.assertEqual(intent.public(), before)
        self.assertEqual(intent.finish_unconfirmed(), "unconfirmed")

    def test_every_unknown_result_is_atomic_then_owner_can_latch_unknown(self):
        intent = self.pending()
        before = intent.public()
        for code in range(3, 256):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    intent.observe(bytes([5, code]), self.EPOCH, self.SELECTION)
                self.assertEqual(intent.public(), before)
        for body in (None, "\x05\0", [5, 0], b"", b"\x05", b"\x05\0\0", b"\x02\0"):
            with self.assertRaises(ValueError):
                intent.observe(body, self.EPOCH, self.SELECTION)
            self.assertEqual(intent.public(), before)
        self.assertEqual(intent.finish_unconfirmed(), "unconfirmed")
        self.assertEqual(intent.observe(b"\x05\0", self.EPOCH, self.SELECTION), "unconfirmed")

    def test_all_terminal_outcomes_ignore_duplicate_late_and_malformed_results(self):
        for code, status in ((0, "created_unverified"), (1, "name_taken"),
                             (2, "slot_occupied"), (None, "unconfirmed")):
            intent = self.pending()
            if code is None:
                intent.finish_unconfirmed()
            else:
                intent.observe(bytearray([5, code]), self.EPOCH, self.SELECTION)
            before = intent.public()
            for body in (b"\x05\0", b"\x05\1", b"\x05\2", b"\x05\xff", object()):
                self.assertEqual(intent.observe(body, self.EPOCH, self.SELECTION), status)
                self.assertEqual(intent.observe(body, 999, 999), status)
            self.assertEqual(intent.finish_unconfirmed(), status)
            with self.assertRaises(ValueError):
                intent.begin(self.EPOCH, self.SELECTION)
            self.assertEqual(intent.public(), before)

    def test_02_cannot_resolve_pending_unknown_or_rejection(self):
        for state in ("pending", "unconfirmed", "name_taken", "slot_occupied"):
            intent = self.pending()
            if state == "unconfirmed":
                intent.finish_unconfirmed()
            elif state != "pending":
                intent.observe(bytes([5, 1 if state == "name_taken" else 2]), self.EPOCH, self.SELECTION)
            before = intent.public()
            self.assertFalse(intent.observe_list([self.row()], self.EPOCH, self.SELECTION))
            self.assertEqual(intent.public(), before)

    def test_02_validates_every_row_and_never_promotes_persistence(self):
        intent = self.pending()
        intent.observe(b"\x05\0", self.EPOCH, self.SELECTION)
        row = self.row()
        for wrong in (self.row(slot=1), self.row(name="a7"), self.row(type=1)):
            self.assertFalse(intent.observe_list([wrong], self.EPOCH, self.SELECTION))
        self.assertTrue(intent.observe_list([row], self.EPOCH, self.SELECTION))
        corroborated = intent.public()
        self.assertEqual(corroborated["status"], "created_unverified")
        for context in self.stale_contexts():
            self.assertFalse(intent.observe_list([], *context))
            self.assertEqual(intent.public(), corroborated)
        for bad_rows in ([row, row], [row, self.row(slot=1, pets=[{}])],
                         [row, self.row(slot=1, stats=[-1, 0, 0])],
                         [row, self.row(slot=3)], [row, {"slot": 1}], {}):
            with self.assertRaises(ValueError):
                intent.observe_list(bad_rows, self.EPOCH, self.SELECTION)
            self.assertEqual(intent.public(), corroborated)
        # A later complete empty list withdraws only memory corroboration.
        self.assertFalse(intent.observe_list([], self.EPOCH, self.SELECTION))
        self.assertEqual(intent.public()["status"], "created_unverified")
        self.assertFalse(intent.public()["listed"])

    def test_input_and_public_mutations_do_not_change_frozen_intent_or_peer(self):
        draft = self.draft()
        first = self.intent(draft)
        second = self.intent(draft, request_id="independent")
        before = deepcopy(first.public())
        payload = first.payload
        exposed = first.public()
        exposed.update(name="Other", slot=2, status="saved", listed=True)
        draft.allocate("str", -1)
        draft.select_type(3)
        draft.invalidate()
        self.assertEqual(first.public(), before)
        self.assertEqual(first.payload, payload)
        self.assertIs(type(first.payload), bytes)
        with self.assertRaises(AttributeError):
            first.payload = b"changed"
        first.begin(self.EPOCH, self.SELECTION)
        first.finish_unconfirmed()
        self.assertEqual(second.public()["status"], "prepared")


if __name__ == "__main__":
    unittest.main()
