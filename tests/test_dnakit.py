"""Tests for the dnakit core library."""

import random

import pytest

from dnakit import align, assembly, features, model, primers, restriction, seqio, snapgene, translate

# This file's own generator, not the global one. Several tests here assert on an alignment's
# exact edges, which depend on the bases drawn; seeding the global random module left those
# assertions at the mercy of anything else in the suite that happened to draw from it first
# (a multipart upload in the API tests does, through Werkzeug's form encoder).
_rng = random.Random(1)


def rand_dna(n, avoid=('GAATTC', 'GGTCTC', 'GAGACC', 'GGATCC'), rng=_rng):
    while True:
        s = ''.join(rng.choice('ACGT') for _ in range(n))
        if not any(a in s for a in avoid):
            return s


# --- model -----------------------------------------------------------------

def test_reverse_complement_iupac():
    assert model.reverse_complement('AACGTRY') == 'RYACGTT'


def test_rotate_keeps_feature_sequence():
    seq = rand_dna(100)
    doc = model.make_document('x', seq, True, [model.make_feature('f', 90, 10)])
    before = model.feature_sequence(doc, doc['features'][0])
    rot = model.rotate(doc, 50)
    assert model.feature_sequence(rot, rot['features'][0]) == before


def test_revcomp_document_feature():
    seq = rand_dna(60)
    doc = model.make_document('x', seq, False, [model.make_feature('f', 10, 20, 1)])
    rc = model.reverse_complement_document(doc)
    assert model.feature_sequence(rc, rc['features'][0]) == seq[10:20]


# --- seqio -----------------------------------------------------------------

def test_genbank_roundtrip_with_wrapping_feature():
    seq = rand_dna(200)
    doc = model.make_document('pTest', seq, True,
                              [model.make_feature('wrap', 190, 15, 1, 'CDS', '#ff0000'),
                               model.make_feature('rev', 30, 60, -1, 'promoter')])
    gb = seqio.write_genbank(doc)
    back = seqio.read_sequences(gb.encode(), 'pTest.gb')[0]
    assert back['sequence'] == seq and back['circular']
    names = {f['name']: f for f in back['features']}
    assert (names['wrap']['start'], names['wrap']['end']) == (190, 15)
    assert names['wrap']['color'] == '#ff0000'
    assert names['rev']['strand'] == -1


def test_translations_go_out_as_cds_and_come_back_as_translations():
    gfp_start = 'ATGGCTAGCAAAGGAGAAGAACTTTTCACTGGAGTTGTCCCAATTCTTGTTGAATTAGATGGTGATG'   # MASKGEELFTGVVPILVELDGD
    seq = 'CC' + gfp_start + 'TAAGG' + model.reverse_complement(gfp_start) + 'C' * 20
    doc = model.make_document('pT', seq, True, [model.make_feature('marker', 0, 10, 1, 'misc_feature')])
    doc['translations'] = [
        {'id': 't1', 'name': 'GFP start', 'start': 2, 'end': 2 + len(gfp_start) + 3, 'strand': 1},
        {'id': 't2', 'name': 'GFP start, reverse', 'start': 2 + len(gfp_start) + 5,
         'end': 2 + 2 * len(gfp_start) + 5, 'strand': -1},
        {'id': 't3', 'name': 'through the origin', 'start': len(seq) - 6, 'end': 6, 'strand': 1},
    ]
    gb = seqio.write_genbank(doc)
    # Other programs see an ordinary CDS with its protein (the stop left out).
    assert '/translation="MASKGEELFTGVVPILVELDGD"' in gb
    assert gb.count('/note="Sequence Editor translation"') == 3
    assert 'complement(' in gb and 'join(' in gb

    back = seqio.read_sequences(gb.encode(), 'pT.gb')[0]
    assert [f['name'] for f in back['features']] == ['marker']
    assert [(t['name'], t['start'], t['end'], t['strand']) for t in back['translations']] == [
        (t['name'], t['start'], t['end'], t['strand']) for t in doc['translations']]
    assert translate.translate_stretch(seq, **{k: back['translations'][1][k] for k in ('start', 'end', 'strand')})         == 'MASKGEELFTGVVPILVELDGD'


def test_an_ordinary_cds_stays_a_feature():
    doc = model.make_document('p', 'ATGAAATAA' * 4, False, [model.make_feature('orf', 0, 9, 1, 'CDS')])
    back = seqio.read_sequences(seqio.write_genbank(doc).encode(), 'p.gb')[0]
    assert [f['name'] for f in back['features']] == ['orf'] and back['translations'] == []


def test_snapgene_round_trip_keeps_features_colours_and_translations():
    seq = rand_dna(300).lower()[:150] + rand_dna(150)       # case is kept, as SnapGene does
    doc = model.make_document('pSnap', seq, True,
                              [model.make_feature('wrap', 280, 20, 1, 'CDS', '#ff0000'),
                               model.make_feature('rev', 40, 90, -1, 'promoter', '#00aa00'),
                               model.make_feature('plain', 100, 130, 1, 'misc_feature')])
    doc['translations'] = [{'id': 't', 'name': 'peptide', 'start': 150, 'end': 180, 'strand': -1}]
    data = seqio.write_snapgene(doc)
    assert data[:1] == b'	' and data[5:13] == b'SnapGene'
    assert snapgene.is_snapgene(data)

    back = seqio.read_sequences(data, 'pSnap.dna')[0]
    assert back['sequence'] == seq and back['circular'] and back['name'] == 'pSnap'
    got = {f['name']: f for f in back['features']}
    assert (got['wrap']['start'], got['wrap']['end'], got['wrap']['color']) == (280, 20, '#ff0000')
    assert (got['rev']['strand'], got['rev']['color']) == (-1, '#00aa00')
    assert [(t['name'], t['start'], t['end'], t['strand']) for t in back['translations']] == [
        ('peptide', 150, 180, -1)]


