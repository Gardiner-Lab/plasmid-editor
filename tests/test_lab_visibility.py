"""
Who sees a plasmid, inside the lab suite: its owner's chair group (labs that
work together, set by an administrator), read-only beyond the owner's own labs.
Being an administrator adds nothing: an administrator sees what the labs they
are in see, and in no lab only their own. A lab in no chair group keeps its plasmids to itself, and
nothing is seen by every lab: the old "public" setting is no longer read.
Someone may be in several labs.
"""

import io
import sqlite3

import pytest

from tests.test_shared_accounts import _moclo_users_db

READ = b'>r1\n' + b'ACGT' * 50 + b'\n'
PEOPLE = ('ana', 'ben', 'lead', 'zoe', 'max', 'tom', 'boss', 'chief')
ADMINS = ('boss', 'chief')     # boss is in no lab; chief is a member of Jones Lab


def _suite(tmp_dbs, monkeypatch, chair_groups: bool):
    """Gardiner Lab (ana, ben, lead; max too), Smith Lab (zoe, max), Jones Lab (tom, chief);
    with chair groups, Gardiner and Smith are in one and Jones in none. boss and chief
    are administrators; boss is in no lab."""
    monkeypatch.setenv('SUITE_AUTH', 'proxy')
    suite = f"{tmp_dbs['dir']}/suite.db"
    monkeypatch.setenv('SUITE_DATABASE_PATH', suite)
    _moclo_users_db(tmp_dbs['moclo'], [(f'm-{u}', u, f'{u}-password', 1 if u in ADMINS else 0)
                                       for u in PEOPLE])
    conn = sqlite3.connect(suite)
    if chair_groups:
        conn.executescript("""
            CREATE TABLE labs (id TEXT PRIMARY KEY, name TEXT, chair_group_id TEXT);
            INSERT INTO labs VALUES ('g', 'Gardiner Lab', 'c1'), ('s', 'Smith Lab', 'c1'),
                                    ('j', 'Jones Lab', NULL);
        """)
    else:
        conn.executescript("""
            CREATE TABLE labs (id TEXT PRIMARY KEY, name TEXT);
            INSERT INTO labs VALUES ('g', 'Gardiner Lab'), ('s', 'Smith Lab'), ('j', 'Jones Lab');
        """)
    conn.executescript("""
        CREATE TABLE members (username TEXT PRIMARY KEY, lab_id TEXT, role TEXT, joined_at TEXT);
        CREATE TABLE lab_members (username TEXT, lab_id TEXT, role TEXT, lab_admin INTEGER DEFAULT 0,
                                  joined_at TEXT, PRIMARY KEY (username, lab_id));
        INSERT INTO lab_members VALUES ('ana', 'g', 'member', 0, '1'), ('ben', 'g', 'member', 0, '2'),
                                       ('lead', 'g', 'lab_lead', 0, '3'), ('zoe', 's', 'member', 0, '4'),
                                       ('max', 's', 'member', 0, '5'), ('max', 'g', 'member', 0, '6'),
                                       ('tom', 'j', 'member', 0, '7'), ('chief', 'j', 'member', 0, '8');
    """)
    conn.commit()
    conn.close()
    return tmp_dbs


@pytest.fixture()
def chair(tmp_dbs, monkeypatch):
    return _suite(tmp_dbs, monkeypatch, chair_groups=True)


@pytest.fixture()
def labs(tmp_dbs, monkeypatch):
    return _suite(tmp_dbs, monkeypatch, chair_groups=False)


def who(name):
    return {'X-Suite-User': name}


def _make(client, name='pGard', owner='ana'):
    made = client.post('/api/sequences', headers=who(owner), json={'document': {
        'name': name, 'sequence': 'ACGT' * 100, 'circular': True}})
    assert made.status_code == 201, made.get_json()
    return made.get_json()['sequence']


def test_a_plasmid_is_its_chair_groups(chair, client):
    pid = _make(client)['id']
    status = lambda name: client.get(f'/api/sequences/{pid}', headers=who(name)).status_code
    # Gardiner Lab, and Smith Lab in its chair group; not Jones Lab, in none, nor the administrators.
    assert [status(n) for n in PEOPLE] == [200, 200, 200, 200, 200, 403, 403, 403]
    listed = lambda name: {s['name'] for s in client.get('/api/sequences', headers=who(name)).get_json()['sequences']}
    assert 'pGard' in listed('zoe') and 'pGard' not in listed('tom')
    # Only its owner and her lead change it; the chair group looks.
    change = lambda name: client.get(f'/api/sequences/{pid}', headers=who(name)).get_json()['sequence']['can_change']
    assert (change('ana'), change('lead'), change('ben'), change('zoe')) == (True, True, False, False)
    assert client.patch(f'/api/sequences/{pid}', headers=who('zoe'),
                        json={'golden_gate': True, 'sync': False}).status_code == 403


