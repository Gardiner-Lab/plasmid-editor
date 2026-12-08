"""
Primer design within ranges, primers checked alone, and a partner for a primer already in hand.

:func:`design` looks at every primer that starts in the forward window and every one that ends in the
reverse window, for each length allowed. A candidate must have its GC within the limits and, when asked,
end in A or T, or in G or C, at its 3' end. Those left are ranked by how close their Tm is to the target
(by the lab's chosen method, dnakit/melting.py), with smaller penalties for a 3' end of more than three
G or C in its last five bases and for hairpins and self-dimers primer3 finds above 40 °C. Pairs are then
ranked by both primers' scores, how far apart their Tms are, and the dimer of the two. The best few come
back, not one, so a person can choose.

Nothing is decided by primer3's own design engine: it would rank by its own Tm, not the lab's. primer3
measures the hairpins and dimers, under the same conditions as the Tm.

When nothing fits, :func:`design` says which rule ruled the candidates out, and how many each did,
rather than answering with nothing.

:func:`check` is one primer, or several, on their own: Tm, GC, the 3' end, hairpin and self-dimer, where
each binds a sequence when one is given, and the dimer of every two when there is more than one.
"""

from itertools import combinations
from typing import Any, Dict, List, Optional, Tuple

import primer3

from .melting import conditions, describe, melting, thermo_args
from .model import clean_sequence, reverse_complement
from .primers import find_binding_sites, gc_content, structures

THREE_PRIME = {'': None, 'NONE': None, 'AT': 'AT', 'TA': 'AT', 'GC': 'GC', 'CG': 'GC'}
_THREE_PRIME_WORDS = {'AT': 'A or T', 'GC': 'G or C'}
STRUCTURE_FLOOR = 40.0    # °C: hairpins and dimers weaker than this seldom matter
_KEEP = 60                # candidates per side measured for structures
_PAIRS = 400              # pairs measured for their dimer


def _three_prime_ok(seq: str, rule: Optional[str]) -> bool:
    return rule is None or seq[-1] in rule


def _structure_tm(result) -> float:
    """A structure's Tm; 0 when none is found or it could not form at all (primer3 gives those below 0)."""
    return max(0.0, float(result.tm)) if result.structure_found else 0.0


class _Side:
    """The candidates of one side, and why the others were left out."""

    def __init__(self, name: str):
        self.name = name
        self.total = 0
        self.gc = 0
        self.three_prime = 0
        self.no_tm = 0
        self.kept: List[Dict[str, Any]] = []


def _candidates(side: _Side, primers: List[Tuple[int, int, str]], opts: Dict[str, Any], cond) -> None:
    """Each (start, end, sequence) by the rules, scored; ``start``/``end`` are on the top strand."""
    for start, end, seq in primers:
        side.total += 1
        gc = gc_content(seq)
        if not opts['gc_min'] <= gc <= opts['gc_max']:
            side.gc += 1
            continue
        if not _three_prime_ok(seq, opts['three_prime']):
            side.three_prime += 1
            continue
        tm = melting(seq, cond)
        if tm is None:
            side.no_tm += 1
            continue
        last5 = seq[-5:]
        side.kept.append({'sequence': seq, 'start': start, 'end': end, 'length': len(seq), 'tm': tm, 'gc': gc,
                          'three_prime_end': last5, 'three_prime_gc': sum(c in 'GC' for c in last5),
                          'score': abs(tm - opts['target_tm']) + (1.0 if sum(c in 'GC' for c in last5) > 3 else 0.0)})


def _measure(side: _Side, kw: Dict[str, float]) -> None:
    """The best by Tm, measured for hairpins and self-dimers; those penalised by how strong they are."""
    side.kept.sort(key=lambda c: c['score'])
    side.kept = side.kept[:_KEEP]
    for c in side.kept:
        hp = _structure_tm(primer3.calc_hairpin(c['sequence'], **kw))
        hd = _structure_tm(primer3.calc_homodimer(c['sequence'], **kw))
        c['hairpin_tm'] = round(hp, 1) if hp else None
        c['homodimer_tm'] = round(hd, 1) if hd else None
        c['score'] += 0.2 * max(0.0, hp - STRUCTURE_FLOOR) + 0.2 * max(0.0, hd - STRUCTURE_FLOOR)
    side.kept.sort(key=lambda c: c['score'])