def test_snapgene_converts_to_and_from_genbank():
    doc = model.make_document('pConv', rand_dna(120), False,
                              [model.make_feature('orf', 0, 60, 1, 'CDS', '#123456')])
    data = snapgene.from_genbank(seqio.write_genbank(doc))
    gb = snapgene.to_genbank(data, 'pConv file')
    back = seqio.read_sequences(gb.encode(), 'pConv.gb')[0]
    assert back['sequence'] == doc['sequence'] and not back['circular']
    assert [(f['name'], f['start'], f['end'], f['color']) for f in back['features']] == [('orf', 0, 60, '#123456')]


def test_read_fasta_and_raw():
    docs = seqio.read_sequences(b'>a\nACGTACGT\n>b\nGGGG\n', 'x.fa')
    assert [d['name'] for d in docs] == ['a', 'b']
    raw = seqio.read_sequences(b'1 acgt acgt\n11 ggcc', 'clip.txt')[0]
    assert raw['sequence'] == 'acgtacgtggcc'


# --- restriction -----------------------------------------------------------

def test_find_sites_and_cut_positions():
    seq = 'AAAA' + 'GAATTC' + 'TTTT'
    hits = restriction.find_sites(seq, ['EcoRI'])
    assert len(hits) == 1  # palindrome reported once
    assert hits[0]['cut_top'] == 5 and hits[0]['cut_bottom'] == 9


def test_site_across_origin():
    seq = 'ATTC' + rand_dna(50) + 'GA'
    assert restriction.site_counts(seq, ['EcoRI'], circular=True)['EcoRI'] == 1
    assert restriction.site_counts(seq, ['EcoRI'], circular=False)['EcoRI'] == 0


def test_type_iis_reverse_site():
    # GAGACC is BsaI on the bottom strand; it cuts upstream (to the left).
    seq = rand_dna(20) + 'AAAA' + 'T' + 'GAGACC' + rand_dna(20)
    h = restriction.find_sites(seq, ['BsaI'])[0]
    assert h['strand'] == -1
    assert h['cut_top'] == 20 and h['cut_bottom'] == 24
    assert seq[20:24] == 'AAAA'


def test_digest_circular_two_sites_lengths_sum():
    seq = rand_dna(300) + 'GAATTC' + rand_dna(400) + 'GAATTC' + rand_dna(100)
    frags = restriction.digest(seq, ['EcoRI'], circular=True)
    assert len(frags) == 2
    assert sum(f['length'] for f in frags) == len(seq)
    for f in frags:
        assert f['left']['overhang'] == 'AATT' and f['left']['kind'] == "5'"
        assert f['top'].startswith('AATTC')


def test_digest_linear_three_fragments():
    seq = rand_dna(100) + 'GAATTC' + rand_dna(100) + 'GGATCC' + rand_dna(100)
    frags = restriction.digest(seq, ['EcoRI', 'BamHI'])
    assert [f['length'] for f in frags] == [101, 106, 105]


def test_silent_site_preserves_protein():
    cds = 'ATG' + 'GAA' + 'TTT' + 'AAA' + 'GGT' + 'TCT' + 'CCC' + 'TAA'
    res = restriction.silent_sites(cds, 0, len(cds), ['EcoRI'], max_changes=2)
    assert res
    r = res[0]
    mutated = cds[:r['replace_start']] + r['new'] + cds[r['replace_end']:]
    assert 'GAATTC' in mutated
    assert translate.translate(mutated) == translate.translate(cds)


def test_diagnostic_digest_distinguishes():
    a = rand_dna(1000) + 'GAATTC' + rand_dna(2000)
    b = rand_dna(1500) + 'GAATTC' + rand_dna(800) + 'GAATTC' + rand_dna(1200)
    res = restriction.diagnostic_digests([model.make_document('a', a, True), model.make_document('b', b, True)],
                                         ['EcoRI', 'BamHI'], max_enzymes=1, min_bands=1)
    assert res and res[0]['enzymes'] == ['EcoRI']


# --- translate -------------------------------------------------------------

def test_translate_and_orfs():
    orf = 'ATG' + 'GCT' * 80 + 'TAA'
    seq = 'CCC' + orf + 'GGG'
    assert translate.translate(orf, to_stop=True) == 'M' + 'A' * 80
    found = translate.find_orfs(seq, min_aa=50)
    assert found[0]['start'] == 3 and found[0]['end'] == 3 + len(orf) and found[0]['strand'] == 1


def test_orf_reverse_strand():
    orf = 'ATG' + 'GCT' * 80 + 'TAA'
    seq = 'CC' + model.reverse_complement(orf) + 'G'
    o = translate.find_orfs(seq, min_aa=50)[0]
    assert o['strand'] == -1 and (o['start'], o['end']) == (2, 2 + len(orf))


# --- primers ---------------------------------------------------------------