def test_nothing_is_seen_by_every_lab(chair, client):
    # A page from before still sends "public"; it changes nothing.
    made = client.post('/api/sequences', headers=who('ana'), json={'document': {
        'name': 'pOld', 'sequence': 'ACGT' * 100, 'circular': True}, 'public': True}).get_json()['sequence']
    assert 'public' not in made
    assert client.get(f"/api/sequences/{made['id']}", headers=who('tom')).status_code == 403
    assert client.patch(f"/api/sequences/{made['id']}", headers=who('ana'),
                        json={'public': True, 'sync': False}).status_code == 200
    assert client.get(f"/api/sequences/{made['id']}", headers=who('tom')).status_code == 403


def test_a_plasmid_ticked_public_before_drops_back_to_its_chair_group(chair, client, tmp_dbs):
    pid = _make(client, 'pWasPublic')['id']
    from app.models.database import get_connection
    with get_connection() as conn:
        conn.execute('UPDATE sequences SET public = 1 WHERE id = ?', (pid,))
    assert client.get(f'/api/sequences/{pid}', headers=who('zoe')).status_code == 200
    assert client.get(f'/api/sequences/{pid}', headers=who('tom')).status_code == 403


def test_without_chair_groups_a_plasmid_is_its_labs(labs, client):
    pid = _make(client)['id']
    status = lambda name: client.get(f'/api/sequences/{pid}', headers=who(name)).status_code
    # All of Gardiner Lab (Max too, who is in it as well); not Smith Lab's Zoe, nor the administrators.
    assert [status(n) for n in PEOPLE] == [200, 200, 200, 403, 200, 403, 403, 403]


def test_sequencing_is_seen_by_the_chair_group_and_added_by_the_owners_labs(chair, client):
    made = _make(client, 'pSeq')
    r = client.post(f"/api/sequences/{made['id']}/reads", headers=who('ana'),
                    data={'file': (io.BytesIO(READ), 'r1.fasta')}, content_type='multipart/form-data')
    assert r.status_code in (200, 201), r.get_json()
    on_page = lambda name: {s['name'] for s in client.get('/api/sequences?sequencing=true',
                                                          headers=who(name)).get_json()['sequences']}
    assert 'pSeq' in on_page('ben') and 'pSeq' in on_page('zoe') and 'pSeq' not in on_page('tom')
    reads = lambda name: client.get(f"/api/sequences/{made['id']}/reads", headers=who(name)).status_code
    assert (reads('ben'), reads('zoe'), reads('tom')) == (200, 200, 403)
    view = lambda name: client.get(f"/api/sequences/{made['id']}/sequencing",
                                   headers=who(name)).get_json()['sequence']['can_add_reads']
    # Ben's lab adds reads; Zoe's, elsewhere in the chair group, only looks.
    assert view('ben') is True and view('zoe') is False
    added = client.post(f"/api/sequences/{made['id']}/reads", headers=who('zoe'),
                        data={'file': (io.BytesIO(READ), 'r2.fasta')}, content_type='multipart/form-data')
    assert added.status_code == 403


def test_feature_entries_of_someone_who_left_reach_their_labs_lead(chair, client):
    """A person's own feature-library entries are theirs, until they are archived: then their lab's leads see them."""
    added = client.post('/api/library', headers=who('ana'),
                        json={'entries': [{'name': 'anaTag', 'sequence': 'GATTACAGATTACA', 'type': 'misc_feature'}]})
    assert added.status_code in (200, 201), added.get_json()
    names = lambda name: {e['name'] for e in client.get('/api/library', headers=who(name)).get_json()['custom']}
    assert 'anaTag' in names('ana') and 'anaTag' not in names('lead')
    conn = sqlite3.connect(f"{chair['dir']}/suite.db")
    conn.execute('CREATE TABLE archived (username TEXT PRIMARY KEY, archived_at TEXT, archived_by TEXT)')
    conn.execute("INSERT INTO archived VALUES ('ana', '2026-11-08', 'lead')")
    conn.commit()
    conn.close()
    assert 'anaTag' in names('lead')
    assert not {'anaTag'} & (names('ben') | names('tom') | names('boss') | names('chief'))


def test_a_sequence_is_deleted_by_its_uploader_and_their_lab_admin(chair, client, tmp_dbs):
    # The suite keeps a lab admin as a lab lead with lab_admin set.
    conn = sqlite3.connect(f"{tmp_dbs['dir']}/suite.db")
    conn.execute("UPDATE lab_members SET lab_admin = 1 WHERE username = 'lead'")
    conn.commit()
    conn.close()
    pids = {n: _make(client, n)['id'] for n in ('pOne', 'pTwo', 'pThree')}
    flag = lambda name: {s['name']: s['can_delete'] for s in
                         client.get('/api/sequences', headers=who(name)).get_json()['sequences']}
    # Ana uploaded them; Ben is her lab mate, Zoe in the chair group: they only look.
    assert [flag(n)['pOne'] for n in ('ana', 'lead', 'ben', 'zoe')] == [True, True, False, False]
    delete = lambda name, pid: client.delete(f'/api/sequences/{pid}', headers=who(name))
    assert delete('ben', pids['pOne']).status_code == 403
    assert 'uploaded' in delete('zoe', pids['pOne']).get_json()['error']
    assert [delete(n, pids['pOne']).status_code for n in ('tom', 'boss', 'chief')] == [403, 403, 403]
    assert [delete(n, pids[p]).status_code for n, p in
            (('ana', 'pOne'), ('lead', 'pTwo'), ('ana', 'pThree'))] == [200, 200, 200]
    assert not client.get('/api/sequences', headers=who('ana')).get_json()['sequences']


