from pathlib import Path
import sys,json,hashlib
R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
from test_slot2_completed_growth_reference import config,CASES
cfg=config(CASES[-1]);(R/'var/t1753/reference.json').write_text(json.dumps(cfg,indent=2)+'\n')
(R/'var/t1753/reentry_assets.py').write_text('''"""Explicit actual959 root-accepted reference; no transport or business capability."""
import json
from pathlib import Path
from slot2_completed_growth_reference import CompletedGrowthReference, entry, equal
CONFIG = 'var/t1753/reference.json'
REFERENCE = CompletedGrowthReference(json.loads((Path(__file__).resolve().parents[2] / CONFIG).read_text()))
PINS = REFERENCE.PINS
EXTRA = (*REFERENCE.EXTRA, __file__, CONFIG)
OPAQUE_EVIDENCE = REFERENCE.OPAQUE_EVIDENCE
fixed = REFERENCE.fixed
load_reference = REFERENCE.load_reference
compare_fresh = REFERENCE.compare_fresh
''')
