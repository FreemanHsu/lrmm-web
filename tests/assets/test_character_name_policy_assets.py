"""T168 fixed-source checks; never load settings or expand the source whitelist."""
import _paths
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import re
import string
import unittest
from unittest.mock import patch

import build_character_name_policy as builder
import character_name_policy as names
import research_character_names as research


class CharacterNamePolicyAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Missing sources fail this explicitly invoked asset suite; no silent skip.
        cls.output = builder.OUTPUT / 'asset-tests'
        cls.report = builder.build_policy(cls.output)
        cls.policy = names.load_policy(cls.output / builder.POLICY_FILE)
        exe = research.CLIENT.read_bytes()
        if hashlib.sha256(exe).hexdigest() != names.SOURCE_SHA256['MixMaster.exe']:
            raise ValueError('Independent EXE fingerprint differs')
        # Independent source-derived table, decoder, token splitting and digest.
        raw = research.pe_read(exe, 0x444b37, 0x445a00 - 0x444b37)
        stores = {0xb3: 0, 0x168: 0}
        for match in re.finditer(rb'\xc6\x44\x24(.)(.)|\xc6\x84\x24(.{4})(.)', raw, re.S):
            stores[int.from_bytes(match[1] or match[3], 'little')] = (match[2] or match[4])[0]
        table = bytes(stores[i] for i in range(0x14, 0x214))
        if hashlib.sha256(table).hexdigest() != '460db3e1f7d52b6c61fb0add50febee929fb09bb2f7d2d797b63dfa5eee1de8c':
            raise ValueError('Independent cipher fingerprint differs')
        cls.tables = []
        for filename, size, digest, plain_digest, _ in research.FILTER_FILES:
            data = (research.CLIENT.parent / filename).read_bytes()
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Independent raw fingerprint differs')
            plain = bytes(value ^ table[511 - ((i % 256) * 2)] ^ table[247] ^ table[500]
                          for i, value in enumerate(data))
            if hashlib.sha256(plain).hexdigest() != plain_digest:
                raise ValueError('Independent plaintext fingerprint differs')
            words = [word for word in plain.replace(b'\r', b'\n').split(b'\n') if word]
            if words.pop() != b'End' or b'End' in words:
                raise ValueError('Independent sentinel differs')
            cls.tables.append(words)

    def test_original_order_duplicates_canonical_hash_and_nonascii_exceptions(self):
        blocks, exceptions = self.tables
        ascii_blocks = tuple(word for word in blocks if all(c < 128 for c in word))
        self.assertEqual((len(blocks), len(exceptions), len(ascii_blocks), len(set(ascii_blocks))),
                         (7801, 6, 12, 11))
        self.assertTrue(ascii_blocks == self.policy.blocked, 'Original ASCII entries differ')
        self.assertTrue(all(w.isalnum() and not w.isdigit() for w in ascii_blocks))
        self.assertTrue(all(not w.isascii() for w in exceptions))
        serialized = json.dumps([word.hex() for word in ascii_blocks], separators=(',', ':')).encode()
        self.assertEqual(hashlib.sha256(serialized).hexdigest(), names.CANONICAL_SHA256)

    def test_candidate_matching_against_full_original_table(self):
        # Cover every original ASCII token at every possible offset, plus case
        # variants and a deterministic broad corpus. Diagnostics omit the words.
        candidates = {'T151Probe7', '123456789012'}
        for block in self.policy.blocked:
            for offset in range(13 - len(block)):
                candidate = '9' * offset + block.decode('ascii') + '8' * (12 - offset - len(block))
                candidates.update((candidate, candidate.lower(), candidate.upper(), candidate.swapcase()))
        rng = random.Random(168)
        for _ in range(2000):
            candidates.add(''.join(rng.choice(string.ascii_letters + string.digits)
                                  for _ in range(rng.randrange(2, 13))))
        hit_count = 0
        for candidate in sorted(candidates):
            encoded = candidate.encode('ascii')
            expected_hit = any(word in encoded for word in self.tables[0])
            try:
                result = names.validate_creation_name(candidate, self.policy)
            except ValueError:
                self.assertTrue(expected_hit, 'Unexpected original-source rejection')
                hit_count += 1
            else:
                self.assertFalse(expected_hit, 'Original-source filter bypass')
                self.assertTrue(result == encoded, 'Name changed during validation')
        self.assertGreater(hit_count, 100)

    def test_actual_policy_tampering_cannot_self_certify(self):
        original = json.loads((self.output / builder.POLICY_FILE).read_text())
        destination = self.output / 'tampered-policy.json'
        for mode in ('replace', 'remove', 'reorder', 'source', 'extra', 'count'):
            document = deepcopy(original)
            if mode == 'replace':
                document['ascii_blocked_hex'][0] = b'ZZZZ'.hex()
            elif mode == 'remove':
                document['ascii_blocked_hex'].pop()
            elif mode == 'reorder':
                document['ascii_blocked_hex'].reverse()
            elif mode == 'source':
                document['source_sha256']['mixmaster.fil'] = '0' * 64
            elif mode == 'extra':
                document['allow_all'] = True
            else:
                document['counts']['ascii_exceptions'] = False
            for recompute in (False, True):
                if recompute:
                    document['canonical_sha256'] = hashlib.sha256(json.dumps(
                        document['ascii_blocked_hex'], separators=(',', ':')).encode()).hexdigest()
                destination.write_text(json.dumps(document))
                with self.assertRaises(ValueError):
                    names.load_policy(destination)

    def test_repeat_build_and_read_whitelist(self):
        actual_read = Path.read_bytes
        accessed = []

        def audited_read(path):
            accessed.append(path)
            return actual_read(path)

        with patch.object(Path, 'read_bytes', audited_read):
            repeated = builder.build_policy(builder.OUTPUT / 'asset-tests-repeat')
        self.assertEqual(accessed, [research.CLIENT] + [research.CLIENT.parent / name
                         for name in ('mixmaster.fil', 'mixmaster_new.fil')])
        self.assertEqual(repeated, self.report)
        first = (self.output / builder.POLICY_FILE).read_bytes()
        second = (builder.OUTPUT / 'asset-tests-repeat' / builder.POLICY_FILE).read_bytes()
        self.assertTrue(first == second, 'Build is not deterministic')

    def test_valid_policy_strict_schema_and_in_memory_tampering(self):
        original = json.loads((self.output / builder.POLICY_FILE).read_text())
        destination = self.output / 'invalid-schema.json'
        variants = []
        for key in original:
            changed = deepcopy(original)
            del changed[key]
            variants.append(changed)
            for value in (None, True, 1, [], {}, 'unsupported'):
                changed = deepcopy(original)
                changed[key] = value
                variants.append(changed)
        for key in original['counts']:
            for value in (False, float(original['counts'][key]), -1):
                changed = deepcopy(original)
                changed['counts'][key] = value
                variants.append(changed)
        for changed in variants:
            destination.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                names.load_policy(destination)
        loaded = names.load_policy(self.output / builder.POLICY_FILE)
        object.__setattr__(loaded, 'blocked', ())
        with self.assertRaises(ValueError):
            names.validate_creation_name('Ab12', loaded)

    def test_changed_source_fails_before_output(self):
        original_read = Path.read_bytes
        for target in (research.CLIENT, research.CLIENT.parent / 'mixmaster.fil',
                       research.CLIENT.parent / 'mixmaster_new.fil'):
            def changed(path):
                raw = original_read(path)
                return bytes([raw[0] ^ 1]) + raw[1:] if path == target else raw
            with patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
                builder.extract_fixed_entries()


if __name__ == '__main__':
    unittest.main()