def test_tm_reasonable():
    t = primers.tm('AGCGGATAACAATTTCACACAGGA')
    assert 55 < t < 70


def test_pcr_with_tails():
    tpl = rand_dna(500)
    fwd = 'GGGGGG' + tpl[100:120]
    rev = 'CCCCCC' + model.reverse_complement(tpl[300:320])
    prods = primers.pcr(tpl, fwd, rev)
    assert len(prods) == 1
    assert prods[0]['sequence'] == 'GGGGGG' + tpl[100:320] + 'GGGGGG'


def test_pcr_across_origin():
    tpl = rand_dna(400)
    fwd = tpl[350:370]
    rev = model.reverse_complement(tpl[30:50])
    p = primers.pcr(tpl, fwd, rev, circular=True)[0]
    assert p['sequence'] == tpl[350:] + tpl[:50]


def test_design_primers_amplify_region():
    tpl = rand_dna(600)
    d = primers.design_primers(tpl, 100, 400, forward_tail='GAATTC')
    prods = primers.pcr(tpl, d['forward']['full'], d['reverse']['full'])
    assert prods[0]['sequence'] == 'GAATTC' + tpl[100:400]


# --- assembly --------------------------------------------------------------

def test_restriction_ligation_insert_both_orientations():
    vec = rand_dna(800) + 'GAATTC' + rand_dna(200)
    ins = rand_dna(50) + 'GAATTC' + rand_dna(300) + 'GAATTC' + rand_dna(50)
    vdoc = model.make_document('vec', vec, True)
    idoc = model.make_document('ins', ins, False)
    ifr = [i for i, f in enumerate(assembly.fragments_from(idoc, ['EcoRI'])) if f['left'] and f['right']][0]
    prods = assembly.restriction_ligation(vdoc, ['EcoRI'], 0, idoc, ['EcoRI'], ifr)
    assert len(prods) == 2
    assert all(len(p['sequence']) == len(vec) + 306 for p in prods)


def test_golden_gate_three_parts():
    bsai_f, bsai_r = 'GGTCTCA', 'TGAGACC'
    oh = ['AAAA', 'CCCC', 'GGTT']
    p1 = rand_dna(30) + bsai_f + oh[0] + rand_dna(100) + oh[1] + bsai_r + rand_dna(30)
    p2 = rand_dna(30) + bsai_f + oh[1] + rand_dna(150) + oh[2] + bsai_r + rand_dna(30)
    # The backbone keeps the first and last overhangs of the insert chain.
    bb = oh[0] + bsai_r + rand_dna(400) + bsai_f + oh[2] + rand_dna(1500)
    docs = [model.make_document('p1', p1, True), model.make_document('p2', p2, True),
            model.make_document('bb', bb, True)]
    res = assembly.golden_gate(docs, 'BsaI')
    assert res['products'], res['log']
    prod = res['products'][0]['sequence']
    assert len(prod) == 4 + 100 + 4 + 150 + 4 + 1500
    assert restriction.site_counts(prod, ['BsaI'], True)['BsaI'] == 0


def test_gibson_three_fragments_circular():
    full = rand_dna(900)
    a, b, c = full[:330], full[300:630], full[600:] + full[:30]
    res = assembly.overlap_assembly([{'name': 'a', 'sequence': a}, {'name': 'b', 'sequence': model.reverse_complement(b)},
                                     {'name': 'c', 'sequence': c}], circular=True, min_overlap=20)
    assert res['product']['sequence'] == full
    # b was supplied reverse-complemented, so its junction reports the flip.
    assert res['junctions'][0]['overlap'] == 30 and res['junctions'][0]['flipped'] is True
    assert [j['overlap'] for j in res['junctions']] == [30, 30, 30]


def test_recombination_double_crossover():
    lox1, lox2 = 'ATAACTTCGTATAGCATACATTATACGAAGTTAT', 'ATAACTTCGTATAGTATACCTTATACGAAGTTAT'
    gene = rand_dna(300)
    donor = model.make_document('donor', rand_dna(200) + lox1 + gene + lox2 + rand_dna(200), True)
    acc_bb = rand_dna(800)
    acceptor = model.make_document('acc', lox1 + rand_dna(150) + lox2 + acc_bb, True)
    res = assembly.recombine(donor, acceptor, min_core=20)
    assert res
    prod = res[0]['document']['sequence']
    # The product is circular, so compare against a doubled copy: an exact
    # core match may sit one base off and rotate the origin harmlessly.
    assert gene in prod + prod and acc_bb in prod + prod
    assert len(prod) == len(lox1) + len(gene) + len(lox2) + len(acc_bb)
    # The acceptor's original 150 bp cassette between the cores is gone.
    assert acceptor['sequence'][34:184] not in prod + prod


def _gateway():
    """An LR pair: a circular entry clone (attL1-gene-attL2) and a destination (attR1-ccdB-attR2)."""
    # Its own generator, so these sequences are the same whatever else has run.
    rng = random.Random(20261030)
    draw = lambda n: rand_dna(n, rng=rng)
    core1, core2 = 'ACAAGTTTGTACAAAAAAGCAGGCT', 'ACCCAGCTTTCTTGTACAAAGTGGT'
    l_arm, r_arm = draw(70), draw(90)                  # the arms of attL and attR are not shared
    gene, entry_bb, ccdb, dest_bb = draw(600), draw(1800), draw(1500), draw(2600)
    entry = l_arm + core1 + gene + core2 + l_arm + entry_bb
    dest = model.make_document('destination', core1 + r_arm + ccdb + r_arm + core2 + dest_bb, True)
    return entry, dest, gene, entry_bb, ccdb, dest_bb


