#!/usr/bin/env python3
"""Build T168 policy from exactly the three fixed, authorized original files.

Never reads configuration/ASM/account data, executes the EXE, or uses network.
Only the twelve necessary ASCII block entries are written, as hexadecimal;
stdout and build report contain counts and hashes, never word contents.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
import character_name_policy as policy
import research_character_names as research

OUTPUT = ROOT / 'var' / 't168-character-name-policy'
PRODUCTION_OUTPUT = ROOT / 'web/character-name-policy'
POLICY_FILE = 'character-name-policy.json'


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def extract_fixed_entries(client_root=None):
    """Verify original fingerprints and archived code, then derive ASCII bytes."""
    client = Path(client_root) if client_root is not None else research.CLIENT.parent
    exe = (client / 'MixMaster.exe').read_bytes()
    _require(hashlib.sha256(exe).hexdigest() == policy.SOURCE_SHA256['MixMaster.exe'],
             'Fixed EXE fingerprint differs')
    research.check_archive()
    for label, address, encoded, _ in research.WINDOWS:
        raw = bytes.fromhex(encoded)
        _require(research.pe_read(exe, address, len(raw)) == raw,
                 'Fixed EXE code window differs: ' + label)
    table = research.cipher_table()
    extracted = []
    for filename, size, digest, plain_digest, expected in research.FILTER_FILES:
        _require(digest == policy.SOURCE_SHA256[filename], 'Source identity differs')
        raw = (client / filename).read_bytes()
        _require(len(raw) == size and hashlib.sha256(raw).hexdigest() == digest,
                 'Fixed filter fingerprint differs: ' + filename)
        plain = bytes(value ^ table[511 - 2 * (i & 255)] ^ table[247] ^ table[500]
                      for i, value in enumerate(raw))
        _require(hashlib.sha256(plain).hexdigest() == plain_digest,
                 'Decoded filter fingerprint differs')
        _require(b'\0' not in plain, 'Unexpected filter NUL')
        tokens = [word for word in re.split(rb'[\r\n]+', plain) if word]
        _require(tokens and tokens[-1] == b'End' and tokens.count(b'End') == 1,
                 'Filter sentinel differs')
        words = tokens[:-1]
        stats = (len(words), len(set(words)), min(map(len, words)), max(map(len, words)),
                 sum(w.isascii() for w in words), sum(b' ' in w for w in words),
                 sum(w.isascii() and w.isdigit() for w in words))
        _require(stats == expected, 'Filter counts differ')
        extracted.append(tuple(w for w in words if w.isascii()))
    blocked, exceptions = extracted
    _require(not exceptions, 'ASCII exception semantics require new evidence')
    _require(all(w.isalnum() and not w.isdigit() for w in blocked),
             'ASCII filter domain differs')
    policy.CharacterNamePolicy(blocked)  # Pinned independently, not self-certified.
    return blocked


def build_policy(output=OUTPUT, client_root=None):
    output = Path(output).resolve()
    _require(output.is_relative_to(OUTPUT.resolve()) or output == PRODUCTION_OUTPUT, 'Output must stay in dedicated policy directory')
    _require(PRODUCTION_OUTPUT.resolve() == PRODUCTION_OUTPUT.absolute(), 'Production output must not be redirected')
    # A symlink for the entire output root must not redirect writing elsewhere.
    _require(OUTPUT.resolve() == OUTPUT.absolute(), 'Output root must not be redirected')
    blocked = extract_fixed_entries(client_root)
    document = {
        'profile': policy.PROFILE, 'algorithm': policy.ALGORITHM,
        'source_sha256': dict(policy.SOURCE_SHA256), 'counts': dict(policy.COUNTS),
        'canonical_sha256': policy.CANONICAL_SHA256,
        'ascii_blocked_hex': [word.hex() for word in blocked],
    }
    encoded = (json.dumps(document, sort_keys=True, indent=2) + '\n').encode('ascii')
    report = {'status': 'passed', 'profile': policy.PROFILE, 'counts': dict(policy.COUNTS),
              'canonical_sha256': policy.CANONICAL_SHA256,
              'policy_sha256': hashlib.sha256(encoded).hexdigest(),
              'source_sha256': dict(policy.SOURCE_SHA256),
              'source_windows_checked': len(research.WINDOWS)}
    output.mkdir(parents=True, exist_ok=True)
    for filename, content in ((POLICY_FILE, encoded), ('build-report.json',
            (json.dumps(report, sort_keys=True, indent=2) + '\n').encode('ascii'))):
        destination = output / filename
        _require(not destination.is_symlink(), 'Output file must not be redirected')
        destination.write_bytes(content)
    policy.load_policy(output / POLICY_FILE)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--client-root',type=Path)
    parser.add_argument('--output',type=Path,default=OUTPUT)
    args=parser.parse_args()
    print(json.dumps(build_policy(args.output,args.client_root), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
