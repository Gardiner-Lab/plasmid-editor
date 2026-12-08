"""
Melting temperature of a primer, by a method the lab chooses, and the conditions it assumes.

Three methods, each a preset of conditions that can be changed:

``oligocalc`` (the default)
    The nearest-neighbour Tm of OligoCalc 3.19 (Kibbe 2007, Nucleic Acids Res 35:W43-W46), written
    here from its published method rather than copied: the stacking values of Sugimoto et al. (1996),
    a helix initiation of 3.4 kcal/mol taken from the enthalpy, the primer at its full concentration,
    and a monovalent salt correction of 7.21 ln[Na+]. Magnesium and dNTPs are not used. Whole degrees,
    as OligoCalc shows them. Defaults 50 nM primer and 50 mM Na+, as OligoCalc's.
``primer3``
    primer3's own Tm (SantaLucia 1998, with its salt correction for Mg2+ and dNTPs): what Primer-BLAST
    shows. Defaults are primer3's: 50 nM primer, 50 mM Na+, 1.5 mM Mg2+, 0.6 mM dNTPs.
``biopython``
    The Sequence Editor's Tm before this module (Biopython's Tm_NN, Allawi & SantaLucia 1997 values,
    250 nM primer, 50 mM Na+, 1.5 mM Mg2+, 0.2 mM dNTPs): kept so earlier records can be compared.

Every answer says how it was reached (:func:`describe`): the method, the package that did the
arithmetic with its version, and the conditions, so a Tm can be checked against another calculator.
"""

import math
from typing import Any, Dict, Optional

import Bio
import primer3
from Bio.SeqUtils import MeltingTemp as mt

from .model import clean_sequence

# Sugimoto et al. (1996), as OligoCalc lists them: per stack, -dH in kcal/mol and -dS in cal/(mol K).
# A stack and its complement read the other way are the same stack (AA = TT, CA = TG, ...).
_SUGIMOTO = {
    'AA': (8.0, 21.9), 'TT': (8.0, 21.9),
    'AT': (5.6, 15.2),
    'TA': (6.6, 18.4),
    'CA': (8.2, 21.0), 'TG': (8.2, 21.0),
    'GT': (9.4, 25.5), 'AC': (9.4, 25.5),
    'CT': (6.6, 16.4), 'AG': (6.6, 16.4),
    'GA': (8.8, 23.5), 'TC': (8.8, 23.5),
    'CG': (11.8, 29.0),
    'GC': (10.5, 26.4),
    'GG': (10.9, 28.4), 'CC': (10.9, 28.4),
}
_R = 1.987            # cal/(mol K), as OligoCalc
_INITIATION = 3.4     # kcal/mol (Sugimoto 1996), taken from the enthalpy, as OligoCalc does

PRESETS: Dict[str, Dict[str, float]] = {
    'oligocalc': {'primer_nm': 50.0, 'na_mm': 50.0, 'mg_mm': 0.0, 'dntps_mm': 0.0},
    'primer3': {'primer_nm': 50.0, 'na_mm': 50.0, 'mg_mm': 1.5, 'dntps_mm': 0.6},
    'biopython': {'primer_nm': 250.0, 'na_mm': 50.0, 'mg_mm': 1.5, 'dntps_mm': 0.2},
}
DEFAULT_METHOD = 'oligocalc'
# What a person may set, and the sensible range of each.
_LIMITS = {'primer_nm': (1.0, 100000.0), 'na_mm': (1.0, 1000.0), 'mg_mm': (0.0, 100.0), 'dntps_mm': (0.0, 50.0)}


