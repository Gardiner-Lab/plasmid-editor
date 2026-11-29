"""
Consistency between the editor and the MoClo Library Tool.

A sequence imported from (or contributed to) MoClo is *linked*, not copied:
saving it here writes the change back there, unless the MoClo record was also
changed in the meantime, which is reported as a conflict instead.
"""

import json
import sqlite3

from dnakit import model


def _insert_moclo_part(db_path, seq, part_id='p1', name='pPart', features=None):
    conn = sqlite3.connect(db_path)
    conn.execute('INSERT INTO parts (id, name, part_type, sequence, overhang_5prime, '
                 'overhang_3prime, lab_source, contributor, features) VALUES (?,?,?,?,?,?,?,?,?)',
                 (part_id, name, 'Coding', seq, seq[:4], seq[-4:], 'Weber', 'alice',
                  json.dumps(features) if features else None))
    conn.commit()
    conn.close()


def _read_moclo_part(db_path, part_id='p1'):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute('SELECT * FROM parts WHERE id = ?', (part_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def _import_part(user_client, part_id='p1'):
    r = user_client.post('/api/moclo/import', json={'kind': 'part', 'id': part_id})
    assert r.status_code == 201, r.get_json()
    return r.get_json()['sequence']


def test_importing_a_moclo_part_links_it(user_client, moclo_parts_db, rand_dna):
    _insert_moclo_part(moclo_parts_db['parts'], 'AATG' + rand_dna(200) + 'GCTT')
    saved = _import_part(user_client)
    assert saved['moclo_link'] == 'part:p1'
    assert saved['moclo_synced_hash']

    status = user_client.get(f"/api/sequences/{saved['id']}/moclo").get_json()
    assert status['linked'] is True and status['kind'] == 'part' and status['exists'] is True
    assert status['moclo_changed'] is False and status['local_changed'] is False


def test_editing_a_linked_sequence_updates_moclo(user_client, moclo_parts_db, rand_dna):
    """The headline behaviour: a change made here is a change there."""
    seq = 'AATG' + rand_dna(200) + 'GCTT'
    _insert_moclo_part(moclo_parts_db['parts'], seq,
                       features=[{'type': 'CDS', 'label': 'old', 'start': 4, 'end': 100, 'strand': 1}])
    sid = _import_part(user_client)['id']

    edited = 'AATG' + rand_dna(300) + 'GCTT'
    r = user_client.put(f'/api/sequences/{sid}', json={'document': {
        'name': 'pPart renamed', 'sequence': edited, 'circular': False,
        'description': 'changed in the editor',
        'features': [{'id': 'f1', 'name': 'newCDS', 'type': 'CDS',
                      'start': 4, 'end': 150, 'strand': 1}]}})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()['synced_to_moclo']['id'] == 'p1'

    row = _read_moclo_part(moclo_parts_db['parts'])
    assert row['sequence'] == edited, 'the MoClo part carries the edited sequence'
    assert row['name'] == 'pPart renamed'
    assert row['overhang_5prime'] == 'AATG' and row['overhang_3prime'] == 'GCTT'
    assert 'newCDS' in row['features'] and 'old' not in row['features']
    assert 'Sequence Editor' in (row['comments'] or ''), 'the change is attributed in MoClo'

    status = user_client.get(f'/api/sequences/{sid}/moclo').get_json()
    assert status['moclo_changed'] is False and status['local_changed'] is False


def test_overhangs_follow_an_edited_part(user_client, moclo_parts_db, rand_dna):
    _insert_moclo_part(moclo_parts_db['parts'], 'AATG' + rand_dna(150) + 'GCTT')
    sid = _import_part(user_client)['id']
    edited = 'GGAG' + rand_dna(150) + 'CGCT'     # re-fused onto different sites
    user_client.put(f'/api/sequences/{sid}', json={'document': {
        'name': 'pPart', 'sequence': edited, 'circular': False, 'features': []}})
    row = _read_moclo_part(moclo_parts_db['parts'])
    assert (row['overhang_5prime'], row['overhang_3prime']) == ('GGAG', 'CGCT')


def test_concurrent_change_in_moclo_is_a_conflict(user_client, moclo_parts_db, rand_dna):
    """A change made in MoClo must never be silently overwritten."""
    _insert_moclo_part(moclo_parts_db['parts'], 'AATG' + rand_dna(200) + 'GCTT')
    sid = _import_part(user_client)['id']

    other = 'AATG' + rand_dna(260) + 'GCTT'
    conn = sqlite3.connect(moclo_parts_db['parts'])
    conn.execute('UPDATE parts SET sequence = ?, name = ? WHERE id = ?',
                 (other, 'pPart (MoClo)', 'p1'))
    conn.commit()
    conn.close()

    mine = 'AATG' + rand_dna(210) + 'GCTT'
    body = {'document': {'name': 'pPart (editor)', 'sequence': mine,
                         'circular': False, 'features': []}}
    r = user_client.put(f'/api/sequences/{sid}', json=body)
    assert r.status_code == 409
    payload = r.get_json()
    assert payload['conflict'] is True and 'also changed in the MoClo tool' in payload['error']
    assert _read_moclo_part(moclo_parts_db['parts'])['sequence'] == other, 'MoClo left untouched'
    # The local save still happened, so no work is lost.
    assert user_client.get(f'/api/sequences/{sid}').get_json()['sequence']['sequence'] == mine
    assert user_client.get(f'/api/sequences/{sid}/moclo').get_json()['moclo_changed'] is True

    r = user_client.put(f'/api/sequences/{sid}', json={**body, 'force': True})
    assert r.status_code == 200
    assert _read_moclo_part(moclo_parts_db['parts'])['sequence'] == mine


def test_pull_discards_local_changes(user_client, moclo_parts_db, rand_dna):
    seq = 'AATG' + rand_dna(200) + 'GCTT'
    _insert_moclo_part(moclo_parts_db['parts'], seq)
    sid = _import_part(user_client)['id']
    user_client.put(f'/api/sequences/{sid}', json={'document': {
        'name': 'local edit', 'sequence': 'AATG' + rand_dna(50) + 'GCTT',
        'circular': False, 'features': []}, 'sync': False})

    r = user_client.post(f'/api/sequences/{sid}/moclo/pull', json={})
    assert r.status_code == 200
    assert r.get_json()['sequence']['sequence'] == seq
    assert user_client.get(f'/api/sequences/{sid}/moclo').get_json()['local_changed'] is False


def test_unlink_stops_syncing(user_client, moclo_parts_db, rand_dna):
    seq = 'AATG' + rand_dna(200) + 'GCTT'
    _insert_moclo_part(moclo_parts_db['parts'], seq)
    sid = _import_part(user_client)['id']

    assert user_client.post(f'/api/sequences/{sid}/moclo/unlink', json={}).status_code == 200
    assert user_client.get(f'/api/sequences/{sid}/moclo').get_json() == {'linked': False}

    user_client.put(f'/api/sequences/{sid}', json={'document': {
        'name': 'now independent', 'sequence': 'AATG' + rand_dna(90) + 'GCTT',
        'circular': False, 'features': []}})
    assert _read_moclo_part(moclo_parts_db['parts'])['sequence'] == seq, 'MoClo left alone'


def test_unlinked_sequences_never_touch_moclo(user_client, moclo_parts_db, rand_dna):
    seq = 'AATG' + rand_dna(200) + 'GCTT'
    _insert_moclo_part(moclo_parts_db['parts'], seq)
    r = user_client.post('/api/sequences',
                         json={'document': model.make_document('unrelated', rand_dna(500), True)})
    sid = r.get_json()['sequence']['id']
    user_client.put(f'/api/sequences/{sid}',
                    json={'document': model.make_document('unrelated v2', rand_dna(400), True)})
    assert _read_moclo_part(moclo_parts_db['parts'])['sequence'] == seq


def test_sync_reports_a_deleted_moclo_record(user_client, moclo_parts_db, rand_dna):
    _insert_moclo_part(moclo_parts_db['parts'], 'AATG' + rand_dna(200) + 'GCTT')
    sid = _import_part(user_client)['id']
    conn = sqlite3.connect(moclo_parts_db['parts'])
    conn.execute('DELETE FROM parts WHERE id = ?', ('p1',))
    conn.commit()
    conn.close()

    assert user_client.get(f'/api/sequences/{sid}/moclo').get_json()['exists'] is False
    r = user_client.put(f'/api/sequences/{sid}', json={'document': {
        'name': 'x', 'sequence': 'AATG' + rand_dna(80) + 'GCTT',
        'circular': False, 'features': []}})
    assert r.status_code == 409 and 'no longer exists' in r.get_json()['error']


def test_contributing_links_for_future_edits(user_client, moclo_parts_db, rand_dna):
    insert = rand_dna(400)
    seq = 'GGTCTCA' + 'AATG' + insert + 'GCTT' + 'TGAGACC' + rand_dna(2000)
    r = user_client.post('/api/sequences', json={
        'document': model.make_document('pNew', seq, True), 'golden_gate': True})
    sid = r.get_json()['sequence']['id']
    contributed = user_client.post(f'/api/sequences/{sid}/contribute', json={})
    assert contributed.status_code == 201, contributed.get_json()
    part_id = contributed.get_json()['contributed']['part_id']

    status = user_client.get(f'/api/sequences/{sid}/moclo').get_json()
    assert status['linked'] is True and status['id'] == part_id

    # A later edit of the source plasmid reaches the part it became -- as the insert the
    # plasmid releases, not as the whole plasmid. Writing the document back wholesale left a
    # part holding an entire plasmid, with the plasmid's first and last four bases stored as
    # its fusion sites, so it matched nothing and silently stopped assembling.
    new_insert = rand_dna(500)
    edited = 'GGTCTCA' + 'AATG' + new_insert + 'GCTT' + 'TGAGACC' + rand_dna(2000)
    r = user_client.put(f'/api/sequences/{sid}', json={'document': {
        'name': 'pNew', 'sequence': edited, 'circular': True, 'features': []}})
    assert r.status_code == 200, r.get_json()
    row = _read_moclo_part(moclo_parts_db['parts'], part_id)
    assert row['sequence'] == ('AATG' + new_insert + 'GCTT').upper()
    assert row['sequence'] != edited.upper(), 'a part is not the whole plasmid it came out of'
    assert (row['overhang_5prime'], row['overhang_3prime']) == ('AATG', 'GCTT')
    # `size` is the molecule you pipette, so it follows the donor.
    assert row['size'] == len(edited)


def test_content_hash_ignores_feature_order(moclo_parts_db):
    from app.services import moclo_bridge
    a = [{'label': 'x', 'type': 'CDS', 'start': 1, 'end': 9, 'strand': 1},
         {'label': 'y', 'type': 'promoter', 'start': 20, 'end': 30, 'strand': -1}]
    assert (moclo_bridge.content_hash('n', 'ACGT', a)
            == moclo_bridge.content_hash('n', 'ACGT', list(reversed(a))))
    assert (moclo_bridge.content_hash('n', 'ACGT', a)
            != moclo_bridge.content_hash('n', 'ACGA', a))


# --- a part, or the donor it came from ---------------------------------------------------

# A `parts` row holds the released insert with its two fusion sites. Two kinds of editor
# document can be linked to one: the part itself (imported) or the donor it was contributed
# from. Only the first is written back as it stands.

def test_an_imported_part_is_written_back_as_it_stands(user_client, moclo_parts_db, rand_dna):
    """It carries no Type IIS sites -- they were cut away -- so it is the row, not a donor."""
    _insert_moclo_part(moclo_parts_db['parts'], 'AATG' + rand_dna(200) + 'GCTT')
    seq = _import_part(user_client)
    assert seq['circular'] is False, 'a part is linear: the insert with its fusion sites'

    edited = 'AATG' + rand_dna(260) + 'GCTT'
    r = user_client.put(f"/api/sequences/{seq['id']}", json={'document': {
        'name': 'pPart', 'sequence': edited, 'circular': False, 'features': []}})
    assert r.status_code == 200, r.get_json()
    row = _read_moclo_part(moclo_parts_db['parts'])
    assert row['sequence'] == edited.upper(), 'the part itself goes back whole'
    assert (row['overhang_5prime'], row['overhang_3prime']) == ('AATG', 'GCTT')


def test_a_linear_donor_can_be_contributed_and_keeps_its_fragment_size(
        user_client, moclo_parts_db, rand_dna):
    """
    A Level 0 module often arrives as synthesised DNA or a PCR product rather than in a
    vector. It used to be refused outright ("a MoClo part is a circular plasmid").
    """
    insert = rand_dna(300)
    donor = rand_dna(20) + 'GGTCTCA' + 'AATG' + insert + 'GCTT' + 'TGAGACC' + rand_dna(20)
    r = user_client.post('/api/sequences', json={
        'document': model.make_document('L0 fragment', donor, False), 'golden_gate': True})
    sid = r.get_json()['sequence']['id']

    c = user_client.post(f'/api/sequences/{sid}/contribute',
                         json={'lab_source': 'Weber', 'metadata': {'level': 0}})
    assert c.status_code == 201, c.get_json()
    part_id = c.get_json()['contributed']['part_id']

    row = _read_moclo_part(moclo_parts_db['parts'], part_id)
    assert row['sequence'] == ('AATG' + insert + 'GCTT').upper()
    assert (row['overhang_5prime'], row['overhang_3prime']) == ('AATG', 'GCTT')
    # What you pipette is the fragment, so that is the size the reaction calculator gets.
    assert row['size'] == len(donor)
    # A level of 0 arriving as a number used to be dropped as falsy.
    assert row['level'] == '0'
    assert 'linear' in (row['comments'] or '')


# --- the assembly sites a part must not carry --------------------------------------------

# Writing straight to the shared database skipped the check the MoClo tool applies on its own
# upload form, so the editor could contribute a part MoClo itself would have turned away: it
# went in as Level 0 with a BpiI site inside it, and would have been cut apart at Level 2.

def _donor_with(insert, rand_dna):
    return 'GGTCTCA' + 'AATG' + insert + 'GCTT' + 'TGAGACC' + rand_dna(500)


def _contribute(user_client, donor, **meta):
    r = user_client.post('/api/sequences', json={
        'document': model.make_document('pGap', donor, True), 'golden_gate': True})
    sid = r.get_json()['sequence']['id']
    return sid, user_client.post(f'/api/sequences/{sid}/contribute',
                                 json={'lab_source': 'Weber', 'metadata': meta})


def test_a_part_with_an_internal_bpii_site_is_refused(user_client, moclo_parts_db, rand_dna):
    donor = _donor_with(rand_dna(150) + 'GAAGAC' + rand_dna(150), rand_dna)
    _, r = _contribute(user_client, donor, level=0)
    assert r.status_code == 400, r.get_json()
    message = r.get_json()['error']
    assert 'BpiI restriction site(s) found at position(s)' in message
    assert 'internal restriction sites' in message


def test_an_internal_site_is_refused_when_no_level_is_given(user_client, moclo_parts_db, rand_dna):
    """MoClo checks a part whose level is unspecified, so the bridge must too."""
    donor = _donor_with(rand_dna(150) + 'GTCTTC' + rand_dna(150), rand_dna)
    _, r = _contribute(user_client, donor)
    assert r.status_code == 400
    assert 'BpiI' in r.get_json()['error']


def test_a_level_1_construct_may_carry_the_sites_level_2_needs(user_client, moclo_parts_db, rand_dna):
    """A Level 1 part is meant to carry BpiI sites; refusing it would be wrong."""
    insert = rand_dna(150) + 'GAAGAC' + rand_dna(150)
    _, r = _contribute(user_client, _donor_with(insert, rand_dna), level=1)
    assert r.status_code == 201, r.get_json()
    row = _read_moclo_part(moclo_parts_db['parts'], r.get_json()['contributed']['part_id'])
    assert row['level'] == '1' and 'GAAGAC' in row['sequence']


def test_a_clean_part_still_goes_in(user_client, moclo_parts_db, rand_dna):
    insert = rand_dna(300)
    _, r = _contribute(user_client, _donor_with(insert, rand_dna), level=0)
    assert r.status_code == 201, r.get_json()


def test_an_assembly_site_cannot_be_edited_into_a_part_afterwards(
        user_client, moclo_parts_db, rand_dna):
    """Clean when contributed, then a BpiI site edited in: the write-back must refuse it."""
    _insert_moclo_part(moclo_parts_db['parts'], 'AATG' + rand_dna(200) + 'GCTT')
    seq = _import_part(user_client)
    spoiled = 'AATG' + rand_dna(100) + 'GAAGAC' + rand_dna(100) + 'GCTT'
    r = user_client.put(f"/api/sequences/{seq['id']}", json={'document': {
        'name': 'pPart', 'sequence': spoiled, 'circular': False, 'features': []}})
    assert r.status_code >= 400, r.get_json()
    assert 'BpiI' in str(r.get_json())
    # The library still holds the part as it was.
    assert 'GAAGAC' not in _read_moclo_part(moclo_parts_db['parts'])['sequence']
