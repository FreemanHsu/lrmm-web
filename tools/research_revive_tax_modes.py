#!/usr/bin/env python3
"""T335: exact, bounded TAX-stage analysis after a separately known base.

No pow implementation, target execution, runtime state, network or quote API.
The existing authenticated instruction models supply rational x87 arithmetic.
"""
import argparse
from functools import lru_cache
from fractions import Fraction
import json

from research_pet_revive_fee import uint, verify_archive
from research_runtime_math_symbols import (
    fixunsdfdi_model, round_fraction, verify as verify_libraries,
)

PRECISIONS = (24, 53, 64)
ROUNDINGS = ('nearest', 'down', 'up', 'zero')
MODES = tuple((p, r) for p in PRECISIONS for r in ROUNDINGS)
# Historical levels are context only. These bases are not observed powf outputs.
HYPOTHETICAL_BASES = ((16, 1024), (35, 7247), (38, 8901))
MASK = 0xffffffff


def check_mode(precision, rounding):
    if type(precision) is not int or (precision, rounding) not in MODES:
        raise ValueError('Unsupported x87 mode')


def multiplier(tax, precision, rounding):
    """FILD tax / exact 100, then FSTP binary32; normal masked completion."""
    uint(tax, 8, 'tax')
    check_mode(precision, rounding)
    return round_fraction(round_fraction(Fraction(tax, 100), precision, rounding),
                          24, rounding)


@lru_cache(maxsize=256)
def multiplier_variants(tax):
    uint(tax, 8, 'tax')
    return tuple(sorted({multiplier(tax, p, r) for p, r in MODES}))


def tax_stage(base, mult, precision, rounding):
    """Faithful rational arithmetic sequence, not a CPU emulator.

    base is the caller's already-truncated low u32. The multiplier must be one
    of the finite tax-byte division results; all intermediates are normal/zero
    and fit the conversion's signed integer operations in this domain.
    """
    uint(base, 32, 'base')
    check_mode(precision, rounding)
    if type(mult) not in (int, Fraction) or not 0 <= mult <= Fraction(3):
        raise ValueError('Multiplier domain')
    if round_fraction(mult, 24, 'nearest') != mult:
        raise ValueError('Multiplier must be binary32')
    if mult == 1:
        return base
    product = round_fraction(base * mult, precision, rounding)
    biased = round_fraction(product + Fraction(1, 2), precision, rounding)
    binary64 = round_fraction(biased, 53, rounding)
    return fixunsdfdi_model(binary64, precision, rounding) & MASK


def possible_fees(base, tax):
    """All 12 initialization modes x 12 fee modes; duplicates collapsed.

    Initialization and fee modes are deliberately independent. This covers a
    different initializing thread/CW, assuming neither mode changes mid-chain.
    Exception traps, arbitrary altered multipliers and pow are not modeled.
    """
    uint(base, 32, 'base')
    uint(tax, 8, 'tax')
    return tuple(sorted({tax_stage(base, m, p, r)
                         for m in multiplier_variants(tax) for p, r in MODES}))


def classify():
    rows = []
    for level, base in HYPOTHETICAL_BASES:
        fees = [possible_fees(base, tax) for tax in range(256)]
        rows.append({
            'historical_level_context_only': level,
            'hypothetical_known_base_u32': base,
            'tax_bytes': 256,
            'initialization_and_fee_mode_pairs_per_tax': len(MODES)**2,
            'mode_dependent_tax_bytes': [tax for tax, values in enumerate(fees)
                                         if len(values) != 1],
            'candidate_fees_by_tax': [list(values) for values in fees],
            'sufficient_powf_return_interval': [base, base + 1],
            'interval_upper_endpoint_exclusive': True,
            'powf_interval_proved': False,
        })
    return {
        'tool': 'T335', 'profile': 'exact_rational_tax_stage_mode_enumeration',
        'library_executed': False, 'exact_target_fee_verified': False,
        'fpu_state_known': False, 'runtime_symbol_binding_proved': False,
        'normal_masked_completion_required': True,
        'constant_mode_within_each_chain_required': True,
        'powf_correct_rounding_assumed': False,
        'raw_level_domain_proved': False,
        'rows': rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.parse_args()
    # Reuse existing archive authentication without reading full original files.
    verify_archive()
    verify_libraries()
    print(json.dumps(classify(), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