def _none_message(side: _Side, where: str, opts: Dict[str, Any]) -> str:
    rules = [f"has GC between {opts['gc_min']:g} and {opts['gc_max']:g} %"]
    if opts['three_prime']:
        rules.append(f"ends in {_THREE_PRIME_WORDS[opts['three_prime']]}")
    why = []
    if side.gc:
        why.append(f'{side.gc} fail the GC limits')
    if side.three_prime:
        why.append(f"{side.three_prime} do not end in {_THREE_PRIME_WORDS[opts['three_prime']]}")
    if side.no_tm:
        why.append(f'{side.no_tm} have a base other than A, C, G or T')
    of = f": of {side.total} candidates, {', '.join(why)}" if why else ''
    if not side.total:
        return f'No {side.name} primer fits {where}: the window is outside the sequence, or too short for the lengths allowed.'
    return f"No {side.name} primer {where} {' and '.join(rules)}{of}. Widen the window or the limits."


def _options(raw: Dict[str, Any], cond) -> Dict[str, Any]:
    opts = {
        'target_tm': float(raw.get('target_tm') if raw.get('target_tm') not in (None, '') else 55.0),
        'min_len': int(raw.get('min_len') or 18), 'max_len': int(raw.get('max_len') or 30),
        # No GC limits unless asked for (the dialog asks 40-60 % by default): a region alone still gets primers.
        'gc_min': float(raw.get('gc_min') if raw.get('gc_min') not in (None, '') else 0.0),
        'gc_max': float(raw.get('gc_max') if raw.get('gc_max') not in (None, '') else 100.0),
        'count': max(1, min(20, int(raw.get('count') or 5))),
    }
    rule = str(raw.get('three_prime') or '').upper().replace('/', '')
    if rule not in THREE_PRIME:
        raise ValueError("the 3' end must be no preference, A or T, or G or C")
    opts['three_prime'] = THREE_PRIME[rule]
    if not 8 <= opts['min_len'] <= opts['max_len'] <= 60:
        raise ValueError('lengths must be from 8 to 60 nt, the shortest no longer than the longest')
    if not 0 <= opts['gc_min'] <= opts['gc_max'] <= 100:
        raise ValueError('GC limits must be from 0 to 100 %, the lower no higher than the upper')
    return opts


def _window(raw, name: str, n: int, circular: bool) -> Tuple[int, int]:
    lo, hi = raw.get(f'{name}_from'), raw.get(f'{name}_to')
    if lo in (None, '') or hi in (None, ''):
        raise ValueError(f'give the {name.replace("_", " ")} window')
    lo, hi = int(lo), int(hi)
    if lo > hi:
        lo, hi = hi, lo
    if not (0 <= lo <= n and 0 <= hi <= n):
        raise ValueError(f'the {name.replace("_", " ")} window is outside the sequence (1–{n})')
    return lo, hi


def _fixed(template: str, circular: bool, raw: Dict[str, Any], cond, near: int) -> Optional[Dict[str, Any]]:
    """A primer already in hand: where it binds (the site nearest the region, if more than one)."""
    given = raw.get('existing')
    if not given:
        return None
    seq = clean_sequence(given.get('sequence') if isinstance(given, dict) else given).upper()
    if len(seq) < 15:
        raise ValueError('the existing primer must be at least 15 nt, to find where it binds')
    sites = find_binding_sites(template, seq, circular)
    if not sites:
        raise ValueError('the existing primer does not bind this sequence: its last 15 nt must match exactly')
    n = len(template)
    site = min(sites, key=lambda h: min(abs(h['start'] - near), n - abs(h['start'] - near)) if circular
               else abs(h['start'] - near))
    anneal = seq[len(site['tail']):]
    tm = melting(anneal, cond)
    gc = gc_content(anneal)
    kw = thermo_args(cond)
    hp = _structure_tm(primer3.calc_hairpin(seq[-60:], **kw))
    hd = _structure_tm(primer3.calc_homodimer(seq[-60:], **kw))
    return {'sequence': anneal, 'full': seq, 'tail': site['tail'], 'start': site['start'], 'end': site['end'],
            'strand': site['strand'], 'length': len(seq), 'tm': tm, 'gc': gc, 'three_prime_end': seq[-5:],
            'three_prime_gc': sum(c in 'GC' for c in seq[-5:]), 'hairpin_tm': round(hp, 1) if hp else None,
            'homodimer_tm': round(hd, 1) if hd else None, 'score': 0.0, 'existing': True,
            'name': given.get('name') if isinstance(given, dict) else None,
            'sites': len(sites)}


