# Changelog

All notable changes to the Sequence Editor (the Plasmid Editor before 0.21.0) are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

## [0.34.0] - 2026-12-13
### Added
- **Keyboard shortcuts to move between the tools**, for a macropad or the keyboard: Ctrl+Shift+1 to
  Ctrl+Shift+9 open the suite's tools in the order of the icons in the top bar, Ctrl+Shift+0 the suite's front
  page (Control+Shift on a Mac). They work while typing too; each icon's tip shows its shortcut.

### Changed
- **Designed primer pairs are cards.** Each pair is one card, with its product, ΔTm and dimer at the top and
  the forward and reverse primers under it, each sequence on one line, so it is clear which primers go together.

### Fixed
- Design primers' windows started one position wide ("Forward starts between 1 and 1"), leaving the designer
  almost nowhere to put a primer. Each window now spans at least the longest primer allowed, and is widened to
  it, with a note, if made narrower.
- The word "null" no longer shows where an optional part is left out, such as when no primer of your own was
  chosen to pair with.

## [0.33.0] - 2026-12-12
### Changed
- **Buttons and marks use the suite's icons.** Close, remove, edit, copy, download, undo and redo,
  previous and next, open in a new tab, and the ticks for sequenced plasmids and judged reads are now
  Trellis Tools glyphs instead of typed symbols. Arrows for strand and reading direction stay as text.