def test_lr_finds_the_expression_clone_wherever_the_entry_clone_file_starts():
    entry_seq, dest, gene, entry_bb, ccdb, dest_bb = _gateway()
    # Where the file starts is arbitrary: inside the gene it puts attL2 before attL1, and the segment
    # that is carried over runs past the origin.
    for start in (0, entry_seq.index(gene) + 300, len(entry_seq) - 400):
        entry = model.make_document('entry clone', entry_seq[start:] + entry_seq[:start], True)
        products = assembly.recombine(entry, dest, min_core=13, max_core=60)
        wanted = [p for p in products if gene in p['document']['sequence'] * 2]
        assert wanted, f'the gene is in no product when the file starts at {start}'
        clone = wanted[0]['document']['sequence'] * 2
        assert dest_bb in clone, 'the expression clone keeps the destination backbone'
        assert ccdb not in clone and entry_bb not in clone, 'ccdB and the entry backbone are swapped out'
        # Both halves of the double crossover: the expression clone and the by-product.
        assert any(ccdb in p['document']['sequence'] * 2 and entry_bb in p['document']['sequence'] * 2
                   for p in products), 'the by-product is reported too'


def test_bp_with_a_linear_attb_product_is_unchanged():
    entry_seq, pdonr, gene, _, ccdb, _ = _gateway()
    core1, core2 = 'ACAAGTTTGTACAAAAAAGCAGGCT', 'ACCCAGCTTTCTTGTACAAAGTGGT'
    pad = random.Random(5).choice  # fixed, so nothing else shifts
    flank = lambda n: ''.join(pad('ACGT') for _ in range(n))
    attb = model.make_document('attB-PCR', flank(30) + core1 + gene + core2 + flank(30), False)
    products = assembly.recombine(attb, pdonr, min_core=13, max_core=60)
    assert products and gene in products[0]['document']['sequence'] * 2
    assert ccdb not in products[0]['document']['sequence'] * 2


def test_a_recombination_product_keeps_the_features_of_both_parents():
    entry_seq, dest, gene, entry_bb, ccdb, dest_bb = _gateway()
    # The file starts inside the gene, so the piece carried over runs past the origin: one annotated
    # region of it lies after the origin, another before it.
    start = entry_seq.index(gene) + 300
    rotated = entry_seq[start:] + entry_seq[:start]
    entry = model.make_document('entry clone', rotated, True)
    tail, head = gene[300:500], gene[:300]
    entry['features'] = [
        {'id': 'f1', 'name': 'tail', 'type': 'CDS', 'start': rotated.index(tail), 'end': rotated.index(tail) + len(tail), 'strand': 1},
        {'id': 'f2', 'name': 'head', 'type': 'CDS', 'start': len(rotated) - len(head), 'end': len(rotated), 'strand': 1}]
    marker = dest['sequence'].index(dest_bb) + 50          # clear of the crossover, as in a real vector
    dest['features'] = [{'id': 'g1', 'name': 'SpecR', 'type': 'CDS', 'start': marker, 'end': marker + 1200, 'strand': 1}]
    product = next(p for p in assembly.recombine(entry, dest, min_core=13, max_core=60)
                   if gene in p['document']['sequence'] * 2)['document']
    named = {f['name']: f for f in product['features']}
    assert set(named) == {'tail', 'head', 'SpecR'}, 'both parents annotate what they put in'
    twice = product['sequence'] * 2
    for name, bases in (('tail', tail), ('head', head), ('SpecR', dest_bb[50:1250])):
        f = named[name]
        assert twice[f['start']:f['start'] + len(bases)] == bases, f'{name} sits on the wrong bases'


# --- features --------------------------------------------------------------

def test_ape_library_parse_and_annotate():
    lib = features.parse_library('lacO\tAATTGTGAGCGGATAACAATT\tprotein_bind\t#ff00ff\t#00ff00\t0\n#comment\n')
    assert lib[0]['name'] == 'lacO' and lib[0]['reverse_color'] == '#00ff00'
    seq = rand_dna(50) + model.reverse_complement('AATTGTGAGCGGATAACAATT') + rand_dna(50)
    doc = model.make_document('x', seq, False)
    new = features.auto_annotate(doc, lib)
    assert len(new) == 1 or len(new) == 2  # lacO is near-palindromic
    assert features.write_library(lib).startswith('lacO\tAATTGTGAGCGGATAACAATT')


def test_find_degenerate_and_protein():
    seq = 'AAAGAATTCAAA'
    assert features.find_pattern(seq, 'GANTTC')[0]['start'] == 3
    prot_seq = 'CC' + 'ATGTGGCATCAC' + 'GG'
    hits = features.find_protein(prot_seq, 'MWHH')
    assert hits[0]['start'] == 2 and hits[0]['strand'] == 1


# --- align -----------------------------------------------------------------

