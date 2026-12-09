"""Offline evidence regression: no server requests or invented cast success."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('owner_poison_research', ROOT/'tools/research_owner_poison.py')
research = importlib.util.module_from_spec(spec)
spec.loader.exec_module(research)


class OwnerPoisonContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = json.loads(research.ARCHIVE.read_bytes())

    def test_committed_evidence_keeps_pk_gate_and_no_live_claim(self):
        result = research.check(deepcopy(self.archive))
        self.assertEqual((result['skill'],result['level']), (23,3))
        self.assertFalse(result['monster_target_allowed'])
        self.assertFalse(result['live_verified'])
        self.assertFalse(result['current_configuration_verified'])

    def test_capability_catalog_cannot_replace_actual_learned_list(self):
        a = deepcopy(self.archive)
        a['history'][0]['skills'][11]['skill'] = 9
        with self.assertRaisesRegex(ValueError,'Historical projection'):
            research.check(a)

    def test_monster_mask_cannot_be_broadened_by_decoded_metadata(self):
        a = deepcopy(self.archive)
        a['rows'][2]['property']['targetClass'] = 't0000001'
        with self.assertRaisesRegex(ValueError,'Property projection'):
            research.check(a)

    def test_even_rehashed_raw_mask_cannot_expand_supported_targets(self):
        a = deepcopy(self.archive)
        row = a['rows'][2]
        raw = bytes.fromhex(row['property_source']['hex']).replace(b't0000000',b't0000001')
        row['property_source'].update(hex=raw.hex(),sha256=research.sha(raw))
        row['property'] = research.decoder()(raw)
        with self.assertRaisesRegex(ValueError,'Poison target scope'):
            research.check(a)

    def test_cost_and_duration_cannot_drift_from_exact_level(self):
        for field in ('consumedMp','continuityTime','coolTime'):
            with self.subTest(field=field):
                a = deepcopy(self.archive)
                a['rows'][2]['data'][field] += 1
                with self.assertRaisesRegex(ValueError,'Data projection'):
                    research.check(a)

    def test_missing_or_corrupt_machine_window_rejected(self):
        a = deepcopy(self.archive)
        a['windows'].pop()
        with self.assertRaisesRegex(ValueError,'Finite windows'):
            research.check(a)
        a = deepcopy(self.archive)
        a['windows'][0]['hex'] = '00'+a['windows'][0]['hex'][2:]
        with self.assertRaisesRegex(ValueError,'Window integrity'):
            research.check(a)

    def test_original_sources_are_not_deployed_or_live_evidence(self):
        for field in ('current_configuration_verified','live_verified'):
            with self.subTest(field=field):
                a = deepcopy(self.archive)
                a[field] = True
                with self.assertRaisesRegex(ValueError,'Evidence scope'):
                    research.check(a)


if __name__=='__main__':
    unittest.main()