## [0.32.0] - 2026-12-11
### Changed
- **Being an administrator no longer gives access to anyone's work.** The administrator's job is
  accounts and access: making accounts, resetting passwords, putting people in labs (in the lab suite,
  on the suite's dashboard). In the Sequence Editor an administrator is now an ordinary account: their
  own sequences, what is shared with them, and in each lab they are a member of, the rights of their
  role there. An administrator in no lab sees only their own work. Before, an administrator could open,
  change, export and delete every sequence, remove anyone's sequencing reads, see every MoClo part,
  backbone and plasmid, and see the feature-library entries of everyone who had left.
- **Gel ladders are managed by lab admins.** A ladder is changed or removed by whoever made it, or by
  a lab admin (lab lead) of any lab whose people use it; no longer by an administrator.

## [0.31.1] - 2026-12-08

### Changed
- **The primer in Primer from selection can be edited.** Change a base, add a few at the 5′ end or take
  some away, and it is measured as typed and placed where it now binds (the site nearest the selection).
  Edited so its 3′ end no longer matches, it is still measured, said not to bind, and can still be saved
  to Lab Stocks. Changing From, To, the strand or the tail builds it from the selection again.

## [0.31.0] - 2026-12-08

### Changed
- **Tm is OligoCalc's nearest-neighbour Tm by default**, the calculator the lab checks primers
  against: Sugimoto 1996 values, 50 nM primer, 50 mM Na⁺, no magnesium, whole degrees, so a primer
  shows the same Tm here as on oligocalc.eu (ATGGCCCTTTCTGAAGGTATG 52 °C, AGATACGCCAATGCACCAGC 55 °C).
  It is about 10 °C lower than the editor showed before, which counted 1.5 mM Mg²⁺ at 250 nM primer.
  The method can be changed (Change… beside any Tm): Primer-BLAST / primer3, with Mg²⁺ and dNTPs, or
  the editor's previous method, kept so earlier records can be compared; and the conditions with it.
- **Every result says how it was calculated**: the method, the package that did the arithmetic and its
  version (read from the running software), and the conditions. Hairpins and dimers are now measured
  under the same conditions as the Tm; before, primer3 used its own.
- **Design primers works within ranges.** "Forward starts between" and "Reverse ends between" windows
  (the selection's edges to begin with, so nothing changes until one is widened), a GC range, and a 3′
  end of A or T, or G or C, if wanted. The best five pairs are offered, each primer in at most two of
  them so there is a real choice. When nothing fits, it says which rule ruled the candidates out and
  how many each did, rather than answering with nothing.

### Added
- **Pair it with a primer I have**: paste a primer, or choose one from Lab Stocks, and only its partner
  is designed. Where it binds decides whether it is the forward or the reverse; its partner aims at its
  Tm, and the dimer of the two is checked.
- **Primer from selection**: double-click inside a selection for a menu (Add feature, Primer from
  selection, Design primers), or Sequence › Primer from selection. One primer of exactly those bases,
  on either strand, trimmed and tailed in the dialog, with its Tm, GC, 3′ end, hairpin and self-dimer
  (no dimer of two), and anywhere else it binds the sequence. Saved to Lab Stocks, annotated or put in
  the notebook as a pair is.
- **Primer analysis**, a page of its own (`/primer-check`, opened beside the editor): primers pasted in,
  each measured on its own, every two together, and where each binds one of My sequences if chosen.
  `POST /api/tools/primer-check` and `GET /api/tools/tm-methods` behind it.
- **Selecting scrolls**: dragging a selection to the top or bottom of the pane scrolls it, faster nearer
  the edge, and the selection follows.

### Note
`POST /api/tools/design-primers` now answers with `pairs` (best first) instead of one `forward` and
`reverse`. A request with only `start` and `end` still gets primers exactly at its ends. The bisulfite
primer designer keeps its own Tm (the GC formula of Colette Picard's method it follows).

## [0.30.0] - 2026-11-29

### Added
- **A Level 0 part can be contributed from a linear fragment, not only from a plasmid.** A Level 0
  module often arrives as synthesised DNA, a PCR product or annealed oligos; a linear sequence was
  refused outright ("a MoClo part is a circular plasmid") however clean the insert it carried. Two
  sites pointing inwards release the same part either way — the digest only falls out differently,
  a plasmid cut twice giving two pieces and a linear donor three, its arms discarded with the
  recognition sites. The part records the fragment's own length as its size, which is what the
  MoClo reaction calculator works from, because the fragment is what gets pipetted. Sites pointing
  outwards, a single site, or a site inside the part are still refused, now saying which.

### Fixed
- **Editing a plasmid no longer overwrites the part contributed from it with the whole plasmid.**
  A contributed part stays linked to its donor so later edits reach it, but the edit was written
  back wholesale: a 408 bp part became the entire 2,522 bp plasmid, and its fusion sites became the
  plasmid's first and last four bases, which match nothing — so the part silently stopped
  assembling and nothing said so. The insert is now worked out again from the edited donor and that
  is what is written, with the overhangs kept and the donor's new length recorded as the size. A
  part that was imported rather than contributed is still written back as it stands.
- **A part carrying an assembly site is refused, as it is on the MoClo tool's own upload form.**
  Contributions are written straight into the shared parts database, which skipped that check: a
  part with an internal BpiI site went into the library as Level 0 and would have been cut apart
  during Level 2 assembly. Both tools now refuse it with the same wording and position. Level 1 and
  above are exempt, as they are there, since a Level 1 construct is meant to carry the sites Level
  2 assembles with — so a Level 1 or Level 2 construct that is refused needs its MoClo level set
  when it is contributed, which the message says.
- **A MoClo level of 0 is kept.** It was read as "not given" whenever it arrived as the number 0
  rather than the string "0", so the commonest level of all could go missing.
- **The Golden Gate check reads the sequence's own topology.** It digested as though every sequence
  were circular, which only went unnoticed because a linear one was turned away before reaching it.
- **An open but empty sequence is no longer called closed.** The pane said "No sequence open."
  whenever the length was zero, so the document New had just given you said nothing was open and
  never mentioned that you can type into it. The two now read differently, on the map as well.
- **"Next" in the Find panel starts out of reach.** It was clickable from the moment the page
  loaded and, with no search run, did nothing at all and said nothing. It is enabled once a search
  has found something, and the two find inputs now have names a screen reader can read.

### Changed
- **The toolbar shows what you reach for and puts the rest one click away.** Twenty-six controls at
  the same weight read as one wall of words, and it wrapped onto a second row even on a wide
  screen. New, Open and Save stay out in the open; the rest are grouped into File, Edit, Sequence
  and Show menus, and Sequence/Map became a single pair. Ten things along one row now, nothing
  removed. A menu closes when another opens, on Escape, or when you click elsewhere, and a view
  toggle leaves it open so several can be set at once.
- Everything along the toolbar is the same height, so the row lines up: "Open" is a `<label>` and
  had inherited a form label's bottom margin, the undo and redo glyphs were shorter than their
  neighbours, and the Sequence/Map pair carried its own border on top of the buttons inside it.
- **Every keyboard shortcut the editor has is written down.** Eight were bound and only Ctrl+Z was
  documented anywhere; Ctrl+A had no button either, so it could only be guessed at. The help page
  lists all eight, and Paste now names Ctrl+V on itself as the other edit actions do.

## [0.29.1] - 2026-11-21

### Fixed
- **A simulated PCR sent to the Lab Notebook names its primers.** The day's page carried the two
  primer sequences and nothing else, so what had actually been used could only be worked out by
  reading the bases back — the name of the primer picked in the dialog was kept in the box's tooltip
  and went no further. The Primers table now has a **Name** column beside the sequence, and the
  opening line says which primers the PCR was run with. A primer from Lab Stocks is linked to its
  entry there, so the day shows up on the primer in Lab Stocks. A primer typed in by hand is named
  too when it is one of the primers found on the sequence; one that matches nothing is still listed
  by its sequence, as before.

## [0.29.0] - 2026-11-19

### Added
- **Hairpins and dimers, drawn,** under each pair from Design primers (tails included) and Bisulfite
  primers: the strongest hairpin and self-dimer of each primer and the dimer of the two, as primer3 finds
  them. A hairpin is drawn whole, folded: its backbone through every base, the stem a ladder, the loop
  closing it. A dimer is a close-up of its two strands. Paired bases are joined, thicker for G–C; each
  structure carries its Tm and ΔG, and the strongest of the five is flagged. A bisulfite primer is drawn
  converted or unconverted, whichever is the more stable. Worked out on demand
  (`POST /api/tools/primer-structures`), and **Add to notebook** from either tool now puts the drawings in
  as a picture, with a table of their Tm and ΔG.
- **Cloning, seen rather than read.** Every product on the Cloning page now shows **the parts it was made
  of**: they start apart, slide together end to end and, when the product is circular, the strip bends
  round until the two ends meet, with a legend and a Replay; and **Junctions, close up**, each join drawn — a Gibson overlap with the homology shaded, paired
  and its Tm on a scale, or a ligation's sticky end with the two nicks the ligase seals marked. A
  recombination also draws **the crossover itself**: donor over acceptor, the two shared cores marked, and
  the strands changing partners at each. All of it holds still when the browser asks for reduced motion.
- `assembly.ligate` records each join on the product (`junctions`): the sticky end the two fragments
  shared, its kind, the enzymes that cut it, and where it falls in the product.

### Changed
- **The bisulfite options credit the script more precisely:** its defaults and score come from
  `design_bisulfite_primers.py` v1.1, a later version of Colette Picard's v1.0, as Help and `NOTICE` say.

## [0.28.7] - 2026-11-17

### Changed
- **My sequences is one list.** The lab's sequences and the MoClo library (parts, backbones and assembled
  plasmids) are listed together, instead of MoClo in a narrow column beside them. A MoClo record already opened
  here shows once, as the lab's linked copy. The list grows with the page instead of scrolling in a box of its
  own, shows 100 rows at a time, and fits without scrolling sideways.
- **Add a sequence is at the top of the page,** with Open editor beside it.
- **Filters and sorting:** which list (lab, MoClo or both); part type, as in the MoClo tool (promoter, CDS,
  terminator, intron, other or unknown part, expression cassette, backbone, assembled plasmid, or not a MoClo
  part); **Only mine**, and a new **Only my lab**; Golden Gate ready. Sort by newest, name, part type
  (promoter, CDS, terminator...) or length. A **By** column says who added each.

## [0.28.6] - 2026-11-17

### Changed
- **Who deletes a sequence is clear on the Library page.** The delete button shows only on the
  sequences you may delete: those you uploaded, those of the members of a lab you lead or are lab
  admin of, and, for an administrator, all. It used to show on every row and fail for the rest.
- **Sequencing reads are removed by whoever uploaded them,** as well as by the plasmid's owner,
  their lab lead or lab admin and administrators. A lab mate who added reads to someone's plasmid
  can now take their own back out.
- A refused delete says who may do it.

## [0.28.5] - 2026-11-13

### Added
- **A NOTICE file** with the credits and the licences of the libraries the image installs. It
  includes the original header of the script the bisulfite primers are rewritten from,
  `design_bisulfite_primers v1.0 by Colette L. Picard, 06/05/2016`.

### Fixed
- **Bisulfite primers: credit.** The Help page, README and code now say the tool is rewritten from
  v1.1, a later version of Colette L. Picard's v1.0 script, instead of calling v1.1 hers.

## [0.28.4] - 2026-11-12

### Fixed
- **Bisulfite primers: each tip says which converted strand it is about.** With both strands searched, one can
  run out of pairs while the other has some; a tip about the first no longer reads as contradicting the pairs
  shown.

## [0.28.3] - 2026-11-12

### Added
- **Why no bisulfite pair passed.** When none passes, or fewer than asked for, the results say where the
  candidates were lost: for each converted strand, how many each cutoff turned down, from stretches of
  sequence (too many C or G to write as Y or R) to primers (Tm, repeats, hairpins, self-dimers) to pairs
  (product length, Tm difference, dimers), then the genome check with the strongest matches elsewhere. The
  step where the candidates ran out is named, with the option to change; other big losses follow. When
  pairs pass, the same counts are under "How the primers were chosen".

## [0.28.2] - 2026-11-12

### Fixed
- **0.28.1 was not published either:** compiling `primer3-py` for arm64 also needs `make`, to build primer3's
  own programs. The image now installs `build-essential` for that step and removes it after. Otherwise as
  0.28.0, the first release with bisulfite primers.

## [0.28.1] - 2026-11-12

### Fixed
- **0.28.0 was never published:** its image could not be built for arm64, where `primer3-py` has no
  ready-made wheel and must be compiled. The image now installs a C compiler for that step and removes
  it after. Otherwise as 0.28.0.

## [0.28.0] - 2026-11-12

### Added
- **Bisulfite primers**, under Analysis: primer pairs for bisulfite PCR, for DNA methylation, in the
  selection or the whole sequence (up to 10 kb), for either converted strand. Rewritten from Colette L.
  Picard's `design_bisulfite_primers.py`, with its defaults and its score; hairpins and dimers come from
  primer3 (`primer3-py`, a new dependency). Each pair shows its primers with Y and R picked out and the
  product after conversion, and can be saved to Lab Stocks, annotated, or added to the notebook. Three
  fixes to the script: the maximum product length is applied, a reverse primer's hairpin is measured on
  the primer itself, and a pair's dimer on real bases rather than Y and R.
- **Checked against a genome** in the Genome Browser, when the editor is given one (`GENOME_URL`): a
  pair is suggested only when both primers bind the genome at their own site alone (no other match over
  90% of the primer at 90% identity, on any chromosome; both can be set).

## [0.27.0] - 2026-11-11

### Changed
- **The Gateway cloner finds the att sites and measures their core itself.** There is no longer a core length to
  set: both sequences are read for att sites of the same number (attL1 with attR1, attB2 with attP2), the pair is
  compared, and the stretch they actually carry identically becomes the crossover - so it is whatever those two
  vectors really share, not an assumed 15 or 19 bp. A file saved without annotation falls back to the known att1
  and att2 cores, and anything with no att sites still works by looking for a shared stretch of 15 bp or more,
  which covers loxP and FRT. *Set the core length myself* remains, folded away, for anything unusual.
  - With two att sites found, the reaction is read as the Gateway reaction it is and **only those two products
    are offered** - the expression clone and the by-product. Crossovers in backbone the two plasmids merely share
    are no longer listed at all, where before they padded the list and could outrank the real ones.
  - Each product now says where it crossed: *crossed over at att1 (15 bp) and att2 (19 bp)*.

## [0.26.0] - 2026-11-11

### Added
- **Export the Map.** The Map view has an **Export…** button: the map as it is on screen, with the enzymes and
  the selection it is showing, saved as **SVG** (lines rather than pixels, so it stays sharp at any size and can
  still be taken apart in Illustrator or Inkscape) or as **PNG** at 2x for slides or 4x for posters and printing.

## [0.25.0] - 2026-11-11

### Fixed
- **A Gateway LR of two real plasmids found nothing.** Recombination asked for at least 20 bp shared between
  the two sites, on the belief that "att cores are 21-25 bp". That is the length of a whole attB site; an attL
  and its attR share only the att core, which is **15 bp** at att1 and **19 bp** at att2. So every real LR and BP
  pair fell below the threshold and no product was offered. The default is now 15 bp, and real entry clones and
  destination vectors work as they are.
- **A shared backbone outranked the real crossover.** Two plasmids also have backbone in common (a pUC origin, a
  marker), and such a stretch is often longer than an att core, so products that crossed over there were listed
  above the expression clone. Products whose crossovers both fall inside features named as recombination sites
  (att, lox, FRT, in either parent) now come first and carry `at_sites`; the others are listed below and say they
  are not through a labelled site.

### Changed
- **Recombination says what a "core" is.** The page explains that the core is the short stretch of identical DNA
  two partner sites share, where the crossover happens, and that it is much shorter than the site around it
  (attL/attR: 100+ bp each, 15 or 19 bp shared; loxP and FRT: all 34 bp). The two boxes are now *Shortest core*
  and *Longest core*, and each product says where it crossed over and whether both crossovers were in labelled
  sites.

## [0.24.0] - 2026-11-08

### Changed
- **A feature-library entry of someone who left opens to their lab.** When a person is archived on the suite's dashboard, the feature-library entries they kept for themselves are shown to the lab leads and lab admins of their labs, and to administrators. Their plasmids were already their chair group's.

## [0.23.0] - 2026-11-08

### Demo
- **The teaching demo sees only the demo's.** On the MoClo library card, someone in the suite's demo sees the demo's records and the kits MoClo ships with, not another chair group's library shared with it nor a part an administrator added or marked, as in MoClo.

## [0.22.0] - 2026-11-06

### Changed
- **A sequence is its chair group's.** Inside the suite, the labs in a chair group (set by an administrator
  on the dashboard's Labs tab) see each other's sequences and their sequencing, read-only, as they already
  see each other's stocks and seeds. A lab in no chair group keeps its sequences to itself. Changing a
  sequence stays with its owner, their lab leads and administrators; adding sequencing reads, and
  contributing it to MoClo, with the owner's own labs. The library is now headed *Chair group sequence
  library*.
- **The MoClo library card follows the MoClo Library Tool's rule** (its 1.20.0): a part, backbone or
  assembled plasmid is seen by the chair group of whoever added it, by the chair groups that group shares
  its MoClo library with, and by every lab when it is a reference record (the built-in toolkit, or one an
  administrator marks). Opening or importing one from outside that answers 403.

### Removed
- **"Public".** A sequence can no longer be shown to every lab on the server, now that a server may be
  reachable from outside the lab. Sequences ticked public before are seen by their chair group like any
  other; the column stays in the database, unread, and a page that still sends `public` changes nothing.

### Fixed
- Uploading sequencing reads checked only that someone could see the sequence, so anyone who could see a
  public sequence could add reads to it. Only the owner's labs add reads now.

## [0.21.0] - 2026-11-05

### Changed
- **The tool is now called the Sequence Editor.** It holds linear fragments and reads as well as plasmids,
  so the old name was too narrow. What it holds is called a *sequence* throughout the pages, where it was
  called a plasmid. Nothing moves: the address stays `/editor/`, the published image is still
  `plasmid-editor`, and the database and its records are untouched.
- **"plasmid" is kept where it still means a plasmid**: glycerol stocks in Lab Stocks, parts, backbones and
  assembled plasmids in MoClo, lines in the Seed Bank, and links from the Lab Notebook.
- Translations exported to GenBank are now noted as `Sequence Editor translation`. Files saved before this
  release carry `Plasmid Editor translation`, which is still read back as a translation.
- The attribution to **ApE (A Plasmid Editor)** by M. Wayne Davis, which this tool's feature set is
  modelled on, is unchanged: that is the name of someone else's program.

## [0.20.1] - 2026-11-04

### Changed
- **Four of the editor now run at once instead of one**, settable with `WEB_CONCURRENCY` (the suite
  passes `EDITOR_WORKERS` from its `.env`; 1 restores the old behaviour). This is the one tool that
  does real arithmetic in a request - a plasmid against every REBASE enzyme, a read aligned - and a
  single worker served one of those at a time with everyone else queued behind it.

  Measured on the dev stack, 20 people at once with a 60 kb plasmid scanned against all 1,088
  enzymes in the mix: ordinary pages went from **3.9 s to 0.5 s** at the 95th percentile, saving from
  **7.3 s to 1.1 s**, and the suite as a whole from 9 to 27 requests a second. Several workers share
  the database safely because each connection waits out a lock for ten seconds rather than failing.
  Each worker is about 65 MB.

## [0.20.0] - 2026-10-31

### Added
- **A stock number that Lab Stocks never issued now makes a stock** instead of being refused. A tube
  from the lab's list from before the suite - `gGL000179` - becomes a glycerol stock with the next
  number, keeping what was typed as its tube label, which is how the other 172 of that list were
  brought over. The strain and place given in the dialog are used for it.
- **Zero-padding no longer matters.** `GL-G-00178`, as the lab's older lists write it, finds
  `GL-G-0178`; the answer says which number it turned out to be.

## [0.19.2] - 2026-10-31

### Added
- **A stock can be added from the editor tab too**, next to the glycerol stock chips already shown
  there, as **+ stock**. That is where a plasmid is looked at; until now the only way in was the
  sequencing page, so anyone seeing a plasmid's stock had nowhere to add the second one. The dialog
  now lives on the shared Lab Stocks helper and both pages use the one implementation.

## [0.19.1] - 2026-10-31

### Fixed
- **Glycerol stocks are listed on every plasmid, not only a confirmed one.** 0.19.0 put the list and
  **Add a stock** inside the confirmed-only part of the panel, so a plasmid that was never confirmed by
  sequencing here - which is most of them when a lab is moving its records over - had no way to record
  the stocks sitting in its freezer. Which strains a plasmid is kept in does not depend on whether its
  sequence was ever confirmed.

## [0.19.0] - 2026-10-31

### Added
- **A plasmid can have more than one glycerol stock.** It is normally kept in two strains - the one it
  was cloned in and the one it was moved into - but confirming a plasmid names a single number, and
  there was no way to record the second. Verification now lists every glycerol stock Lab Stocks holds
  for the plasmid, with its strain and where the tube is kept, and **Add a stock** adds another: either
  a new one for Lab Stocks to number, or one that already has a number, which is then linked to this
  plasmid so it is listed too.
- Nothing is renumbered or replaced. The number recorded when the plasmid was confirmed stays as it is,
  each stock keeps its own code, and a number Lab Stocks does not have is refused rather than quietly
  written onto the plasmid.

## [0.18.1] - 2026-10-31

### Fixed
- **Dates are written the European way everywhere in the editor.** Three places showed the server's raw
  stamp (`2026-10-31 19:51`) instead of going through `localTime()`, which writes `31-10-2026 19:51` and
  turns the stored UTC into the reader's own time: a plasmid's confirmation, a hand call, and the date
  on a sequence in the library list. A test now keeps raw stamps out.
- The chromatogram's call panel disappeared after calling a base, so the call just made - and the button
  to undo it - were off the screen. Showing the read again had cleared the trace focus; it is now put
  back where it was.

## [0.18.0] - 2026-10-31

### Added
- **Calling a base yourself, from the chromatogram.** A basecaller commits to a letter even where the
  peak is obscured. Click a base in the alignment and the trace panel now shows what the machine called
  and its quality, what the reference has, and buttons for what you read the trace as. The read is
  aligned again at once, so a base called back to the reference stops being a mismatch in the
  differences, the coverage and the clone comparison - and calling a base the basecaller read as the
  reference records a real mutation it missed.
- Nothing is overwritten: the read keeps the instrument's bases, with the hand call laid over them along
  with the machine's letter, its quality, who called it and when. **Undo my call** restores it.
- `POST /api/sequences/reads/<id>/call` makes or withdraws one call.

### Fixed
- **Re-align all no longer gives every read a new id**, which also means hand calls, and anything else
  holding a read by id, survive it. It used to delete and remake each read; it now updates the alignment
  in place, keeping the id, the clone and the verdict.
- The new trace panel briefly rendered the text "null" where a hand call had not been made yet:
  `replaceChildren` stringifies a null child, unlike `el()`.

## [0.17.0] - 2026-10-31

### Added
- **Reads can be put into a clone after they are uploaded.** Tick reads in the map and a bar appears
  above it: type a clone number and **Put in this clone** moves all of them at once, which is what a
  batch back from the sequencing service needs. A single read can also be set from its own **Clone**
  box, which now saves on Enter or on clicking away.
- `POST /api/sequences/<id>/reads/clone` puts one or many reads into a clone, and answers with the
  refreshed clone comparison.

### Fixed
- **Setting a read's clone no longer requires judging it.** The **Clone** box on a read was only saved
  as part of a verdict, so the only way to group reads after uploading them was to press *Alignment is
  sufficient* or *Not sufficient* on each - and *sufficient* confirms the whole plasmid and asks for a
  glycerol stock. Clone and verdict are now separate: changing the clone leaves the verdict, and whoever
  gave it, untouched. (Sending a clone through the verdict endpoint alone would have cleared the verdict,
  so there was no way round it from the API either.)

## [0.16.1] - 2026-10-31

### Added
- The help page explains **how the alignment works**: quality trimming (Mott-style, Q20 over a 10-base
  window), trying both strands, the local affine-gap alignment itself (Biopython's `PairwiseAligner`,
  which uses Gotoh's algorithm) with the exact scores used, how a circular plasmid's origin is handled,
  how a large insertion is recovered from the read's leftover flanks, what makes a read count as mapped,
  and why two identity figures are reported.
- A section on **comparing the reads of a clone**, which 0.16.0 added without documenting.

## [0.16.0] - 2026-10-31

### Added
- **The reads of a clone, compared against each other.** One read cannot tell a real mutation from a
  bad basecall: Sanger reads are ragged at the ends, and a wrong base there looks exactly like a point
  mutation. Two reads covering the same base can tell them apart, so the sequencing page now groups a
  clone's reads and judges each difference by the reads that actually cover it:
  - **Confirmed** - every covering read shows it, and at least two do. The clone's own sequence.
  - **Contradicted** - other covering reads show the reference instead, so one of them misread. Set
    aside unless the reads showing it outnumber those that do not.
  - **Only one read** - nothing else reaches that base. Still counted as a real difference, because
    missing a genuine mutation is the worse mistake, and marked as resting on one read.

  Each clone reports how much of the plasmid its reads reached, and reads as clean where every base
  they cover matches. Clicking a difference opens a read that shows it, at that base.
- Every difference now carries the quality of the read bases behind it (the worst of them, for a run),
  so a disagreement between reads can be weighed against how confident each was. Reads uploaded before
  this gain it on **Re-align all**.
- `GET /api/sequences/<id>/clones` returns the same comparison for a plasmid.

### Fixed
- `tests/test_dnakit.py` seeded the global random module, so its alignment-edge assertions depended on
  whatever else in the suite had drawn from it first - a multipart upload does, through Werkzeug's form
  encoder. It now uses its own generator and is independent of test order.

## [0.15.1] - 2026-10-31

### Fixed
- Typing in the enzyme filter made every count read as 6. Redrawing the table for the filter passed no
  counts, which was harmless while every site was sent, but 0.15.0 sends only a sample of the sites when
  there are very many — so the table had nothing to count. It now keeps the counts the server sent, and the
  non-cutters with them, which the filter had also been dropping.

## [0.15.0] - 2026-10-31

### Fixed
- Choosing a large enzyme set (**All REBASE**) hung the browser, and on a long sequence killed the tab
  outright. Three things were wrong, each fixed:
  - Every block of the sequence looked at every site, so the work grew with blocks × sites.
  - A mark was drawn for each of them: 30 kb against all of REBASE is over 120,000 sites and a quarter of a
    million marks, far more than a browser can paint and useless to read. Past 2,000 sites the sequence and
    the map are left clear, and the panel says why; the enzyme table still counts every one.
  - The whole list of sites travelled from the server — 55 MB for a 150 kb sequence. Past `max_sites` only a
    few examples of each enzyme are sent, with the real totals alongside, so the table is unchanged.
  - Grouping the sites by enzyme rebuilt its list for every site, which alone took half a minute.
  On a 150 kb sequence against all of REBASE this is 76 seconds and a 55 MB download to under 4 seconds and
  0.6 MB; 60 kb never finished at all before. Smaller enzyme sets behave exactly as they did.

## [0.14.0] - 2026-10-31

### Added
- Every page's top bar now links to **all** the suite's tools, not a few: a row of them beside the tool's own
  name, the one you are on marked, names shown where there is room and icons alone when it is narrow. The list
  is the suite's own (`/tools.json`), so a tool added there appears here too; on its own, outside the suite,
  nothing is added.
- The bar is in two rows: the suite's on top — its tools, the dashboard, help, about and who is signed in —
  and this tool's own pages on the row under it, as the MoClo tool and Lab Stocks already read. A page with no
  pages of its own keeps a single row.

## [0.13.0] - 2026-10-30
- The pages no longer assume whose lab is running the suite: "the Gardiner Lab" and "the lab's own server"
  are now "your lab" and "your own server", so they read correctly wherever it is deployed.

### Fixed
- Searching a sequence that reads on the **reverse strand** found it, but marked it on the forward strand
  only: the complement was drawn as plain text, so the strand the match actually reads on was never
  highlighted. A hit is now marked on the strand it reads on, underlined so it is plain even where the
  selection covers both rows, and the complement carries the selection too. With the complement hidden, a
  reverse hit is still marked on the sequence rather than not at all.

## [0.12.0] - 2026-10-30

### Added
- A **Help** page, *How to use the Plasmid Editor*: getting a sequence in, editing, features and annotation,
  enzymes and digests, the cloning simulations, Gateway and Cre-lox, primers and PCR, sequencing reads,
  confirming a clone, and putting mistakes right. Linked from the top bar and the editor's hint line.
- **About** says what the editor does, how it fits with the other tools and who sees what, keeping the ApE
  attribution and citations.

### Fixed
- Recombination (Gateway LR, Cre-lox, FLP-FRT) read a circular donor as if it were linear, so when the
  entry clone's file happened to start between its two att sites the piece carried over was the one past the
  origin: the product came back with the entry backbone and ccdB instead of the gene, and no warning. A
  circular donor is now read round its origin, so the product is the same wherever the file starts. BP, whose
  donor is usually a linear attB product, was not affected.
- Both pieces between the two cores are now reported, as a double crossover gives: in an LR, the expression
  clone (listed first) and the by-product. Each says how many bases came from the donor and from the acceptor.
- A product keeps the features of both parents: what the donor put in, and the backbone the acceptor kept.
  Only the donor's were carried over before, so an expression clone lost its vector's marker and origin.
- The smallest core counted as a crossover is 20 bp by default, not 13: att cores are 21-25 bp and loxP and
  FRT are 34 bp, while a 13 bp match turns up by chance in a plasmid and produced extra, wrong products.

## [0.11.0] - 2026-10-30

### Changed
- Dates are written day-first, as in Europe: 30-10-2026, and 30-10-2026 16:40 on the 24-hour clock: in a
  plasmid's history, sequencing reads, references and the list of accounts.

## [0.10.0] - 2026-10-24

### Added
- **Family tree ↗** beside a saved plasmid's badges, with SEEDS_URL set (/seeds in the suite): in the Seed Bank,
  the lines made with it, their seeds and plants, and the notebook pages about each.

## [0.9.0] - 2026-10-23

### Changed
- **Trellis Tools' look**: the header every module shares (Trellis Tools, then this module's icon and name,
  its tabs, the person and Log out), and the suite's palette - green for what you do, brown for structure,
  on warm paper-white - from static/trellis/trellis.css, copied in from the suite (design/sync.sh). Colours that mean
  something - bases, alignments, codons, cut sites, search hits - are as they were.
- Trellis Tools' small icons instead of emoji: the toolbar (New, Open, Save, History, Notebook, Add feature,
  Translate), stocks, deleting, and adding to the notebook or the MoClo library.

## [0.8.1] - 2026-10-23

### Changed
- The suite it runs in is called Trellis Tools, as its footer now say.

## [0.8.0] - 2026-10-23

### Added
- **More of what the editor makes goes into the Lab Notebook.** 📓 Add to notebook - asking which
  day, today unless another is chosen - is on:
  - the editor's toolbar (📓 Notebook): the open sequence's map, as drawn here, and its features;
  - a cloning product: its map, how it was made (the parts in order, and the junctions);
  - a simulated PCR: the primers, the products (to tick off on the gel), and the template's map with
    the products on it;
  - a designed primer pair: sequences with their tails, length, Tm and GC, to tick off as ordered;
  - a sequencing read: what it says about the plasmid, its verdict, the chromatogram as shown (around
    the base chosen), and its differences, to tick off as checked on the trace.
  The virtual gel's goes the same way.
- **Ladders of your own for the virtual gel.** Ladders…, beside the ladder in the digest dialog, makes
  a ladder from its band sizes (typed as "10000, 6000, 3 kb*, …"; a * marks a brighter reference
  band), with a preview as you type. Everyone in your chair group - the labs that work together, your
  own among them - then finds it among the ladders, beside the standard ones; only whoever made it (or
  an administrator) changes or removes it. Reference bands show brighter on the gel and its picture.

## [0.7.0] - 2026-10-23

### Added
- **A virtual digest goes into the Lab Notebook.** In the suite, 📓 Add to notebook, under the virtual
  gel, puts the gel and its fragments into a day's page of your Lab Notebook - today's, or another
  day chosen - starting the day if needed: the gel as a picture with its wells numbered and named
  (the ladder first, then each lane, with the bands expected), and a table of every lane's
  fragments, largest first, with a column to tick off the bands seen on the real gel. The plasmids
  are linked, so the day shows on them in the notebook. NOTEBOOK_URL says where the notebook is.

## [0.6.2] - 2026-10-23

### Added
- **The sequence a read has that the reference doesn't.** Under a read's extent, each stretch of it
  that did not align - before the aligned part, between its pieces, or after it - is listed with
  where it lies, which read bases it is, and its bases, as the plasmid would read them
  (reverse-complemented for a reverse read). Each can be copied, copied as FASTA, or searched with
  NCBI BLAST; one at either end of the alignment can be inserted into the reference where the read
  leaves it, kept in the plasmid's history like any correction, after which the reads are aligned
  again. A read that did not align at all shows its whole sequence, to BLAST. The ends trimmed for
  low quality are listed too, folded away, and clicking a stretch on the read extent goes to it.

## [0.6.1] - 2026-10-22

### Fixed
- Opening another read and picking one of its differences before its chromatogram had loaded drew
  that difference on the previous read's chromatogram until the right one arrived. The previous
  read's trace is now put away as soon as another read is opened.

## [0.6.0] - 2026-10-22

### Changed
- **Sequencing alignments are easier to read.** Every read is drawn on one map of the plasmid,
  under its features: where it landed, which way it reads, and a mark at each difference (red
  mismatch, violet insertion, orange deletion; hollow when the read's call there is low quality).
  Below the reads, what they cover together, the stretches none of them covers, and the features
  no read covers completely. Clicking a read, or one of its marks, opens its alignment. This
  replaces the list of reads and the coverage bar.
- A read's alignment opens with what it says in a sentence ("Matches the reference exactly from
  201–1,016", or how many differences of which kind), and each difference names the feature it is
  in and the read's quality there. Differences on low-quality bases are flagged as likely
  sequencing errors to check on the trace.
- In the alignment, the reference and read rows are labelled with where each line starts in both,
  and a strip between them is green where they agree and coloured where they don't, in place of
  the column of `|`s. "Only lines with differences" folds away the lines that match.
- The chromatogram follows the alignment: choosing a difference, or clicking any base, scrolls
  the trace to that base and outlines it. Every difference is marked on the trace, and the ends
  trimmed for low quality are shaded.
- A read that is mostly not the reference says so first: "Most of this read is not in the
  reference: 803 of its 1,100 bp", whether it runs past the ends of a linear reference (expected
  when the reference is only an insert or a PCR product), and only then its differences where it
  does align. On the map, the parts of a read that did not align reach out from either end of it,
  hatched red, so such a read no longer passes for a neat fit.

### Fixed
- A read's identity ignored the bases it has extra or lacks, so a read with a 60 bp insertion was
  reported as "100% identity". Identity now counts every inserted or deleted base against the read
  ("91.9% identity, 100% where the bases pair up, 60 bp inserted or deleted"). Whether a read maps
  still rests on the bases that pair up, so a read with a large insertion is still found. Reads
  aligned before this keep the old figure until **Re-align all**.

## [0.5.5] - 2026-10-22

### Added
- A read's alignment shows its own "Read extent": the read's full length, left to right as it was
  sequenced, with what was trimmed for low quality, what aligned, and - unlike the reference-coordinate
  coverage bar - which stretches simply weren't found in the reference anywhere, a sign of a large
  insertion or a reference that's wrong there.

### Fixed
- A sequencing read with a large, unexpected insertion only showed the flank either side of it that
  aligned better, with the other flank and the insertion itself silently dropped. Both flanks are now
  found and stitched together, with the insertion held in the alignment as read bases the reference
  does not have, so you can see where it does and does not match. A run of inserted or deleted bases
  is one difference, with its length, not one listed per base.

## [0.5.4] - 2026-10-20

### Added
- Digests are kept as lanes of the virtual gel, beside the next one, for each open tab until it is
  closed, so banding patterns of several plasmids (or enzymes) can be compared side by side. A lane
  can be taken off the gel.

### Fixed
- The virtual gel's ladder sizes (and the lane names under the lanes) were cut off at the picture's
  edges; the gel now leaves room for them.

## [0.5.3] - 2026-10-19

### Changed
- **Designed primers take their Lab Stocks codes.** Saving a designed pair to the primer stock
  renames their annotated binding sites to the codes Lab Stocks gives them (`GL-O-0042`, with the
  primer's name in a note); binding sites annotated after saving get the codes straight away.
- **Simulate PCR lists the primers on the sequence**: its annotated primer binding sites, and the
  lab's primers in Lab Stocks that bind it (with their tails). A click puts one in the forward or
  reverse box, by the strand it binds.

## [0.5.2] - 2026-10-19

### Fixed
- A circular map with many stacked features or long labels grows to take them in, rather than
  cutting them off at the edge (the MoClo Library Tool draws its maps the same way).
- The v0.5.1 tag was made by mistake before the version number was raised; 0.5.2 is the same code
  with the right number.

## [0.5.0] - 2026-10-19

### Added
- **Enzymes cutting at most N times**: in the Enzymes panel, "Cutting at most [1] time(s)" (formerly
  "Unique cutters only") shows only the enzymes that cut the sequence that many times or fewer, in the
  list, the sequence view and the map. Typing a number turns it on. The sites API takes `max_cuts`.

### Changed
- **A plasmid is always seen by its owner's labs** (everyone in them), and by nobody else, until its
  owner ticks **Public**, in the editor under Golden Gate ready, which lets every lab see it. Public is
  off for new plasmids and for every plasmid made before (the older "shared" setting is no longer
  read). Its sequencing is seen by whoever sees it; the library marks public plasmids.
- Inside the suite, someone can be in several labs: they see all of them, and a lab lead oversees
  the members of the labs they lead. Changing a plasmid stays with its owner, their lab leads and
  administrators.

## [0.4.3] - 2026-10-16

### Changed
- **The plasmids open in the editor come first** in the Sequencing page's reference list, the active
  one at the top, marked "open in the editor"; the rest follow as before.

## [0.4.2] - 2026-10-16

### Fixed
- **Copy buttons work over plain http.** Browsers allow the clipboard API only on secure pages
  (https, or localhost); elsewhere Copy (sequences, selections, cloning products, lab codes) now copies with the copy command instead, and says so
  when even that is blocked.

## [0.4.1] - 2026-10-16

### Fixed
- **Save to primer stock** failed with "Failed to execute 'appendChild' on 'Node'" after the primers
  were saved, so the button came back and a second click saved them again. The message naming the
  new primers now shows.

## [0.4.0] - 2026-10-16

### Added
- **Lab Stocks**, the suite's glycerol stocks and primers, when the editor runs in the suite
  (`STOCKS_URL`, `/stocks` there; unset, all of this is hidden).
  - Confirming a plasmid by sequencing can make its glycerol stock in Lab Stocks, with the lab's
    next number (GL-G-0042), the clone, the strain and where it is kept. A number from before can
    still be typed.
  - A plasmid's glycerol stocks show beside its tags, each a link to it in Lab Stocks.
  - **Save to primer stock** in Design primers adds the pair to the lab's primers, numbered there.
  - **Lab primers** lists the lab's primers that bind the sequence (the last 15 nt matching exactly,
    on either strand), selects where each binds, and adds it as a primer_bind feature.

## [0.3.5] - 2026-10-15

### Added
- **The sequenced tag opens the plasmid's sequencing.** In the editor's header,
  "✓ Sequenced", and a new "Not sequenced" tag for plasmids not confirmed yet,
  open the plasmid on the Sequencing page, ready to add or judge reads.
  - A plasmid never saved has to be saved first.
  - With unsaved changes, you choose to save them first or open the saved version.
  - The same tags in My sequences open the same page.

## [0.3.4] - 2026-10-15

### Added
- **Correct a plasmid to its sequencing read.** Beside an alignment's
  differences, "Correct this one" changes the plasmid at the difference shown
  to what the read has, and "Correct all to this read" does so at every
  difference. Both list the changes and ask first. Bases change as they would
  typed in the editor, so features and translations move, stretch or shrink
  with them and keep marking the same parts; the reads are then aligned again,
  keeping their verdicts, and a plasmid linked to MoClo is updated there too.
  Only those who may change the plasmid see the buttons. A correction is saved
  at once, and kept in the history as a correction to that read.
- **History and rollback.** Every change to a sequence's content (created,
  imported, saved, corrected to a read, pulled from MoClo, rolled back) is kept
  as a version, with who made it, when and what changed. History, in the
  editor's toolbar and on the Sequencing page, lists them; whoever may change
  the sequence can roll back to any version, which is kept as a version too,
  so a rollback can be undone. Reads are aligned again after a rollback, and
  MoClo is updated. Sequences saved before this release keep their current
  content as their first version at their next change.

