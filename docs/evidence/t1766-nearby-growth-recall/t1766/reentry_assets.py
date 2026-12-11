"""Explicit actual970 root-accepted reference; no transport or business capability."""
import json
from pathlib import Path
from slot2_completed_growth_reference import CompletedGrowthReference, entry, equal
CONFIG = 'var/t1766/reference.json'
REFERENCE = CompletedGrowthReference(json.loads((Path(__file__).resolve().parents[2] / CONFIG).read_text()), flow='bounded_growth')
PINS = REFERENCE.PINS
EXTRA = (*REFERENCE.EXTRA, __file__, CONFIG)
OPAQUE_EVIDENCE = REFERENCE.OPAQUE_EVIDENCE
fixed = REFERENCE.fixed
load_reference = REFERENCE.load_reference
compare_fresh = REFERENCE.compare_fresh