def test_a_read_is_removed_by_whoever_uploaded_it(chair, client):
    pid = _make(client, 'pReads')['id']
    upload = lambda name, fn: client.post(f'/api/sequences/{pid}/reads', headers=who(name),
                                          data={'file': (io.BytesIO(READ), fn)},
                                          content_type='multipart/form-data').get_json()['reads'][0]['id']
    anas, bens = upload('ana', 'a.fasta'), upload('ben', 'b.fasta')
    removable = lambda name: {r['id']: r['can_remove'] for r in
                              client.get(f'/api/sequences/{pid}/sequencing', headers=who(name)).get_json()['reads']}
    assert removable('ben') == {anas: False, bens: True}
    assert removable('ana') == {anas: True, bens: True}
    assert removable('zoe') == {anas: False, bens: False}
    remove = lambda name, rid: client.delete(f'/api/sequences/reads/{rid}', headers=who(name)).status_code
    assert (remove('ben', anas), remove('zoe', bens), remove('tom', bens)) == (403, 403, 403)
    assert remove('ben', bens) == 200
    assert remove('lead', anas) == 200


def test_my_sequences_says_whose_each_sequence_is(chair, client):
    _make(client, 'pAna')
    _make(client, 'pBen', owner='ben')
    _make(client, 'pZoe', owner='zoe')
    rows = {s['name']: s for s in client.get('/api/sequences', headers=who('ana')).get_json()['sequences']}
    assert {n: (r['owner'], r['mine'], r['my_lab']) for n, r in rows.items()} == {
        'pAna': ('ana', True, True), 'pBen': ('ben', False, True), 'pZoe': ('zoe', False, False)}


def test_an_administrator_gets_nothing_for_being_one(chair, client):
    """boss (in no lab) sees only their own; chief (a member of Jones Lab) what Jones Lab sees."""
    gard = _make(client, 'pGard')                       # Gardiner Lab, chair group c1
    jones = _make(client, 'pJones', owner='tom')        # Jones Lab, in no chair group
    own = _make(client, 'pBoss', owner='boss')
    listed = lambda name: {s['name'] for s in client.get('/api/sequences', headers=who(name)).get_json()['sequences']}
    assert listed('boss') == {'pBoss'}
    assert listed('chief') == {'pJones'}
    status = lambda name, pid: client.get(f'/api/sequences/{pid}', headers=who(name)).status_code
    assert (status('boss', gard['id']), status('boss', jones['id']), status('boss', own['id'])) == (403, 403, 200)
    assert (status('chief', gard['id']), status('chief', jones['id']), status('chief', own['id'])) == (403, 200, 403)
    # A member of Jones Lab, not its lead: chief looks at Tom's plasmid but does not change or delete it.
    seen = client.get(f"/api/sequences/{jones['id']}", headers=who('chief')).get_json()['sequence']
    assert seen['can_change'] is False
    assert client.patch(f"/api/sequences/{jones['id']}", headers=who('chief'),
                        json={'golden_gate': True, 'sync': False}).status_code == 403
    for name in ADMINS:
        for pid in (gard['id'], jones['id']):
            assert client.delete(f'/api/sequences/{pid}', headers=who(name)).status_code == 403
        assert client.get(f"/api/sequences/{gard['id']}/export/genbank", headers=who(name)).status_code == 403
        assert client.get(f"/api/sequences/{gard['id']}/reads", headers=who(name)).status_code == 403
    assert client.delete(f"/api/sequences/{own['id']}", headers=who('boss')).status_code == 200
    assert listed('ana') >= {'pGard'} and listed('tom') == {'pJones'}


def test_an_administrator_who_leads_a_lab_has_a_leads_rights_there_only(chair, client, tmp_dbs):
    conn = sqlite3.connect(f"{tmp_dbs['dir']}/suite.db")
    conn.execute("UPDATE lab_members SET role = 'lab_lead', lab_admin = 1 WHERE username = 'chief'")
    conn.commit()
    conn.close()
    jones = _make(client, 'pJones', owner='tom')
    gard = _make(client, 'pGard')
    seen = client.get(f"/api/sequences/{jones['id']}", headers=who('chief')).get_json()['sequence']
    assert seen['can_change'] is True
    assert client.get(f"/api/sequences/{gard['id']}", headers=who('chief')).status_code == 403
    assert client.delete(f"/api/sequences/{gard['id']}", headers=who('chief')).status_code == 403
    assert client.delete(f"/api/sequences/{jones['id']}", headers=who('chief')).status_code == 200