### Changed
- **A save over a newer version is held back.** The editor says which
  version it opened; if someone saved meanwhile (or corrected the plasmid to a
  read), Save asks whether to save over it or open the saved version, rather
  than overwriting it unseen. Ctrl+Z brings back your edits after opening the
  saved version.

## [0.3.3] - 2026-10-15

### Added
- **Go to the problems in a sequencing alignment.** Each difference listed
  above an alignment is a button that scrolls the alignment to it and outlines
  it; Previous and Next step through them ("Difference 3 of 12"); and every
  difference is coloured in the alignment (mismatch, insertion, deletion), where
  clicking one selects it.

### Changed
- **A sufficient alignment needs a glycerol stock.** Judging a sequencing read
  sufficient confirms the plasmid, so the verdict now asks for the glycerol
  stock the clone is kept as first, and records the verdict, the stock and the
  confirmation together. The API refuses a sufficient verdict without
  `glycerol_stock`, and nothing changes. Before, the verdict was saved first and
  the stock asked for afterwards, so cancelling left a sufficient read on an
  unconfirmed plasmid with no stock.

## [0.3.2] - 2026-10-14

### Added
- Select amino acids on a translation's row: click one, drag across several, or
  double-click (or click the translation in its panel) for all of it. Copy AA
  and Ctrl+C then copy exactly those amino acids, read on the translation's own
  strand; a plain selection of bases still copies bases.