def conditions(raw: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The conditions asked for, from the method's preset with any value given in place of its own."""
    raw = raw or {}
    method = raw.get('method') or DEFAULT_METHOD
    if method not in PRESETS:
        raise ValueError(f'unknown Tm method {method!r}: choose {", ".join(PRESETS)}')
    out: Dict[str, Any] = {'method': method, **PRESETS[method]}
    for key, (low, high) in _LIMITS.items():
        if raw.get(key) in (None, ''):
            continue
        try:
            value = float(raw[key])
        except (TypeError, ValueError):
            raise ValueError(f'{key} must be a number') from None
        if not low <= value <= high:
            raise ValueError(f'{key} must be between {low:g} and {high:g}')
        out[key] = value
    if method == 'oligocalc':
        out['mg_mm'] = 0.0      # OligoCalc has no magnesium or dNTP correction: shown as not included
        out['dntps_mm'] = 0.0
    return out


def _full(cond: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Conditions already worked out by :func:`conditions` as they are; anything less, worked out."""
    if cond and 'method' in cond and all(k in cond for k in _LIMITS):
        return cond
    return conditions(cond)


def oligocalc_tm(oligo: str, primer_nm: float = 50.0, na_mm: float = 50.0) -> Optional[int]:
    """OligoCalc's nearest-neighbour Tm in whole degrees; None for fewer than 8 bases or a base not A, C, G or T."""
    s = clean_sequence(oligo).upper()
    if len(s) < 8 or set(s) - set('ACGT'):
        return None
    dh = sum(_SUGIMOTO[s[i:i + 2]][0] for i in range(len(s) - 1))
    ds = sum(_SUGIMOTO[s[i:i + 2]][1] for i in range(len(s) - 1))
    r_ln_k = _R * math.log(1 / (primer_nm * 1e-9))
    tm = 1000 * (dh - _INITIATION) / (ds + r_ln_k) - 272.9 + 7.21 * math.log(na_mm / 1000)
    return int(math.floor(tm + 0.5))      # JavaScript's Math.round: halves go up


def melting(oligo: str, cond: Optional[Dict[str, Any]] = None) -> Optional[float]:
    """The Tm of an oligo by the conditions' method; None where the method cannot give one."""
    c = _full(cond)
    s = clean_sequence(oligo).upper()
    if not s or set(s) - set('ACGT'):
        return None
    if c['method'] == 'oligocalc':
        return oligocalc_tm(s, c['primer_nm'], c['na_mm'])
    if c['method'] == 'primer3':
        if len(s) > 60:
            return None
        return round(float(primer3.calc_tm(s, mv_conc=c['na_mm'], dv_conc=c['mg_mm'],
                                           dntp_conc=c['dntps_mm'], dna_conc=c['primer_nm'])), 1)
    try:
        return round(float(mt.Tm_NN(s, Na=c['na_mm'], Mg=c['mg_mm'], dNTPs=c['dntps_mm'], dnac1=c['primer_nm'],
                                    dnac2=0, nn_table=mt.DNA_NN3)), 1)
    except (ValueError, KeyError, ZeroDivisionError):
        return None


def thermo_args(cond: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
    """primer3's keyword arguments for hairpins and dimers under the same conditions as the Tm."""
    c = _full(cond)
    return {'mv_conc': c['na_mm'], 'dv_conc': c['mg_mm'], 'dntp_conc': c['dntps_mm'], 'dna_conc': c['primer_nm']}


def _amount(value: float) -> str:
    return f'{value:g}'


def conditions_text(cond: Dict[str, Any]) -> str:
    parts = [f"{_amount(cond['primer_nm'])} nM primer", f"{_amount(cond['na_mm'])} mM Na⁺"]
    if cond['method'] == 'oligocalc':
        parts.append('Mg²⁺ and dNTPs not included')
    else:
        parts += [f"{_amount(cond['mg_mm'])} mM Mg²⁺", f"{_amount(cond['dntps_mm'])} mM dNTPs"]
    return ', '.join(parts)


def describe(cond: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """How a Tm, and the hairpins and dimers beside it, were calculated: for the line under each value."""
    c = _full(cond)
    method = {
        'oligocalc': 'Nearest-neighbour, as OligoCalc 3.19 (Sugimoto 1996 values), whole degrees',
        'primer3': 'Nearest-neighbour, as primer3 and Primer-BLAST (SantaLucia 1998 values)',
        'biopython': 'Nearest-neighbour, as the Sequence Editor before (Allawi & SantaLucia 1997 values)',
    }[c['method']]
    package = {
        'oligocalc': 'Trellis dnakit, no external package',
        'primer3': f'primer3-py {primer3.__version__}',
        'biopython': f'Biopython {Bio.__version__}',
    }[c['method']]
    text = conditions_text(c)
    return {
        'conditions': c,
        'tm': {'method': method, 'package': package, 'conditions': text},
        'structures': {'method': 'Thermodynamic alignment: the most stable hairpin or dimer',
                       'package': f'primer3-py {primer3.__version__}',
                       'conditions': text},
        'gc': {'method': 'Count of G and C', 'package': 'Trellis dnakit, no external package'},
    }
