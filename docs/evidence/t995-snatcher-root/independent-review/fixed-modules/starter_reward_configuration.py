"""Pinned deployment evidence for the first starter profile, not live config.

No caller-selected path, network access, credentials, or fallback defaults.
Changing deployment/configuration requires a new reviewed evidence binding.
"""
import copy
import hashlib
import json
from pathlib import Path

from starter_reward_manifest import derive_expected_manifest


_ROOT = Path(__file__).resolve().parent.parent
_CONFIGURATION = 'docs/evidence/t228-starter-manifest-01.json'
_CONFIGURATION_SHA = '7a0f1a0c87f244ea21e14b35af111f6aca21b9cf09f9d36ee4932dcd025ad739'
_DERIVED = 'docs/evidence/t229-starter-derived-manifest-01.json'
_DERIVED_SHA = '5bf959c0477369d353eea066fade6fa27bd1f6b8ee8c4d41ec653f73a7b9e302'


def _read(relative, expected):
    with (_ROOT / relative).open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Starter configuration evidence does not match reviewed bytes')
    return json.loads(raw)


def load_starter_configuration():
    """Return fresh manifest and provenance; never assert current server memory.

    File bytes are pinned before decoding. Re-derivation additionally catches a
    future model change incompatible with the reviewed configuration artifact.
    A missing or changed artifact disables this profile instead of guessing.
    """
    observed = _read(_CONFIGURATION, _CONFIGURATION_SHA)
    archived = _read(_DERIVED, _DERIVED_SHA)
    manifest = derive_expected_manifest(observed['items'], observed['monsters'])
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'),
                                         ensure_ascii=True, allow_nan=False)
    if (archived['input_evidence_sha256'] != _CONFIGURATION_SHA
            or archived['actual_game_claim'] is not False
            or canonical(manifest) != canonical(archived['manifest'])
            or manifest['configuration_status'] != 'supported'):
        raise ValueError('Starter manifest no longer matches reviewed derivation')
    return copy.deepcopy(dict(manifest=manifest, evidence=dict(
        configuration_ref=_CONFIGURATION, configuration_sha256=_CONFIGURATION_SHA,
        derived_ref=_DERIVED, derived_sha256=_DERIVED_SHA,
        observed_start_utc=observed['observed_start_utc'],
        observed_end_utc=observed['observed_end_utc'],
        model_commit=archived['model_commit'],
        scope='archived_configuration_only',
        live_configuration_verified=False, actual_reward_verified=False)))