### Fixed
- Find selected the match it moved to, but the selection was hidden under the
  match colour; the selected match now shows as selected, ready to copy, cut or
  annotate like a clicked feature.
- The Enzymes panel's Choose… button ran off the edge of the panel. The set or
  list picker and Choose… now share a row of their own under the panel's title,
  the picker taking whatever room the button leaves.

## [0.3.1] - 2026-10-14

### Added
- **Open sequences are kept until you sign out.** Every sequence open in the
  editor, unsaved edits included, and which one you were working on, come back
  after a reload, a visit to another tool or closing the browser tab. They are
  kept on the server for that sign-in (new `workspaces` table); signing out, or
  signing in again, starts with nothing open. Inside the suite they follow the
  suite's sign-in (`X-Suite-Session`).
- The Open panel works as tabs: click one to switch, × to close it (asking
  first if it has unsaved changes), and a dot marks unsaved changes per tab.

### Changed
- The side panels (Open, Find, Analysis, Features, Translations, Enzymes) stay
  in view under the toolbar while the sequence scrolls; a column taller than
  the window scrolls on its own.

## [0.3.0] - 2026-10-14

### Added
- `SUITE_AUTH=proxy`: inside the Gardiner Lab tool suite, signing in to the suite
  signs in here, and signing out of it signs out here. The suite's proxy names the
  signed-in user in an `X-Suite-User` header; the editor follows it on every
  request, and Log in and Log out go to the suite's pages (`SUITE_LOGIN_URL`,
  `SUITE_LOGOUT_URL`). `POST /api/auth/login` is closed in this mode. Off
  unless set.
  - Registration, labs, their codes and roles are the suite's too: the
    registration page and the Admin page send people to the suite's
    (`SUITE_REGISTER_URL`, and the Labs tab of `SUITE_DASHBOARD_URL`), and
    their APIs are closed. The navigation's Admin link becomes Dashboard, for
    everyone.
  - Each person's lab and lab-lead role are read from the suite's database
    (`SUITE_DATABASE_PATH`), so a change there shows here at once.
  - Administrator status given or taken away in the MoClo tool shows here at
    the next request, rather than at the next sign-in.
  - Being sent to sign in again comes back to the page you were on.