def test_map_read_finds_mismatch_on_reverse_strand():
    ref = rand_dna(800)
    read = list(ref[200:600])
    read[100] = 'A' if read[100] != 'A' else 'C'
    read = model.reverse_complement(''.join(read))
    r = align.map_read(ref, read)
    assert r['mapped'] and r['strand'] == -1
    assert (r['ref_start'], r['ref_end']) == (200, 600)
    assert [d['position'] for d in r['differences']] == [300]


def test_map_read_reports_the_fraction_of_the_read_that_aligned():
    # Its own Random, not the module's shared one: whether 100 bp of random
    # junk happens to clear the flank thresholds depends on exactly which
    # bases it is, which would otherwise vary with how much of the shared
    # sequence other tests had already consumed before this one ran.
    rng = random.Random(1)
    ref = rand_dna(800, rng=rng)
    read = ref[200:600]                                      # the whole read matches, nothing trimmed off
    r = align.map_read(ref, read)
    assert r['read_length'] == 400 and r['aligned_fraction'] == 100.0

    with_junk = ref[200:500] + rand_dna(100, rng=rng)         # the last 100 bp of 400 is unrelated junk
    r = align.map_read(ref, with_junk)
    assert r['read_length'] == 400 and r['aligned_fraction'] == 75.0

    too_short = align.map_read(ref, rand_dna(10, rng=rng))
    assert too_short['mapped'] is False and too_short['read_length'] == 10 and too_short['aligned_fraction'] == 0.0


def test_map_read_across_origin():
    ref = rand_dna(600)
    read = ref[500:] + ref[:150]
    r = align.map_read(ref, read, circular=True)
    assert r['mapped'] and r['ref_start'] == 500 and r['ref_end'] == 150 and not r['differences']
    assert align.coverage(600, [r]) == [[0, 150], [500, 600]]


def test_pairwise_identity():
    a = rand_dna(300)
    res = align.pairwise(a, model.reverse_complement(a[50:250]))
    assert res['reverse_complemented'] and res['identity'] == 100.0


def test_map_read_finds_a_large_insertion_between_two_matching_flanks():
    """
    A read with an unexpected 300 bp insert in the middle: a single local
    alignment would only keep the better-scoring flank and silently drop the
    other and the insert itself. Both flanks should come back, stitched
    together with the insert held as read bases the reference lacks.
    """
    ref = rand_dna(1000)
    insert = rand_dna(300)
    read = ref[100:400] + insert + ref[400:700]
    r = align.map_read(ref, read)
    assert r['mapped'] and r['strand'] == 1
    assert (r['ref_start'], r['ref_end']) == (100, 700)
    assert r['aligned_length'] >= 580          # both 300 bp flanks, allowing a little edge noise
    # The exact junction base can fall either side of 400 by chance (a base
    # there can coincidentally extend whichever flank reaches it first); what
    # matters is that both flanks were found, neither overlapping, close to it.
    assert len(r['segments']) == 2
    first, second = r['segments']
    assert first['ref_start'] == 100 and second['ref_end'] == 700
    assert first['ref_end'] <= second['ref_start']
    assert abs(first['ref_end'] - 400) <= 5 and abs(second['ref_start'] - 400) <= 5
    # The whole insert is one entry, with its length, not one entry per base.
    ins = [d for d in r['differences'] if d['type'] == 'insertion']
    assert len(ins) == 1 and ins[0]['length'] >= 280 and len(ins[0]['read']) == ins[0]['length']
    assert not [d for d in r['differences'] if d['type'] == 'deletion']
    # Touching segments (nothing of the reference was skipped) merge into one span.
    assert align.coverage(1000, [r]) == [[100, 700]]


def test_map_read_identity_counts_inserted_and_deleted_bases():
    """
    The identity reported counts every base the read has extra or lacks, so
    a read with a large insertion no longer reads as 100% identical; whether
    it maps rests on the bases that pair up, so it still does.
    """
    ref = rand_dna(1000)
    clean = align.map_read(ref, ref[100:700])
    assert clean['identity'] == clean['base_identity'] == 100.0 and clean['indel_bases'] == 0

    r = align.map_read(ref, ref[100:400] + rand_dna(60) + ref[400:700])
    assert r['mapped']
    assert r['base_identity'] >= 99.0                     # the bases that pair up all agree
    assert 50 <= r['indel_bases'] <= 70                   # the insertion, give or take its edges
    assert r['identity'] == round(100.0 * (len(r['top']) - r['indel_bases']
                                           - sum(d['type'] == 'mismatch' for d in r['differences']))
                                  / len(r['top']), 1)
    assert r['identity'] < 92.0

    # A 300 bp insertion between 300 bp flanks still maps, though most of its
    # columns are not a match.
    big = align.map_read(ref, ref[100:400] + rand_dna(300) + ref[400:700])
    assert big['mapped'] and big['identity'] < 70.0 and big['base_identity'] >= 99.0


