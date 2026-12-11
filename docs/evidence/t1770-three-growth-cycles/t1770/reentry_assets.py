"""Explicit actual972 root-accepted reference; no transport or business capability."""
import json
from pathlib import Path
from slot2_completed_growth_reference import CompletedGrowthReference, entry, equal
CONFIG = 'var/t1770/reference.json'
REFERENCE = CompletedGrowthReference(json.loads((Path(__file__).resolve().parents[2] / CONFIG).read_text()), flow='bounded_growth')
PINS = REFERENCE.PINS
EXTRA = (*REFERENCE.EXTRA, __file__, CONFIG)
OPAQUE_EVIDENCE = REFERENCE.OPAQUE_EVIDENCE
fixed = REFERENCE.fixed
load_reference = REFERENCE.load_reference
compare_fresh = REFERENCE.compare_fresh

import importlib.util
from test_storage_expansion_recovery import utc_seconds
from live_owned_session import require
_zspec=importlib.util.spec_from_file_location('_t1770_zero_business',Path(__file__).parent/'zero_business.py')
zero=importlib.util.module_from_spec(_zspec);_zspec.loader.exec_module(zero)
PINS={**PINS,**zero.PINS};EXTRA=(*EXTRA,*zero.EXTRA);OPAQUE_EVIDENCE=(*OPAQUE_EVIDENCE,*zero.OPAQUE_EVIDENCE)
def load_reference():
 ref=REFERENCE.load_reference();continued=zero.verify(REFERENCE)
 ref['zero_business_continuation']=continued
 return ref
def compare_fresh(fresh,rows,*,current_start,current_fresh):
 continued=zero.verify(REFERENCE)
 require(fresh['epoch']>continued['offline_epoch']and utc_seconds(current_start['utc'])>=utc_seconds(continued['clock_end']['utc']),'Fresh after latest actual974 normal close, no implicit adoption')
 proof=REFERENCE.compare_fresh(fresh,rows,current_start=current_start,current_fresh=current_fresh)
 proof['zero_business_continuation_epoch']=continued['epoch'];return proof

_aspec=importlib.util.spec_from_file_location('_t1770_auth_continuation',Path(__file__).parent/'auth_continuation.py')
auth_continuation=importlib.util.module_from_spec(_aspec);_aspec.loader.exec_module(auth_continuation)
PINS={**PINS,**auth_continuation.PINS};EXTRA=(*EXTRA,*auth_continuation.EXTRA);OPAQUE_EVIDENCE=(*OPAQUE_EVIDENCE,*auth_continuation.OPAQUE_EVIDENCE)
def latest_continuation():
 return auth_continuation.verify(zero.verify(REFERENCE))
def load_reference():
 ref=REFERENCE.load_reference();ref['auth_only_continuation']=latest_continuation();return ref
def compare_fresh(fresh,rows,*,current_start,current_fresh):
 continued=latest_continuation()
 require(fresh['epoch']>continued['terminal']['epoch']and utc_seconds(current_start['utc'])>=utc_seconds(continued['closed_utc']),'Fresh after owned auth cancel981; no old offline adoption')
 proof=REFERENCE.compare_fresh(fresh,rows,current_start=current_start,current_fresh=current_fresh)
 proof.update(zero_business_continuation_epoch=974,auth_only_continuation_offline_epoch=981);return proof