- **Translations.** Select bases and choose 🧬 Translate to add a translation of
  them, on either strand. Each amino acid appears under the codon that encodes
  it, on a band per codon (stop codons in red); click one to select its codon,
  double-click to select the whole translation. Translations are kept apart
  from features, in their own panel, where each can be renamed, its protein
  copied, or removed. They are saved with the plasmid (a new `translations`
  column) and follow edits, reverse complementing and a new origin. GenBank
  export writes each as a `CDS` feature with its protein in `/translation` and
  a `/note` saying it is a Plasmid Editor translation, so other programs show
  an ordinary CDS and importing the file here brings back the translation.
- The toolbar's whole-frame translation toggle is now called Reading frame, so
  it is not confused with the new Translate button.
- **SnapGene export.** Save as and the library can download a SnapGene `.dna`
  file, with the same features, colours and translations as the GenBank export;
  SnapGene shows a CDS's protein under it. Opening a `.dna` file now keeps its
  feature colours too (`dnakit/snapgene.py`).

- **Your own enzyme lists.** Choose… beside the Enzymes panel's list opens every
  REBASE enzyme, searchable by name or site and filterable to those sold
  commercially. Tick the ones to show and either show them at once or save them
  as a named list. Your lists are saved to your account, appear under "My lists"
  in the panel and in the silent-site tool, and can be changed, renamed or
  removed; the list you last showed is remembered on your account too.