def test_map_read_segments_report_their_span_in_the_physical_read():
    """
    Each segment's read_start/read_end locates it in the read as uploaded -
    not the quality-trimmed, and for a reverse-strand read not the
    reverse-complemented, core used internally for alignment - which is what
    the UI needs to show which stretch of the physical read did or did not
    make it into the alignment.
    """
    ref = rand_dna(1000)
    insert = rand_dna(300)
    read = ref[100:400] + insert + ref[400:700]

    r = align.map_read(ref, read)
    assert r['strand'] == 1
    first, second = r['segments']
    assert first['read_start'] == 0 and abs(first['read_end'] - 300) <= 5
    assert abs(second['read_start'] - 600) <= 5 and second['read_end'] == 900

    # Reverse-complementing the physical read flips which end holds which
    # flank: the segment that matches reference 400-700 now comes first.
    r = align.map_read(ref, model.reverse_complement(read))
    assert r['strand'] == -1
    first, second = r['segments']
    assert first['read_start'] == 0 and abs(first['read_end'] - 300) <= 5
    assert abs(second['read_start'] - 600) <= 5 and second['read_end'] == 900
    assert abs(first['ref_start'] - 400) <= 5 and first['ref_end'] == 700
    assert second['ref_start'] == 100 and abs(second['ref_end'] - 400) <= 5


def test_map_read_groups_a_run_of_indel_bases_into_one_difference():
    """A stretch of inserted or deleted bases is one difference with a length, not one per base."""
    ref = rand_dna(500)
    inserted = ref[:200] + 'ACGTACGTAC' + ref[200:]          # a 10 bp insertion
    r = align.map_read(ref, inserted)
    # An equally-scoring alignment can place the gap a base or two either
    # side when the insert happens to share bases with what is next to it;
    # what matters is one entry, with the insertion's own length.
    assert len(r['differences']) == 1
    d = r['differences'][0]
    assert d['type'] == 'insertion' and abs(d['position'] - 200) <= 3 and d['length'] == 10 and len(d['read']) == 10

    deleted = ref[:200] + ref[210:]                          # a 10 bp deletion
    r = align.map_read(ref, deleted)
    assert len(r['differences']) == 1
    d = r['differences'][0]
    assert d['type'] == 'deletion' and abs(d['position'] - 200) <= 3 and d['length'] == 10 and len(d['ref']) == 10

    # A lone mismatch next to a run of insertions stays its own entry.
    mixed = list(ref)
    mismatch_at = 50
    mixed[mismatch_at] = 'A' if mixed[mismatch_at] != 'A' else 'C'
    mixed = ''.join(mixed[:200]) + 'TTTTT' + ''.join(mixed[200:])
    r = align.map_read(ref, mixed)
    assert len(r['differences']) == 2
    kinds = {(d['type'], d['length']) for d in r['differences']}
    assert kinds == {('mismatch', 1), ('insertion', 5)}
    positions = {d['type']: d['position'] for d in r['differences']}
    assert positions['mismatch'] == mismatch_at and abs(positions['insertion'] - 200) <= 3


def test_map_read_keeps_today_s_single_flank_when_the_rest_is_junk():
    """A short, unrelated tail that does not itself align anywhere is left alone."""
    ref = rand_dna(1000)
    read = ref[100:500] + rand_dna(15)
    r = align.map_read(ref, read)
    assert r['mapped'] and len(r['segments']) == 1
    # The junk tail is too short to ever pass the flank thresholds, but the
    # main hit's own boundary can still land a base or two into it by chance.
    seg = r['segments'][0]
    assert seg['ref_start'] == 100 and abs(seg['ref_end'] - 500) <= 5


def _real_gateway():
    """
    An LR pair as real plasmids are, unlike ``_gateway()`` above.

    An attL and its attR do NOT carry the same 25 bp: they share only the att core, 15 bp at att1 and
    19 bp at att2, inside arms of their own. Both plasmids also carry one short stretch of common
    backbone that is LONGER than the att1 core, as two real vectors do (here 21 bp, as a pUC-derived
    entry clone and destination share).
    """
    rng = random.Random(20261111)
    draw = lambda n: rand_dna(n, rng=rng)
    core1, core2 = 'TTTGTACAAAAAAGC', 'CAGCTTTCTTGTACAAAGT'     # what att1 / att2 partners share
    shared_bb = draw(21)                                        # common backbone, longer than core1
    gene, ccdb, entry_bb, dest_bb = draw(600), draw(1500), draw(900), draw(2400)

    def site(label, core, start):
        # The shape seqio gives a parsed feature: its /label becomes 'name'.
        return {'id': model.new_id(), 'name': label, 'type': 'protein_bind', 'strand': 1,
                'start': start, 'end': start + 60 + len(core) + 60}

    # Each att site is its own arms around the shared core, so only the core is in common.
    l1, l2 = draw(60) + core1 + draw(60), draw(60) + core2 + draw(60)
    r1, r2 = draw(60) + core1 + draw(60), draw(60) + core2 + draw(60)
    entry_seq = l1 + gene + l2 + entry_bb + shared_bb + draw(120)
    entry = model.make_document('entry clone', entry_seq, True, [
        site('attL1', core1, 0), site('attL2', core2, len(l1) + len(gene))])
    dest_seq = r1 + ccdb + r2 + dest_bb + shared_bb + draw(120)
    dest = model.make_document('destination', dest_seq, True, [
        site('attR1', core1, 0), site('attR2', core2, len(r1) + len(ccdb))])
    return entry, dest, gene, ccdb, entry_bb, dest_bb


