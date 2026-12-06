"""Resource/configuration-free synthetic core and fail-closed loader tests."""
import _paths
from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import character_name_policy as names


class StringSubclass(str):
    pass


class CharacterNameCoreTests(unittest.TestCase):
    # Explicit synthetic tokens; never valid for the production policy loader.
    BLOCKED = (b'Bad', b'ZX7', b'Bad')

    def test_unchanged_bytes_boundaries_and_no_padding(self):
        for value in ('a0', 'Ab12', '123456789012', 'abcdefghijkL', 'bad', 'BAD'):
            self.assertEqual(names._validate_ascii_name(value, self.BLOCKED), value.encode('ascii'))
        for value in ('', 'a', 'a' * 13):
            with self.assertRaisesRegex(ValueError, '长度'):
                names._validate_ascii_name(value, self.BLOCKED)

    def test_case_sensitive_substrings_at_every_position(self):
        for word in self.BLOCKED:
            for prefix in ('', '0', 'ab12'):
                for suffix in ('', '1', 'XYZ'):
                    with self.assertRaisesRegex(ValueError, '过滤表'):
                        names._validate_ascii_name(prefix + word.decode() + suffix, self.BLOCKED)
        self.assertEqual(names._validate_ascii_name('bAdzx7', self.BLOCKED), b'bAdzx7')

    def test_unsupported_is_not_claimed_original_prohibition(self):
        for value in (' ab', 'ab ', 'a b', 'ab\n', 'ab\r', 'ab\t', 'a\0b',
                      'a_b', 'a-b', "a'b", 'a@b', 'a\x7fb', '名字', 'ＡＢ',
                      'éa', 'a\ud800', 'a🙂'):
            with self.assertRaisesRegex(ValueError, '尚未验证'):
                names._validate_ascii_name(value, self.BLOCKED)

    def test_strict_builtin_string(self):
        for value in (None, b'ab', bytearray(b'ab'), 12, True, [], {}, StringSubclass('ab')):
            with self.assertRaisesRegex(ValueError, '字符串'):
                names._validate_ascii_name(value, self.BLOCKED)

    def test_synthetic_tables_cannot_become_production_policies(self):
        with self.assertRaises(ValueError):
            names.CharacterNamePolicy(self.BLOCKED)
        for fake in (None, {}, self.BLOCKED, object()):
            with self.assertRaises(ValueError):
                names.validate_creation_name('Ab12', fake)
        forged = object.__new__(names.CharacterNamePolicy)
        object.__setattr__(forged, 'blocked', ())
        with self.assertRaises(ValueError):
            names.validate_creation_name('Ab12', forged)


class CharacterNameLoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='t168-unit-')
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'synthetic-policy.json'
        self.document = {
            'profile': names.PROFILE, 'algorithm': names.ALGORITHM,
            'source_sha256': dict(names.SOURCE_SHA256), 'counts': dict(names.COUNTS),
            'canonical_sha256': names.CANONICAL_SHA256,
            'ascii_blocked_hex': [b'Synthetic'.hex()] * 12,
        }

    def reject(self, document):
        self.path.write_text(json.dumps(document))
        with self.assertRaises(ValueError):
            names.load_policy(self.path)

    def test_self_asserted_and_recomputed_digest_cannot_weaken_filter(self):
        self.reject(self.document)
        altered = deepcopy(self.document)
        altered['canonical_sha256'] = hashlib.sha256(
            names.canonical_bytes((b'Synthetic',) * 12)).hexdigest()
        self.reject(altered)

    def test_strict_fields_types_counts_hashes_and_hex(self):
        for key in self.document:
            changed = deepcopy(self.document)
            del changed[key]
            self.reject(changed)
        self.reject(dict(self.document, extra=True))
        for key in self.document:
            for value in (None, True, 1, [], {}):
                changed = deepcopy(self.document)
                changed[key] = value
                self.reject(changed)
        for value in ('', '00', 'GG', '414A', '41 42', '41' * 27):
            changed = deepcopy(self.document)
            changed['ascii_blocked_hex'][0] = value
            self.reject(changed)
        for count in names.COUNTS:
            changed = deepcopy(self.document)
            changed['counts'][count] = False
            self.reject(changed)

    def test_missing_corrupt_duplicate_and_oversize_are_closed(self):
        with self.assertRaises(ValueError):
            names.load_policy(self.path)
        for raw in (b'\xff', b'{', b'[]', b'null', b' ' * 8193,
                    b'{"profile":"a","profile":"b"}',
                    b'{"nested":{"count":1,"count":1}}'):
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                names.load_policy(self.path)

    def test_import_does_not_read_resources_or_configuration(self):
        with patch.object(Path, 'open', side_effect=AssertionError('Unexpected file read')):
            importlib.reload(names)


if __name__ == '__main__':
    unittest.main()