### Fixed
- The Enzymes panel could show the sites of a previously chosen set when two
  searches overlapped (opening a sequence, then switching sets at once); only
  the latest search's answer is shown now.

### Changed
- The sequence view fills its pane: lines hold as many bases as fit, in tens
  (they were always 60), and re-flow when the window is resized, keeping the
  same part of the sequence at the top of the view.
- A read's alignment on the Sequencing page shows the reference's features
  above it, stacked where they overlap and with their strand, so you can see
  which features the read covers and where a difference falls. Line numbers on
  a read that runs through the origin of a circular plasmid start again at 1.
  Like the sequence view, the alignment fills its box and re-flows when it is
  resized.

## [0.2.1] - 2026-10-12

### Fixed
- Every download (from My sequences, and Save as) failed with "Cannot access 'url'
  before initialization": the download helper's own variable shadowed the URL
  helper it called. A frontend test now covers it.

## [0.2.0] - 2026-10-12

### Added
- **Labs, each with its own registration code.** Joining means choosing your lab and giving
  that lab's code; a lab without a code takes nobody new (the first account of an empty
  installation excepted). Codes are unique, so one only ever opens its own lab.
  `REGISTRATION_CODE` sets the first code, and `REQUIRE_REGISTRATION_CODE=false` turns codes off.
