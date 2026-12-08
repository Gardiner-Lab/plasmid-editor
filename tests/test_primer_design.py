"""
Tm by the lab's chosen method, primer pairs designed within ranges, a partner for a primer in hand,
and primers checked on their own.

The OligoCalc values are those oligocalc.eu shows for the same primers at its defaults (50 nM primer,
50 mM Na+): the method is written from its published description, so these pin it to the site.
"""

import random

import pytest

from dnakit import melting, primer_design, primers
from dnakit.model import reverse_complement


@pytest.mark.parametrize('oligo, want', [
    ('ATGGCCCTTTCTGAAGGTATG', 52),
    ('AGATACGCCAATGCACCAGC', 55),
])
def test_oligocalc_nearest_neighbour_matches_the_site(oligo, want):
    assert melting.oligocalc_tm(oligo) == want
    assert melting.melting(oligo) == want                     # the default method


def test_oligocalc_follows_primer_and_salt_and_ignores_magnesium():
    s = 'ATGGCCCTTTCTGAAGGTATG'
    assert melting.oligocalc_tm(s, primer_nm=250) > melting.oligocalc_tm(s)
    assert melting.oligocalc_tm(s, na_mm=100) > melting.oligocalc_tm(s)
    c = melting.conditions({'method': 'oligocalc', 'mg_mm': 2})
    assert c['mg_mm'] == 0 and 'not included' in melting.describe(c)['tm']['conditions']
    assert melting.oligocalc_tm('ACGTACG') is None            # under 8 nt, as OligoCalc
    assert melting.oligocalc_tm('ACGTNACGTA') is None


def test_other_methods_and_what_each_says_about_itself():
    s = 'AGATACGCCAATGCACCAGC'
    p3 = melting.melting(s, melting.conditions({'method': 'primer3'}))
    old = melting.melting(s, melting.conditions({'method': 'biopython'}))
    assert old == primers.tm(s)                               # "previous" is exactly the editor's old Tm
    assert p3 != old and isinstance(p3, float)
    for method, package in (('oligocalc', 'Trellis dnakit'), ('primer3', 'primer3-py '), ('biopython', 'Biopython ')):
        about = melting.describe({'method': method})
        assert about['tm']['package'].startswith(package)
        assert about['structures']['package'].startswith('primer3-py ')
    with pytest.raises(ValueError):
        melting.conditions({'method': 'wallace'})
    with pytest.raises(ValueError):
        melting.conditions({'primer_nm': -5})


@pytest.fixture
def template():
    random.seed(7)
    return ''.join(random.choice('ACGT') for _ in range(2000))


def test_pairs_lie_in_the_windows_obey_the_rules_and_amplify(template):
    r = primer_design.design(template, False, {
        'forward_start_from': 100, 'forward_start_to': 160, 'reverse_end_from': 600, 'reverse_end_to': 680,
        'gc_min': 40, 'gc_max': 60, 'three_prime': 'GC', 'target_tm': 55})
    assert 1 < len(r['pairs']) <= 5
    for p in r['pairs']:
        f, v = p['forward'], p['reverse']
        assert 100 <= f['start'] <= 160 and 600 <= v['end'] <= 680
        assert f['sequence'][-1] in 'GC' and v['sequence'][-1] in 'GC'
        assert 40 <= f['gc'] <= 60 and 40 <= v['gc'] <= 60
        assert v['sequence'] == reverse_complement(template[v['start']:v['end']])
        assert any(x['length'] == p['product_length'] for x in primers.pcr(template, f['full'], v['full']))
    firsts = {p['forward']['sequence'] for p in r['pairs']}
    assert len(firsts) > 1, 'a choice of pairs, not one forward primer five times'


def test_a_three_prime_a_or_t(template):
    r = primer_design.design(template, False, {
        'forward_start_from': 100, 'forward_start_to': 160, 'reverse_end_from': 600, 'reverse_end_to': 680,
        'three_prime': 'AT'})
    assert all(p['forward']['sequence'][-1] in 'AT' and p['reverse']['sequence'][-1] in 'AT' for p in r['pairs'])


def test_nothing_fits_says_which_rule(template):
    r = primer_design.design(template, False, {
        'forward_start_from': 100, 'forward_start_to': 102, 'reverse_end_from': 600, 'reverse_end_to': 602,
        'gc_min': 75, 'gc_max': 80})
    assert r['pairs'] == []
    assert 'forward primer starting at 101–103' in r['message'] and 'fail the GC limits' in r['message']


def test_a_region_alone_is_primers_at_its_ends(template):
    p = primer_design.design(template, False, {'start': 100, 'end': 500})['pairs'][0]
    assert p['forward']['start'] == 100 and p['reverse']['end'] == 500 and p['product_length'] == 400


