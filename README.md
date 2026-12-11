# Sequence Editor

A Docker-containerised web application for editing, annotating and analysing plasmid
sequences, and for aligning sequencing reads against them. It is the general-purpose
companion to the [MoClo Library Tool](https://github.com/Gardiner-Lab/moclo-library-tool):
use the MoClo tool for a Golden Gate parts library and modular assembly planning, and this
editor for everything else — classical cloning, sequence manipulation by hand, Gibson
assembly, Gateway reactions, primer design and sequencing verification.

The feature set is modelled on **ApE (A Plasmid Editor)** by M. Wayne Davis and
re-implemented independently; see [Attribution](#attribution).

## Features

### Sequence editing
- Open **GenBank, FASTA, EMBL, SnapGene (.dna), ApE (.ape), ABI (.ab1)** and raw sequence files,
  and save as **GenBank or SnapGene (.dna)** (or FASTA, JSON), with feature colours either way
- Wrapped sequence view with complement strand, any of the six reading frames, feature
  bars and restriction cut marks
- **Type directly into the sequence**: click to place a cursor and type A/C/G/T, or use
  Backspace and Delete; arrow keys, Home/End and shift-select behave as in a text editor
- Undo and redo (Ctrl+Z / Ctrl+Shift+Z) across every editing operation
- Click and drag selection; cut, copy (plain, reverse complement or translated), paste and delete
- Reverse complement, circular ⇄ linear, move the origin of a circular plasmid
- Circular and linear plasmid maps as SVG, with features and cut sites
- Feature editing with colours, strand and types; features that cross the origin are handled
  throughout, and move correctly when the sequence is edited
- Translations of a selection on either strand, kept apart from the features, with each amino
  acid shown under its codon. GenBank export writes them as `CDS` features with `/translation`
  (marked by a `/note`, so importing the file brings them back as translations)
- A whole reading frame can also be shown translated (Reading frame, under Show)
- Save as: a copy in the lab library under a new name, or a downloaded file
- Export GenBank, FASTA or JSON, singly or as a zip

### Analysis
- Restriction site finding over REBASE enzyme sets (default, Golden Gate Type IIS,
  commercially available, or all ~1000 enzymes), including sites that span the origin
- Digests with sticky-end tracking, and a **virtual gel** against standard ladders, or ladders made
  in your chair group (Ladders…), with reference bands marked
- **Into the Lab Notebook** (in the suite): maps, virtual gels, cloning products, PCRs, designed
  primers and sequencing reads go into a day's page, picture and details, with 📓 Add to notebook
- **Diagnostic digest finder**: enzyme combinations that give readable, distinguishable band patterns
- **Silent restriction sites**: introduce a site into a reading frame without changing the protein
- ORF finder on both strands, translation, reverse translation, protein mass
- Find DNA by IUPAC pattern on both strands, or a peptide in all six frames
- Auto-annotation from a feature library (ApE library files import and export unchanged)
- Oligo properties (nearest-neighbour Tm, GC), primer binding sites, **PCR simulation** with
  5′ tails, and primer design for a selected region, with each pair's **hairpins and dimers drawn**
  (primer3): a hairpin folded whole, a dimer as a close-up, each with its Tm and ΔG
- **BLAST** at NCBI: the selection, or the whole sequence when nothing is selected, opens in
  NCBI's nucleotide BLAST form in a new tab

### Cloning simulation
- **Golden Gate** one-pot assembly with a per-part log explaining any part that is not used
- Every product **drawn as it is made**: the parts start apart, slide together and bend into a ring,
  with each junction close up — a Gibson overlap and its Tm, or a ligation's sticky end and its nicks
- **Gibson / overlap assembly**, flipping fragments automatically and reporting junction Tm
- **Restriction + ligation** of a vector and insert, giving both insert orientations
- **Site-specific recombination**: Gateway BP/LR, Cre-lox and FLP-FRT style double crossovers,
  with the crossover drawn: the two shared cores, and the strands changing partners at each
- Golden Gate assembly is planned in the MoClo Library Tool, which has the parts library and
  overhang compatibility checking; the Cloning page links straight there

### Sequencing
- Attach `.ab1` chromatograms or FASTA reads to a saved sequence
- Alignment to both strands, including reads that cross the origin, with quality trimming
- Mismatches, insertions and deletions listed in reference coordinates
- Chromatogram viewer with base calls and Phred quality
- Coverage of the selected read, shown one read at a time rather than merged, so you can
  see how far each read actually reached; a read crossing the origin is drawn as two pieces
- Re-alignment of every read after the reference is edited

### Sequencing verification
- The reference plasmid is **searched, not scrolled**: results rank by relevance to what you
  type and then by date added, newest first, which stays usable at hundreds of plasmids
- Every read stays attached to the plasmid it was aligned to, with its **clone number**,
  so you can see whether a plasmid was sequenced before and what was found
- Judge each alignment **sufficient** or **not sufficient**; the judgement, who made it and
  any note are kept with the read and survive re-alignment
- A sufficient alignment marks the plasmid **✓ confirmed and sequenced**, prompting for the
  **glycerol stock number** it will be kept as. Only a plasmid with an alignment judged
  sufficient can be confirmed, and it stops being confirmed if that judgement is changed,
  cleared or its read removed
- Alignments are **open to everyone signed in**, private plasmids included; only the owner
  (or their lab lead) adds reads to a private plasmid, judges alignments and confirms
- The sequence library shows the green check, the read count and how many alignments passed,
  linking straight to the alignments for that plasmid
- For a plasmid linked to MoClo, confirmation is written into the MoClo record's own
  `sequenced` field, and cleared from it again when the confirmation is withdrawn

### Shared with the MoClo Library Tool
- Browse the MoClo tool's **parts, backbones and assembled plasmids** and open them here
- Tick **“Golden Gate ready”** on a plasmid to check whether a single Type IIS enzyme
  releases one clean insert with two 4 bp fusion sites
- If it does, add it straight to the **shared MoClo parts library**, stored the way the MoClo
  tool expects (both fusion sites included), so it is usable in assemblies there immediately
- If it does not, the reason is reported per enzyme

## Technology

- **Backend**: Python 3.12, Flask, SQLite, bcrypt
- **Sequence analysis**: Biopython (REBASE enzymes, file parsing, alignment, Tm)
- **Frontend**: vanilla JavaScript and inline SVG, no build step
- **Containerisation**: Docker, Docker Compose

## Getting started

### Production, alongside the MoClo tool

The editor shares the MoClo tool's data volume so both see the same parts database.

```bash
SECRET_KEY=$(openssl rand -hex 32) \
  MOCLO_BASE_URL=https://moclo.example.org \
  docker compose -f docker-compose.prod.yml up -d
```

The editor is then on port **5001** (the MoClo tool stays on 5000).

`docker-compose.prod.yml` expects the MoClo volume to be named `moclo-data`. Check with
`docker volume ls`; if it differs, pass the real name:

```bash
MOCLO_VOLUME=moclolibrarytool_moclo-data SECRET_KEY=... docker compose -f docker-compose.prod.yml up -d
```

### Production, standalone

Without the shared library — the MoClo browsing and contribution features hide themselves:

```bash
SECRET_KEY=$(openssl rand -hex 32) docker compose -f docker-compose.standalone.yml up -d
```

### Accounts

When the MoClo database is mounted (`MOCLO_DATABASE_PATH`), accounts are **shared with the
MoClo Library Tool**: an account created in either tool works in both, with the same username
and password, and administrator status comes from MoClo. Accounts made here before sharing
was set up are copied across automatically, and accounts in an existing MoClo instance
become users here when the editor starts. See
[docs/SHARED_DATABASE.md](docs/SHARED_DATABASE.md#shared-accounts).

The **first account created becomes the admin**; alternatively set `ADMIN_USERNAME` and
`ADMIN_PASSWORD` to create it automatically on an empty database.

**Each lab has its own registration code.** Everyone after the first account registers by
choosing their lab and giving that lab's code. A lab without a code takes nobody new. In the lab
suite this is the only sign-up page: the MoClo tool's Register page leads here, so the codes guard
every tool. `ALLOW_REGISTRATION=false` closes registration whatever the codes.

There are three roles, set on the **Admin** page (`/admin`):

| Role | Can |
| --- | --- |
| Administrator | Accounts and access only: add, rename and remove labs; set, change and clear each lab's code; give people roles and move them between labs. Being an administrator gives **no** access to anyone else's sequences, reads, primers or ladders: an administrator has their own work, what is shared with them, and in each lab they are a member of, the rights of their role there. In the lab suite all of this is done on the suite's dashboard. |
| Lab lead | Oversee their own lab: open, change and delete its members' plasmids, including private ones, and confirm their sequencing; change or remove the gel ladders their chair group uses. In the lab suite a lab admin counts as a lab lead here. See their lab's members and its code, to hand out. **Cannot** change codes, labs or roles. |
| Member | Their own work, and whatever others share. They delete the sequences they uploaded, and remove the sequencing reads they uploaded, also on a lab mate's plasmid. |

Administrator status is shared with the MoClo tool, so an administrator here is one there too.
Lab lead is this editor's own role; in the MoClo tool a lab lead is an ordinary account. The
backup console stays with administrators.

### Automatic updates

```bash
SECRET_KEY=$(openssl rand -hex 32) \
  docker compose -f docker-compose.prod.yml -f docker-compose.watchtower.yml up -d
```

To stop them: `docker rm -f plasmid-editor-watchtower`.

### Development

```bash
docker compose up --build          # http://localhost:5001, admin / devpassword
```

Or without Docker:

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
EDITOR_DATABASE_PATH=./data/editor.db \
  ADMIN_USERNAME=admin ADMIN_PASSWORD=devpassword \
  .venv/bin/python -m flask --app app.main run --port 5001 --debug
```

### Tests

```bash
pytest -q                       # 51 backend tests
node tests/js/helpers.test.js   # frontend sequence helpers
```

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | — | **Required in production.** Signs session cookies. |
| `EDITOR_DATABASE_PATH` | `/data/plasmid_editor.db` | The editor's own database. |
| `PARTS_DATABASE_PATH` | `/data/parts.db` | MoClo parts database (shared). Absent ⇒ contribution disabled. |
| `MOCLO_DATABASE_PATH` | `/data/moclo.db` | MoClo main database (shared, read only here). |
| `MOCLO_BASE_URL` | — | Where the MoClo tool is, for links out to it (`/` when it is at the root of the same host). Unset hides those links. |
| `SUITE_HOME_URL` | — | The lab suite's launch page (`/` in the suite), linked as "← Lab tools" in the navigation bar. Unset hides the link. |
| `SUITE_AUTH` | — | `proxy` inside the lab suite: the suite's proxy says who is signed in (an `X-Suite-User` header), and sign-in, registration, labs, codes and roles are all the suite's. Only set it behind the suite's proxy, which strips that header from what browsers send. |
| `SUITE_LOGIN_URL` / `SUITE_LOGOUT_URL` | `/account/login` / `/account/logout` | With `SUITE_AUTH=proxy`, where Log in and Log out go. |
| `SUITE_REGISTER_URL` / `SUITE_DASHBOARD_URL` | `/account/register` / `/account/` | With `SUITE_AUTH=proxy`, where Register goes, and the suite's dashboard, which replaces the Admin link (labs are its Labs tab). |
| `SUITE_DATABASE_PATH` | `/suite/suite.db` | With `SUITE_AUTH=proxy`, the suite's database, read for each person's lab and lab-lead role. |
| `ALLOW_REGISTRATION` | `true` | Set `false` to close self-registration. |
| `REGISTRATION_CODE` | — | The first registration code, for the `DEFAULT_LAB_SOURCE` lab. Change it afterwards on the Admin page, which takes precedence. |
| `REQUIRE_REGISTRATION_CODE` | `true` | Set `false` to let anyone register without a code. |
| `DEFAULT_LAB_SOURCE` | — | Pre-filled lab name for new accounts. |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | `admin` / — | Creates the first admin on an empty database. |
| `PORT` | `5001` | Port inside the container. |

## Architecture

```
dnakit/            Framework-free sequence toolkit (no Flask imports)
  model.py         Sequence documents, features, coordinates
  seqio.py         GenBank / FASTA / EMBL / SnapGene / ABI reading and writing
  snapgene.py      SnapGene .dna writing (Biopython only reads it) and colour-keeping
                   reading; the MoClo Library Tool carries an identical copy
  restriction.py   REBASE enzymes, site finding, digests, gels, silent sites
  translate.py     Genetic code, translation, ORFs
  primers.py       Tm, binding sites, PCR, primer design
  assembly.py      Ligation, Golden Gate, Gibson, recombination
  align.py         Pairwise alignment and sequencing-read mapping
  features.py      Feature libraries (ApE format) and auto-annotation
  goldengate.py    Golden Gate readiness analysis for MoClo contribution

app/               Flask application
  models/          Users, stored sequences, reads, feature library
  services/        Auth, feature library, MoClo shared-database bridge
  api/             REST endpoints
  templates/       Pages
  static/          CSS and JavaScript
```

`dnakit` deliberately has no web-framework dependency, so the MoClo Library Tool can
depend on the same package later rather than keeping its own copies of the restriction,
translation and export routines. Nothing in this repository modifies the MoClo tool.

### The shared database boundary

The MoClo Library Tool owns its schemas. This application only ever:

1. **reads** `parts`, `backbones` and `final_plasmids` so they can be opened here, and
2. **inserts** one row into `parts` when a user contributes a Golden Gate ready plasmid.

It never alters the MoClo schema or updates existing MoClo rows, so either tool can be
updated independently. Columns are discovered at runtime, so a MoClo schema that gains
columns keeps working.

## Attribution

The functionality is modelled on **ApE (A Plasmid Editor)**, the desktop program by
M. Wayne Davis. ApE is closed-source Tcl/Tk, so **no ApE code is used or derived from
here** — the features were re-implemented independently. ApE's conventions are followed
where they aid interoperability: its tab-separated feature-library format is read and
written unchanged, and its `ApEinfo_fwdcolor` / `ApEinfo_revcolor` GenBank qualifiers are
honoured, so files move between the two programs without losing annotations or colours.

If you publish work that used this tool, please cite ApE as the origin of the feature set:

> Davis MW, Jorgensen EM (2022). ApE, A Plasmid Editor: A Freely Available DNA Manipulation
> and Visualization Program. *Frontiers in Bioinformatics* 2:818619.
> doi:[10.3389/fbinf.2022.818619](https://doi.org/10.3389/fbinf.2022.818619)

ApE is available from <https://jorgensen.biology.utah.edu/wayned/ape/>. This project is not
affiliated with or endorsed by its author.

The bisulfite primer designer (`dnakit/bisulfite.py`) is rewritten from
**`design_bisulfite_primers.py`** v1.1, a later version of v1.0 by **Colette L. Picard**
(06/05/2016): the method, its defaults
and the score that ranks pairs are hers, with three fixes described on the Help page. If primers
designed with it go into a paper, please credit her script.

Also used: **Biopython** (Cock PJA et al. 2009, *Bioinformatics* 25:1422–1423) and
**REBASE** (Roberts RJ et al. 2015, *Nucleic Acids Res* 43:D298–D299) for enzyme data.

## Licence

GNU General Public License v3.0, matching the MoClo Library Tool. See [LICENSE](LICENSE), and
[NOTICE](NOTICE) for the credits above and the licences of the libraries the image installs.
