import _paths
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import starter_reward_configuration as configuration


class StarterConfigurationTests(unittest.TestCase):
    def test_reviewed_archives_rederive_without_live_claims(self):
        result = configuration.load_starter_configuration()
        self.assertEqual(result['manifest']['digest'],
                         'ea037220bd68c05736cd90982f769bc3b863e02758edec08fb1084d54e19d454')
        self.assertFalse(result['evidence']['live_configuration_verified'])
        self.assertFalse(result['evidence']['actual_reward_verified'])
        self.assertEqual(result['evidence']['scope'], 'archived_configuration_only')
        result['manifest']['pet_calls'].clear()
        self.assertEqual(len(configuration.load_starter_configuration()['manifest']['pet_calls']), 6)

    def test_missing_changed_and_oversized_evidence_never_falls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(configuration, '_ROOT', root):
                with self.assertRaises(FileNotFoundError):
                    configuration.load_starter_configuration()
                target = root / configuration._CONFIGURATION
                target.parent.mkdir(parents=True)
                for raw in (b'{}', b' ' * 65537):
                    target.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        configuration.load_starter_configuration()

    def test_model_drift_is_rejected_even_with_intact_evidence(self):
        derive = configuration.derive_expected_manifest
        def drift(items, monsters):
            result = copy.deepcopy(derive(items, monsters))
            result['pet_calls'][0]['resource'] = 999
            return result
        with patch.object(configuration, 'derive_expected_manifest', drift):
            with self.assertRaises(ValueError):
                configuration.load_starter_configuration()