def test_a_partner_for_a_primer_in_hand(template):
    mine = 'GGATCC' + template[300:322]                       # a tail, then 22 nt that bind
    r = primer_design.design(template, False, {'existing': {'sequence': mine},
                                               'reverse_end_from': 700, 'reverse_end_to': 760})
    assert r['existing']['strand'] == 1 and r['existing']['start'] == 300
    for p in r['pairs']:
        assert p['forward']['full'] == mine and p['forward']['existing']
        assert 700 <= p['reverse']['end'] <= 760
        assert abs(p['reverse']['tm'] - r['options']['target_tm']) <= 5     # aimed at the one in hand
        assert p['product'].startswith('GGATCC')
    # The one in hand on the other strand is the reverse; the forward is designed.
    rev = reverse_complement(template[900:922])
    r = primer_design.design(template, False, {'existing': rev, 'forward_start_from': 500, 'forward_start_to': 560})
    assert r['existing']['strand'] == -1
    assert all(p['reverse']['end'] == 922 and 500 <= p['forward']['start'] <= 560 for p in r['pairs'])
    with pytest.raises(ValueError, match='does not bind'):
        primer_design.design(template, False, {'existing': 'ACGTACGTACGTACGTACGTAAAA',
                                               'reverse_end_from': 700, 'reverse_end_to': 760})


def test_a_product_through_the_origin(template):
    r = primer_design.design(template, True, {'forward_start_from': 1900, 'forward_start_to': 1950,
                                              'reverse_end_from': 200, 'reverse_end_to': 260})
    p = r['pairs'][0]
    assert 1900 <= p['forward']['start'] <= 1950 and 200 <= p['reverse']['end'] <= 260
    assert any(x['length'] == p['product_length']
               for x in primers.pcr(template, p['forward']['full'], p['reverse']['full'], circular=True))


def test_primers_checked_alone_and_together(template):
    one = primer_design.check([{'name': 'F', 'sequence': template[300:321]}], template)
    f = one['primers'][0]
    assert f['tm'] == melting.oligocalc_tm(template[300:321]) and f['three_prime_end'] == template[316:321]
    assert [s['start'] for s in f['sites']] == [300]
    assert one['pairs'] == []                                  # one primer: no dimer of two
    three = primer_design.check([{'sequence': 'ATGGCCCTTTCTGAAGGTATG'}, {'sequence': 'AGATACGCCAATGCACCAGC'},
                                 {'sequence': 'GGATCCGAATTCGGATCC'}])
    assert [p['name'] for p in three['primers']] == ['Primer 1', 'Primer 2', 'Primer 3']
    assert [(p['a'], p['b']) for p in three['pairs']] == [(0, 1), (0, 2), (1, 2)]
    with pytest.raises(ValueError, match='bases other than'):
        primer_design.check([{'sequence': 'ACGTNNACGT'}])


def test_one_primer_structures_have_no_dimer_of_two():
    s = primers.structures('ATGGCCCTTTCTGAAGGTATG')
    assert set(s) == {'forward'}
    both = primers.structures('ATGGCCCTTTCTGAAGGTATG', 'AGATACGCCAATGCACCAGC')
    assert 'heterodimer' in both


def test_the_endpoints(user_client, template):
    from dnakit import model
    doc = model.make_document('t', template, False)
    r = user_client.post('/api/tools/primer-check', json={'primers': [{'sequence': 'ATGGCCCTTTCTGAAGGTATG'}]})
    assert r.status_code == 200 and r.get_json()['primers'][0]['tm'] == 52
    assert r.get_json()['about']['tm']['package'] == 'Trellis dnakit, no external package'
    r = user_client.post('/api/tools/primer-check', json={'primers': [{'sequence': 'ATGGCCCTTTCTGAAGGTATG'}],
                                                         'conditions': {'method': 'primer3'}})
    assert r.get_json()['about']['tm']['package'].startswith('primer3-py')
    r = user_client.post('/api/tools/design-primers', json={
        'document': doc, 'forward_start_from': 100, 'forward_start_to': 140,
        'reverse_end_from': 600, 'reverse_end_to': 640, 'gc_min': 40, 'gc_max': 60, 'three_prime': 'GC'})
    assert r.status_code == 200 and r.get_json()['pairs']
    r = user_client.post('/api/tools/design-primers', json={'document': doc, 'three_prime': 'GA', 'start': 1, 'end': 300})
    assert r.status_code == 400
    methods = user_client.get('/api/tools/tm-methods').get_json()
    assert methods['default'] == 'oligocalc' and [m['method'] for m in methods['methods']] == ['oligocalc', 'primer3', 'biopython']