def design(template: str, circular: bool, raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    The best pairs for a product whose forward primer starts in ``forward_start_from``..``_to`` and
    whose reverse primer ends (the product's last base, exclusive) in ``reverse_end_from``..``_to``,
    0-based positions on the top strand. ``existing`` is a primer in hand; its partner is designed.
    """
    t = clean_sequence(template).upper()
    n = len(t)
    raw = dict(raw)
    # A region alone (start, end) is primers exactly at its ends, as the designer did before windows.
    for name, edge in (('forward_start', 'start'), ('reverse_end', 'end')):
        if raw.get(f'{name}_from') in (None, '') and raw.get(edge) not in (None, ''):
            raw[f'{name}_from'] = raw[f'{name}_to'] = raw[edge]
    cond = conditions(raw.get('conditions'))
    opts = _options(raw, cond)
    kw = thermo_args(cond)
    ftail = clean_sequence(raw.get('forward_tail') or '').upper()
    rtail = clean_sequence(raw.get('reverse_tail') or '').upper()
    fixed = None
    near = int(raw.get('forward_start_from') or raw.get('reverse_end_from') or 0)
    if raw.get('existing'):
        fixed = _fixed(t, circular, raw, cond, near)
        if raw.get('target_tm') in (None, '') and fixed['tm'] is not None:
            opts['target_tm'] = float(fixed['tm'])

    # Positions run past the origin on a circular sequence: the template is read twice.
    tt = t + t if circular else t
    lengths = range(opts['min_len'], opts['max_len'] + 1)
    fwd, rev = _Side('forward'), _Side('reverse')

    if fixed and fixed['strand'] == 1:
        f_lo = f_hi = fixed['start']
        fwd.kept = [fixed]
    else:
        f_lo, f_hi = _window(raw, 'forward_start', n, circular)
        _candidates(fwd, [(s, s + k, tt[s:s + k]) for s in range(f_lo, f_hi + 1) for k in lengths
                          if s < n and s + k <= len(tt)], opts, cond)
    if fixed and fixed['strand'] == -1:
        r_lo = r_hi = fixed['end']
        rev.kept = [fixed]
    else:
        r_lo, r_hi = _window(raw, 'reverse_end', n, circular)
        if circular and r_hi <= f_lo:
            r_lo, r_hi = r_lo + n, r_hi + n       # the product runs through the origin
        _candidates(rev, [(e - k, e, reverse_complement(tt[e - k:e])) for e in range(r_lo, r_hi + 1) for k in lengths
                          if e - k >= 0 and e <= len(tt)], opts, cond)

    where_f = f'starting at {f_lo + 1}–{f_hi + 1}' if f_lo != f_hi else f'starting at {f_lo + 1}'
    where_r = f'ending at {(r_lo - 1) % n + 1}–{(r_hi - 1) % n + 1}' if r_lo != r_hi else f'ending at {(r_lo - 1) % n + 1}'
    info = describe(cond)
    for side, where in ((fwd, where_f), (rev, where_r)):
        if not side.kept:
            return {'pairs': [], 'message': _none_message(side, where, opts), 'about': info, 'options': opts}
    if not (fixed and fixed['strand'] == 1):
        _measure(fwd, kw)
    if not (fixed and fixed['strand'] == -1):
        _measure(rev, kw)

    pairs = []
    for f in fwd.kept:
        for r in rev.kept:
            f_end = f['start'] + len(f['sequence'])
            r_start = r['end'] - len(r['sequence'])
            if r['end'] <= f['start'] or r_start < f['start'] or f_end > r['end']:
                continue
            if r['end'] - f['start'] > n:
                continue
            score = f['score'] + r['score'] + abs(f['tm'] - r['tm'])
            pairs.append((score, f, r))
    if not pairs:
        return {'pairs': [], 'about': info, 'options': opts,
                'message': 'The forward and reverse windows give no product: the reverse primer must end after '
                           'the forward one starts. Check the windows.'}
    pairs.sort(key=lambda p: p[0])
    measured = []
    for score, f, r in pairs[:_PAIRS]:
        f_full = (fixed['full'] if f is fixed else ftail + f['sequence'])
        r_full = (fixed['full'] if r is fixed else rtail + r['sequence'])
        het = _structure_tm(primer3.calc_heterodimer(f_full[-60:], r_full[-60:], **kw))
        measured.append((score + 0.2 * max(0.0, het - STRUCTURE_FLOOR), f, r, het))
    measured.sort(key=lambda p: p[0])

    # A choice, not five pairs sharing one primer: each primer in at most two of them (a primer in hand
    # is in all of them, being the only one on its side).
    out = []
    used: Dict[tuple, int] = {}
    for score, f, r, het in measured:
        fk, rk = ('f', f['start'], f['sequence']), ('r', r['end'], r['sequence'])
        if (f is not fixed and used.get(fk, 0) >= 2) or (r is not fixed and used.get(rk, 0) >= 2):
            continue
        used[fk] = used.get(fk, 0) + 1
        used[rk] = used.get(rk, 0) + 1
        fp = dict(f, start=f['start'] % n, end=(f['end'] - 1) % n + 1,
                  full=f.get('full') or ftail + f['sequence'], tail=f.get('tail', ftail))
        rp = dict(r, start=r['start'] % n, end=(r['end'] - 1) % n + 1,
                  full=r.get('full') or rtail + r['sequence'], tail=r.get('tail', rtail))
        for p in (fp, rp):
            p.pop('score', None)
        inner = tt[f['start']:r['end']]
        product = fp['tail'] + inner + reverse_complement(rp['tail'])
        out.append({'forward': fp, 'reverse': rp, 'heterodimer_tm': round(het, 1) if het else None,
                    'tm_difference': round(abs(f['tm'] - r['tm']), 1), 'score': round(score, 2),
                    'product_length': len(product), 'product': product})
        if len(out) >= opts['count']:
            break
    return {'pairs': out, 'about': info, 'options': opts, 'existing': fixed and {
        'strand': fixed['strand'], 'sites': fixed['sites'], 'start': fixed['start'], 'end': fixed['end']}}


def check(primers: List[Dict[str, Any]], template: Optional[str] = None, circular: bool = False,
          cond_raw: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Each primer on its own, where it binds ``template`` if given, and the dimer of every two of them."""
    cond = conditions(cond_raw)
    if not primers:
        raise ValueError('give at least one primer')
    if len(primers) > 12:
        raise ValueError('check up to 12 primers at a time')
    out = []
    for i, p in enumerate(primers):
        name = str(p.get('name') or f'Primer {i + 1}').strip()[:80]
        seq = clean_sequence(p.get('sequence') or '').upper()
        if not seq:
            raise ValueError(f'{name} has no sequence')
        if set(seq) - set('ACGT'):
            raise ValueError(f'{name} has bases other than A, C, G and T')
        if len(seq) > 60:
            raise ValueError(f'{name} is {len(seq)} nt; primer3 measures oligos up to 60 nt')
        drawn = structures(seq, None, cond=cond)['forward']
        entry = {'name': name, 'sequence': seq, 'length': len(seq), 'gc': gc_content(seq),
                 'tm': melting(seq, cond), 'three_prime_end': seq[-5:],
                 'three_prime_gc': sum(c in 'GC' for c in seq[-5:]),
                 'hairpin': drawn['hairpin'], 'homodimer': drawn['homodimer']}
        if template:
            entry['sites'] = find_binding_sites(clean_sequence(template).upper(), seq, circular) if len(seq) >= 15 else []
        out.append(entry)
    pairs = []
    for a, b in combinations(range(len(out)), 2):
        het = structures(out[a]['sequence'], out[b]['sequence'], cond=cond)['heterodimer']
        pairs.append({'a': a, 'b': b, 'heterodimer': het})
    return {'primers': out, 'pairs': pairs, 'about': describe(cond)}