- **An Admin page and a lab lead role.** Administrators add, rename and remove labs, set and
  change each lab's code, and give people roles. A lab lead acts as an administrator for their
  own lab's members and plasmids and can see their lab's code, but cannot change codes, labs
  or roles.
- A **BLAST** button in the Analysis panel opens NCBI nucleotide BLAST in a new tab with
  the highlighted sequence as the query, or the whole sequence when nothing is highlighted.
- A "← Lab tools" link in the navigation bar back to the suite's launch page, shown
  when `SUITE_HOME_URL` is set (the suite sets it to `/`).
- **Sequencing alignments are open to everyone signed in**, private plasmids included,
  so anyone in the lab can check a construct's reads, alignments and traces on the
  Sequencing page. Uploading reads, judging alignments and confirming stay with the
  plasmid's owner (and admins), and their controls are hidden for viewers. The
  plasmid itself stays private everywhere else.
- **Shared accounts with the MoClo Library Tool.** When the MoClo database is mounted,
  every account lives in MoClo's user directory: an account registered in either tool
  works in both, and administrator status comes from MoClo. Accounts that existed only
  here are copied across on startup and keep everything they own, and accounts in an
  existing MoClo instance become editor users at the same time. Without MoClo, local
  accounts work as before.
- **Direct sequence typing.** The sequence view is a focusable text field: click
  to place a cursor, then type A/C/G/T (and other IUPAC codes) to insert, or use
  Backspace and Delete. Arrow keys, Home, End, Page Up/Down and shift-select
  navigate as in a text editor.