def test_an_lr_with_real_att_sites_works_at_the_default_core():
    """A real attL/attR pair shares only 15 bp at att1: the default used to find nothing at all."""
    entry, dest, gene, ccdb, entry_bb, dest_bb = _real_gateway()
    products = assembly.recombine(entry, dest)          # no min_core: the default must do
    assert products, 'no product from a pair of real Gateway plasmids'

    clone = products[0]['document']['sequence'] * 2
    assert gene in clone, 'the expression clone is not first'
    assert dest_bb in clone, 'it keeps the destination backbone'
    assert ccdb not in clone and entry_bb not in clone, 'ccdB and the entry backbone are swapped out'
    assert products[0]['at_sites'] is True
    # The by-product of the same crossover is reported too.
    assert any(ccdb in p['document']['sequence'] * 2 and entry_bb in p['document']['sequence'] * 2
               for p in products), 'the by-product is missing'


def test_a_shared_backbone_never_outranks_a_crossover_at_the_att_sites():
    """The 21 bp the two plasmids share in their backbone is longer than the 15 bp att1 core."""
    entry, dest, gene, ccdb, _, _ = _real_gateway()
    # Asked for a length by hand, every shared stretch is a candidate, the 21 bp of backbone among them.
    products = assembly.recombine(entry, dest, min_core=15)
    at_sites = [p['at_sites'] for p in products]
    assert at_sites[0] and at_sites[:2] == [True, True]
    assert at_sites == sorted(at_sites, reverse=True), 'a chance match is listed above a real crossover'
    # One that crosses over in the shared backbone is still offered, but marked and lower down.
    assert any(p['at_sites'] is False for p in products)
    # Left to itself it does not offer them at all: the att pair settles what the reaction is.
    assert [p['sites'] for p in assembly.recombine(entry, dest)] == [['att1', 'att2'], ['att2', 'att1']]


def test_a_crossover_is_at_the_sites_when_only_one_parent_names_them():
    """A file with no annotation is common; one parent naming its att sites is enough."""
    entry, dest, gene, _, _, _ = _real_gateway()
    bare = dict(dest, features=[])
    products = assembly.recombine(entry, bare)
    assert products[0]['at_sites'] is True and gene in products[0]['document']['sequence'] * 2



def test_the_att_sites_are_found_and_their_core_measured():
    """No core length is given: attL1 is paired with attR1 and the overlap worked out."""
    entry, dest, gene, ccdb, entry_bb, dest_bb = _real_gateway()
    a, b = entry['sequence'].upper(), dest['sequence'].upper()
    cores = {label: length for _, _, length, label in assembly.att_cores(entry, dest, a, b, 60)}
    assert cores == {'att1': 15, 'att2': 19}, 'the cores were not measured off the annotated sites'

    products = assembly.recombine(entry, dest)      # no min_core at all
    # A Gateway pair gives its two products and nothing else.
    assert len(products) == 2, [p['length'] for p in products]
    assert all(sorted(p['sites']) == ['att1', 'att2'] for p in products)
    clone = products[0]['document']['sequence'] * 2
    assert gene in clone and dest_bb in clone
    assert ccdb not in clone and entry_bb not in clone
    assert ccdb in products[1]['document']['sequence'] * 2, 'the by-product carries ccdB'


def test_att_sites_of_unusual_length_are_taken_as_they_are():
    """The core is measured, not assumed, so a vector pair sharing more or less still works."""
    import random as _random
    rng = _random.Random(7)
    draw = lambda n: rand_dna(n, rng=rng)
    core1, core2 = draw(22), draw(17)               # this pair's own cores, neither 15 nor 19
    gene, ccdb, entry_bb, dest_bb = draw(400), draw(900), draw(700), draw(1500)

    def site(label, core, start):
        return {'id': model.new_id(), 'name': label, 'type': 'protein_bind', 'strand': 1,
                'start': start, 'end': start + 40 + len(core) + 40}

    l1, l2 = draw(40) + core1 + draw(40), draw(40) + core2 + draw(40)
    r1, r2 = draw(40) + core1 + draw(40), draw(40) + core2 + draw(40)
    entry = model.make_document('entry', l1 + gene + l2 + entry_bb, True, [
        site('attL1', core1, 0), site('attL2', core2, len(l1) + len(gene))])
    dest = model.make_document('dest', r1 + ccdb + r2 + dest_bb, True, [
        site('attR1', core1, 0), site('attR2', core2, len(r1) + len(ccdb))])

    found = {label: (i, length) for i, _, length, label in
             assembly.att_cores(entry, dest, entry['sequence'], dest['sequence'], 60)}
    assert set(found) == {'att1', 'att2'}
    # Neither 15 nor 19: what these two vectors actually share. The arms either side are random,
    # so the measured stretch may run a base or two past the core planted here.
    for label, core in (('att1', core1), ('att2', core2)):
        i, length = found[label]
        assert length >= len(core), f'{label} measured {length}, shorter than the {len(core)} bp planted'
        assert core in entry['sequence'][max(0, i - 2):i + length + 2], f'{label} is not the planted core'
    assert found['att1'][1] != 15 and found['att2'][1] != 19, 'the usual lengths were assumed'
    products = assembly.recombine(entry, dest)
    assert products and gene in products[0]['document']['sequence'] * 2
    assert ccdb not in products[0]['document']['sequence'] * 2


def test_files_with_no_annotation_fall_back_to_the_known_att_cores():
    entry, dest, gene, ccdb, _, _ = _real_gateway()
    bare_entry, bare_dest = dict(entry, features=[]), dict(dest, features=[])
    products = assembly.recombine(bare_entry, bare_dest)
    assert products, 'nothing found without annotation'
    assert sorted(products[0]['sites']) == ['att1', 'att2']
    assert gene in products[0]['document']['sequence'] * 2
    assert ccdb not in products[0]['document']['sequence'] * 2