- **Undo and redo** (Ctrl+Z / Ctrl+Shift+Z, plus toolbar buttons) covering typing,
  deletion, paste, reverse complement, topology changes, origin moves, feature
  edits, auto-annotation and silent mutations.
- **Save as** (Ctrl+Shift+S): save a copy to the lab library under a new name, or
  download the open sequence as GenBank, FASTA or JSON. Downloads work for
  sequences that were never saved, via a new `POST /api/sequences/convert`.
- An "Unsaved changes" badge in the editor header.

### Security
- The MoClo tool creates an `admin` account with the published password `admin123`.
  With accounts shared, that would open every tool. At start-up the editor now
  replaces that password with `ADMIN_PASSWORD` when it is still the default, and
  logs a warning when there is no `ADMIN_PASSWORD` to replace it with.

### Fixed
- A plasmid could be marked "Sequenced" without any read judged sufficient. Confirming
  now requires a sufficient verdict, and the confirmation is withdrawn automatically
  when the last sufficient verdict is changed, cleared or its read deleted (the
  glycerol stock and clone are kept for re-confirming). Older confirmations with no
  sufficient read are cleared on start-up.
- Withdrawing a confirmation, by hand or automatically, left MoClo showing the plasmid as
  sequenced. The "Sequence confirmed" status the editor wrote is now cleared from the
  linked MoClo record as well; text entered in MoClo itself is left alone.
- A collapsed selection (a bare cursor) was measured as the whole sequence, so the
  statistics line read "Selection 18-17 (129 bp)" and Ctrl+C would have copied the
  entire sequence instead of nothing.
- Ctrl+A, Ctrl+C and Ctrl+V no longer hijack the browser's own editing shortcuts
  while the focus is in a text input.
- Restriction-site labels on the circular map no longer overlap: only unique
  cutters are labelled, crowded labels fan out across three rings, and a position
  tick is dropped where an enzyme label would sit on top of it.
- The MoClo library panel on the sequences page failed silently because of a
  mismatched element id, and its error handler could itself throw.
- `app/data/` was excluded by the `data/` ignore rule, so the built-in feature
  library was missing from the repository and the container image.

### Notes
- Typing at a feature's edge leaves the new base outside that feature; only text
  typed strictly inside a feature extends it. Overwriting a selection keeps the
  (resized) feature, while deleting it outright removes it.

## [0.1.0] - 2026-10-09

First release: a general-purpose plasmid editor to sit alongside the MoClo Library Tool.

### Added

**Sequence editing**
- Reading of GenBank, FASTA, EMBL, SnapGene (.dna), ApE (.ape), ABI (.ab1) and raw sequence
- Wrapped sequence view with complement strand, six reading frames, feature bars and cut marks
- Selection-based cut, copy (plain, reverse complement, translated), paste and delete
- Reverse complement, circular/linear switching, and moving the origin of a plasmid
- Feature editing with colours, strands and types, including features that cross the origin
- Circular and linear SVG maps; GenBank, FASTA, JSON and zip export

**Analysis**
- Restriction site finding over REBASE enzyme sets, including sites spanning the origin
- Digests with sticky-end tracking and a virtual gel against four standard ladders
- Diagnostic digest finder and silent restriction site finder
- ORF finding, translation, reverse translation, IUPAC and peptide search
- Auto-annotation from an ApE-compatible feature library
- Oligo properties, primer binding sites, PCR simulation and primer design

**Cloning simulation**
- Golden Gate assembly with a per-part diagnostic log
- Gibson/overlap assembly with automatic fragment flipping and junction Tm
- Restriction–ligation giving both insert orientations
- Site-specific recombination (Gateway BP/LR, Cre-lox, FLP-FRT)

**Sequencing**
- `.ab1` and FASTA read alignment on both strands, including across the origin
- Quality trimming, difference reporting, chromatogram viewer and coverage summary

**Integration with the MoClo Library Tool**
- Browsing MoClo parts, backbones and assembled plasmids from the shared databases
- A user-set "Golden Gate ready" flag, with an explained readiness check
- Contribution of a qualifying plasmid to the shared MoClo parts library, stored so that
  MoClo's own `assemble_parts()` rejoins it correctly
- Graceful standalone operation when the shared databases are not mounted

**Infrastructure**
- `dnakit`, a framework-free sequence toolkit reusable by the MoClo tool
- Docker image, production/standalone/development/Watchtower compose files
- Update script with health gate and automatic rollback, and a database backup script
- 48 backend tests and a frontend helper test suite, both run in CI