def test_lox_sites_still_work_without_any_att():
    """No att anywhere: it falls back to looking for a shared stretch, as loxP needs."""
    lox = 'ATAACTTCGTATAATGTATGCTATACGAAGTTAT'          # 34 bp, shared whole
    rng = random.Random(11)
    draw = lambda n: rand_dna(n, rng=rng)
    gene, acc_bb = draw(300), draw(800)
    donor = model.make_document('donor', draw(200) + lox + gene + lox + draw(200), True)
    acceptor = model.make_document('acc', lox + draw(150) + lox + acc_bb, True)
    products = assembly.recombine(donor, acceptor)
    assert products and gene in products[0]['document']['sequence'] * 2
    assert all(p['sites'] == [] for p in products), 'lox sites are not att sites'


def test_ligation_records_each_join():
    """A ligation product says where its fragments met and on which sticky end, for the page to draw."""
    vec = rand_dna(800) + 'GAATTC' + rand_dna(200)
    ins = rand_dna(50) + 'GAATTC' + rand_dna(300) + 'GAATTC' + rand_dna(50)
    vdoc = model.make_document('vec', vec, True)
    idoc = model.make_document('ins', ins, False)
    ifr = [i for i, f in enumerate(assembly.fragments_from(idoc, ['EcoRI'])) if f['left'] and f['right']][0]
    prod = assembly.restriction_ligation(vdoc, ['EcoRI'], 0, idoc, ['EcoRI'], ifr)[0]
    js = prod['junctions']
    # Two fragments, so two joins: the second into the first, and the circle closing.
    assert len(js) == len(prod['assembly']) == 2
    assert all(j['overhang'] == 'AATT' and j['kind'] == "5'" and j['enzymes'] == ['EcoRI'] for j in js)
    assert [j['left'] for j in js] == ['vec', 'ins'] and [j['right'] for j in js] == ['ins', 'vec']
    # Each join is where the next fragment starts, and the last one closes the circle.
    assert [j['at'] for j in js] == [prod['assembly'][1]['start'], len(prod['sequence'])]


# --- Golden Gate: a linear donor as well as a plasmid ----------------------

# A Level 0 module often arrives as synthesised DNA, a PCR product or annealed oligos rather
# than inside a vector. The digest is the same either way, but a linear sequence used to be
# refused outright ("a MoClo part is a circular plasmid"), so such a part could not be
# contributed to the library at all.

_BODY = 'ATGGCTAGCAAAGGAGAAGAACTTTTCACTGGAGTTGTCCCAATTCTTGTTGAATTAGATGGTGATGTTAATGGG'
# BsaI cuts GGTCTCN^NNNN; GAGACC is the same site read on the other strand.
_CORE = 'GGTCTC' + 'A' + 'AATG' + _BODY + 'CGCT' + 'T' + 'GAGACC'


def _gg(seq, circular, enzyme='BsaI'):
    from dnakit import goldengate
    return goldengate.analyze(model.make_document('pL0', seq, circular), [enzyme])


def test_a_linear_donor_releases_the_same_part_as_the_plasmid():
    linear = _gg('T' * 10 + _CORE + 'A' * 10, False)
    circular = _gg(_CORE + 'G' * 300, True)

    assert linear['ready'], [c['reason'] for c in linear['candidates']]
    assert circular['ready']
    a, b = linear['best']['insert'], circular['best']['insert']
    for key in ('part_sequence', 'part_length', 'overhang_5prime', 'overhang_3prime'):
        assert a[key] == b[key], key
    assert linear['best']['standard_moclo'] and linear['best']['topology'] == 'linear'
    assert circular['best']['topology'] == 'circular'
    # What is thrown away is the two arms, not a vector. The cut leaves the 3' overhang at the
    # head of the right arm (part_sequence adds it back), so the arms are 10+GGTCTCA = 17 and
    # CGCT+T+GAGACC+10 = 21.
    assert linear['best']['backbone_length'] is None
    assert linear['best']['flanking_length'] == 17 + 21
    assert linear['best']['flanking_length'] == 117 - a['length']


def test_sites_pointing_outwards_on_a_linear_donor_release_nothing():
    """Then both recognition sequences stay on the middle piece, so there is no clean insert."""
    outward = 'T' * 10 + 'GAGACC' + 'A' + _BODY + 'T' + 'GGTCTC' + 'A' * 10
    result = _gg(outward, False)
    assert not result['ready']
    assert 'clean insert' in result['candidates'][0]['reason']
    assert 'point inwards' in result['candidates'][0]['reason']


def test_one_site_on_a_linear_donor_is_still_refused():
    result = _gg('T' * 10 + 'GGTCTC' + 'A' + 'AATG' + _BODY + 'A' * 10, False)
    assert not result['ready']
    assert '1 sites found' in result['candidates'][0]['reason']


def test_a_linear_donor_with_a_site_inside_the_part_is_refused():
    # Three sites, so it never reaches the insert check.
    busy = 'T' * 10 + 'GGTCTC' + 'A' + 'AATG' + _BODY + 'GGTCTCA' + 'CGCT' + 'T' + 'GAGACC' + 'A' * 10
    result = _gg(busy, False)
    assert not result['ready']
    assert 'exactly 2' in result['candidates'][0]['reason']
