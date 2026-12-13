/*
 * Primers: the Tm method the lab chooses, one primer made from a selection, primer pairs designed
 * within ranges (or a partner for a primer in hand), and the menu a double click on a selection opens.
 *
 * Every Tm comes with how it was reached - the method, the package that did the arithmetic and its
 * version, and the conditions - so it can be checked against another calculator (dnakit/melting.py).
 */

/* --- the Tm method ------------------------------------------------------------ */

const TmSettings = {
  KEY: 'editor.tmConditions',
  NAMES: { oligocalc: 'OligoCalc', primer3: 'Primer-BLAST / primer3', biopython: 'Previous Trellis' },
  FIELDS: [['primer_nm', 'Primer', 'nM'], ['na_mm', 'Na⁺', 'mM'], ['mg_mm', 'Mg²⁺', 'mM'], ['dntps_mm', 'dNTPs', 'mM']],
  _methods: null,
  _listeners: new Set(),

  /** The methods, each with its preset conditions and how it is calculated (asked once). */
  methods() {
    if (!this._methods) {
      this._methods = API.get('/api/tools/tm-methods');
      this._methods.catch(() => { this._methods = null; });
    }
    return this._methods;
  },

  /** The conditions chosen in this browser; OligoCalc at its defaults until another is chosen. */
  current() {
    try {
      const kept = JSON.parse(localStorage.getItem(this.KEY) || 'null');
      if (kept && this.NAMES[kept.method]) return kept;
    } catch (e) { /* nothing kept, or a private window */ }
    return { method: 'oligocalc' };
  },

  save(conditions) {
    try { localStorage.setItem(this.KEY, JSON.stringify(conditions)); } catch (e) { /* kept for this page only */ }
    this._listeners.forEach((f) => f(conditions));
  },

  /** The conditions written out, as the server writes them under each Tm. */
  text(c) {
    const n = (v) => Number(v).toLocaleString('en-US', { maximumFractionDigits: 3 });
    const parts = [`${n(c.primer_nm)} nM primer`, `${n(c.na_mm)} mM Na⁺`];
    if (c.method === 'oligocalc') parts.push('Mg²⁺ and dNTPs not included');
    else parts.push(`${n(c.mg_mm)} mM Mg²⁺`, `${n(c.dntps_mm)} mM dNTPs`);
    return parts.join(', ');
  },

  /** The chosen conditions in full: the method's preset with the values set here in place of its own. */
  async full() {
    const c = this.current();
    const { methods } = await this.methods();
    const preset = (methods.find((m) => m.method === c.method) || methods[0]).conditions;
    return { ...preset, ...Object.fromEntries(Object.entries(c).filter(([, v]) => v !== '' && v != null)) };
  },

  /** "Tm: OligoCalc · 50 nM primer, … [Change…]", kept up to date; onChange hears a new choice. */
  control(onChange) {
    const line = el('span', {}, 'Tm: …');
    const show = async () => {
      try {
        const c = await this.full();
        line.replaceChildren('Tm by ', el('b', {}, this.NAMES[c.method]), ` · ${this.text(c)}`);
      } catch (err) { line.textContent = 'Tm: the methods could not be read.'; }
    };
    const listener = (c) => { show(); onChange?.(c); };
    this._listeners.add(listener);
    show();
    const box = el('div', { class: 'tm-control hint' }, line, ' ',
      el('button', { class: 'btn btn-sm btn-secondary', type: 'button', onclick: () => this.chooser() }, 'Change…'));
    // Stop listening once the dialog it is in has gone.
    const watch = new MutationObserver(() => { if (!box.isConnected) { this._listeners.delete(listener); watch.disconnect(); } });
    setTimeout(() => watch.observe(document.body, { childList: true, subtree: true }), 0);
    return box;
  },

  /** Choose the method and its conditions. */
  async chooser() {
    let data;
    try { data = await this.methods(); } catch (err) { toast(err.message, 'error'); return; }
    const chosen = await this.full();
    modal({
      title: 'How Tm is calculated',
      build: (body) => {
        const fields = {};
        const about = el('div', { class: 'hint' });
        const method = () => body.querySelector('input[name=tmMethod]:checked').value;
        const fill = (m, values) => {
          const preset = data.methods.find((x) => x.method === m);
          for (const [key] of this.FIELDS) {
            fields[key].value = values?.[key] ?? preset.conditions[key];
            const off = m === 'oligocalc' && (key === 'mg_mm' || key === 'dntps_mm');
            fields[key].disabled = off;
            if (off) fields[key].value = '';
          }
          fillIn(about, TmSettings.aboutLine(preset.tm), m === 'oligocalc'
            ? el('div', {}, 'OligoCalc has no correction for magnesium or dNTPs.') : null);
        };
        body.append(
          el('p', { class: 'hint' }, 'Used for every Tm in the editor, the primer designer and its Tm target, and the '
            + 'hairpins and dimers drawn beside them. Kept in this browser.'),
          ...data.methods.map((m) => el('label', { class: 'checkbox' },
            el('input', { type: 'radio', name: 'tmMethod', value: m.method, checked: m.method === chosen.method,
              onchange: () => fill(m.method) }),
            el('span', {}, el('b', {}, this.NAMES[m.method]), ` — ${m.tm.method}`))),
          el('div', { class: 'field-row', style: 'margin-top:.5rem' },
            this.FIELDS.map(([key, label, unit]) => el('div', { class: 'field' },
              el('label', { for: `tm_${key}` }, `${label} (${unit})`),
              fields[key] = el('input', { type: 'number', id: `tm_${key}`, step: 'any', min: '0' })))),
          about);
        fill(chosen.method, chosen);
        body._read = () => {
          const out = { method: method() };
          for (const [key] of this.FIELDS) if (!fields[key].disabled && fields[key].value !== '') out[key] = Number(fields[key].value);
          return out;
        };
      },
      buttons: [
        { label: 'Back to OligoCalc', kind: 'secondary', onClick: () => this.save({ method: 'oligocalc' }) },
        { label: 'Use these', onClick: ({ body }) => this.save(body._read()) },
      ],
    });
  },

  /** One line of how a value was calculated: method · package · conditions. */
  aboutLine(part) {
    if (!part) return null;
    return el('div', { class: 'hint about-line' },
      part.method, ' · ', el('i', {}, part.package), part.conditions ? ` · ${part.conditions}` : '');
  },

  /** The lines for Tm, GC, and hairpins and dimers. */
  aboutBlock(about) {
    if (!about) return null;
    return el('div', { class: 'about-block' },
      el('div', { class: 'hint' }, el('b', {}, 'Tm: '), this.aboutLine(about.tm)),
      el('div', { class: 'hint' }, el('b', {}, 'GC: '), this.aboutLine(about.gc)),
      el('div', { class: 'hint' }, el('b', {}, 'Hairpins and dimers: '), this.aboutLine(about.structures)));
  },

  /** A short text of it, for a notebook table or a Lab Stocks note. */
  aboutText(about) {
    return about ? `Tm: ${about.tm.method}; ${about.tm.package}; ${about.tm.conditions}.` : '';
  },
};

/* --- primers ------------------------------------------------------------------ */

const Primers = {
  /** Tm, GC, length and 3' end of one primer, in a line. */
  summary(p) {
    const gc3 = p.three_prime_end ? `3′ …${p.three_prime_end} (${p.three_prime_gc} G/C)` : '';
    return [`${p.length ?? (p.full || p.sequence).length} nt`, `Tm ${p.tm ?? '–'} °C`, `GC ${p.gc}%`, gc3].filter(Boolean).join(' · ');
  },

  structureNote(p) {
    const bits = [];
    if (p.hairpin_tm) bits.push(`hairpin ${p.hairpin_tm} °C`);
    if (p.homodimer_tm) bits.push(`self-dimer ${p.homodimer_tm} °C`);
    return bits.length ? bits.join(', ') : 'no hairpin or self-dimer above 0 °C';
  },

  /**
   * Save primers to Lab Stocks: [{ name, sequence, direction, site }] with ``site`` the binding site
   * annotated (or to be); the sites take the codes Lab Stocks gives them, as for a designed pair.
   */
  async save(button, doc, list, { purpose = 'PCR' } = {}) {
    button.disabled = true;
    try {
      // A primer edited so it no longer binds has no site: its target is the sequence alone.
      const target = (site) => (site ? `${doc.name || ''} ${fmt(site.start + 1)}–${fmt(site.end)}` : doc.name || '');
      const { primers } = await Stocks.call('POST', '/primers/many', { primers: list.map((p) => ({
        name: p.name, sequence: p.sequence, direction: p.direction, target: target(p.site), purpose })) });
      list.forEach((p, i) => { if (p.site) p.site.stock = primers[i]; });
      const sites = list.map((p) => p.site).filter(Boolean);
      const named = Editor.doc === doc ? doc.features.filter((f) => f.type === 'primer_bind'
        && sites.some((s) => s.strand === f.strand && s.start === f.start && s.end === f.end && f.name === s.label)) : [];
      if (named.length) {
        Editor.pushUndo();
        for (const f of named) {
          const site = sites.find((s) => s.strand === f.strand && s.start === f.start && s.end === f.end);
          Object.assign(f, Tools.primerNaming(site));
        }
        Editor.markDirty();
      }
      button.replaceWith(el('span', { class: 'hint' }, 'Saved as ',
        primers.map((p, i) => [i ? ' and ' : '', el('a', { href: Stocks.link(p.code), target: '_blank', rel: 'noopener' }, `${p.code} ${p.name}`)]),
        named.length ? '; the binding sites are named after them.' : '; annotate the binding sites to mark them with these codes.',
        ' Say where the tubes are in Lab Stocks.'));
    } catch (err) {
      button.disabled = false;
      toast(err.message, 'error', 6000);
    }
  },

  annotate(sites) {
    const doc = Editor.doc;
    Editor.pushUndo();
    doc.features.push(...sites.map((site) => ({
      id: `p${site.strand === 1 ? 'f' : 'r'}${Date.now().toString(36)}${Math.random().toString(36).slice(2, 5)}`,
      type: 'primer_bind', start: site.start, end: site.end, strand: site.strand, color: FEATURE_COLORS.primer_bind,
      ...Tools.primerNaming(site) })));
    Editor.markDirty();
    toast(sites.length > 1 ? 'Primer binding sites annotated' : 'Primer binding site annotated', 'success');
  },

  /* --- one primer from the selection ------------------------------------------ */

  single() {
    const doc = Tools.doc();
    if (!doc) return;
    const sel = Editor.view.selection;
    if (!sel || Editor.view.selectionLength() < 8) { toast('Select the bases for the primer (8 nt or more)', 'error'); return; }
    const n = doc.sequence.length;
    modal({
      title: 'Primer from selection',
      wide: true,
      build: (body) => {
        const strand = el('select', { id: 'spStrand' },
          el('option', { value: '1' }, 'Forward: the top strand as selected →'),
          el('option', { value: '-1' }, 'Reverse: the reverse complement ←'));
        const from = el('input', { type: 'number', id: 'spFrom', min: 1, max: n, value: sel.start + 1 });
        const to = el('input', { type: 'number', id: 'spTo', min: 1, max: n, value: sel.end });
        const tail = el('input', { type: 'text', id: 'spTail', class: 'mono', placeholder: 'optional, e.g. GGTCTCA' });
        // The primer itself can be edited: a base changed, one added or taken away. Then it is measured as
        // typed, and placed where it binds; From, To, the strand or the tail build it from the selection again.
        const shown = el('input', { type: 'text', id: 'spSeq', class: 'mono', spellcheck: 'false', autocomplete: 'off' });
        const editedNote = el('div', { class: 'hint', hidden: true },
          'Edited by hand. Change From, To, the strand or the tail to build it from the selection again.');
        const out = el('div', { style: 'margin-top:.6rem' });
        body.append(
          TmSettings.control(() => run()),
          el('div', { class: 'field-row' },
            el('div', { class: 'field' }, el('label', { for: 'spStrand' }, 'Primer'), strand),
            el('div', { class: 'field' }, el('label', { for: 'spFrom' }, 'From'), from),
            el('div', { class: 'field' }, el('label', { for: 'spTo' }, 'To'), to)),
          el('div', { class: 'field' }, el('label', { for: 'spTail' }, "5′ tail"), tail),
          el('div', { class: 'field' }, el('label', { for: 'spSeq' }, "The primer, 5′→3′ (editable)"), shown, editedNote),
          out);

        let timer = null;
        let asked = 0;
        let edited = false;
        const read = () => {
          if (edited) {
            const typed = shown.value.toUpperCase().replace(/U/g, 'T').replace(/[\s\-0-9]/g, '');
            const a = Math.max(1, Math.min(n, Number(from.value) || 1)) - 1;
            const b = Math.max(1, Math.min(n, Number(to.value) || n));
            return { edited: true, start: Math.min(a, b), end: Math.max(a, b), strand: Number(strand.value),
              binding: typed, full: typed, tail: '' };
          }
          const a = Math.max(1, Math.min(n, Number(from.value) || 1)) - 1;
          const b = Math.max(1, Math.min(n, Number(to.value) || n));
          const region = doc.sequence.slice(Math.min(a, b), Math.max(a, b)).toUpperCase();
          const dir = Number(strand.value);
          const binding = dir === 1 ? region : DNA.revComp(region);
          const t = tail.value.toUpperCase().replace(/[^ACGT]/g, '');
          return { start: Math.min(a, b), end: Math.max(a, b), strand: dir, binding, full: t + binding, tail: t };
        };
        const run = async () => {
          const p = read();
          if (!p.edited) shown.value = p.full;
          editedNote.hidden = !p.edited;
          if (/[^ACGT]/.test(p.full)) {
            out.replaceChildren(el('p', { class: 'hint' }, 'Only A, C, G and T can be measured.'));
            return;
          }
          if (p.full.length < 8 || p.full.length > 60) {
            out.replaceChildren(el('p', { class: 'hint' }, `The primer is ${p.full.length} nt: from 8 to 60 nt can be measured.`));
            return;
          }
          const mine = ++asked;
          out.replaceChildren(el('span', { class: 'spin' }));
          try {
            const res = await API.post('/api/tools/primer-check', { primers: [{ name: 'Primer', sequence: p.full }],
              document: Editor.payloadDoc(), conditions: await TmSettings.full() });
            if (mine !== asked) return;
            this.singleResult(out, doc, p, res);
          } catch (err) {
            if (mine === asked) out.replaceChildren(el('div', { class: 'alert alert-error', text: err.message }));
          }
        };
        const later = () => { clearTimeout(timer); timer = setTimeout(run, 300); };
        const fromSelection = () => { edited = false; later(); };
        [from, to, tail].forEach((f) => f.addEventListener('input', fromSelection));
        strand.addEventListener('change', () => { edited = false; run(); });
        shown.addEventListener('input', () => { edited = true; later(); });
        run();
      },
      buttons: [{ label: 'Close', kind: 'secondary' }],
    });
  },

  singleResult(out, doc, p, res) {
    const r = res.primers[0];
    if (p.edited) {
      // Typed by hand: it sits where it binds, the site nearest the selection if it binds more than once.
      const near = (r.sites || []).slice().sort((x, y) => Math.abs(x.start - p.start) - Math.abs(y.start - p.start))[0];
      p = near ? { ...p, start: near.start, end: near.end, strand: near.strand } : { ...p, unplaced: true };
    }
    const label = p.strand === 1 ? 'Forward primer' : 'Reverse primer';
    const site = p.unplaced ? null : { strand: p.strand, start: p.start, end: p.end, label };
    // Where else it binds on this sequence: its last 15 nt matching exactly.
    const others = (r.sites || []).filter((s) => !(site && s.strand === p.strand && s.start === p.start && s.end === p.end));
    fillIn(out, 
      el('p', {}, el('b', {}, this.summary(r))),
      p.edited ? el('p', { class: p.unplaced ? 'alert alert-warning' : 'hint' }, p.unplaced
        ? 'As edited, its 3′ end no longer matches this sequence (its last 15 nt matching exactly), so it is not placed on it.'
        : `As edited, it binds ${fmt(p.start + 1)}–${fmt(p.end)} ${p.strand === 1 ? '→' : '←'}.`) : null,
      el('p', { class: 'hint' }, `Hairpin: ${Structure.about(r.hairpin)} · Self-dimer: ${Structure.about(r.homodimer)}`),
      r.sites && !p.unplaced ? el('p', { class: others.length ? 'alert alert-warning' : 'hint' }, others.length
        ? [`It also binds ${others.length} other place${others.length === 1 ? '' : 's'} on this sequence: `,
          others.slice(0, 6).map((s, i) => [i ? ', ' : '', `${fmt(s.start + 1)}–${fmt(s.end)} ${s.strand === 1 ? '→' : '←'}`]),
          others.length > 6 ? ' …' : '', '.']
        : (p.full.length >= 15 ? 'It binds only here on this sequence (its last 15 nt matching exactly).' : '')) : null,
      Structure.panel(p.full, null),
      TmSettings.aboutBlock(res.about),
      el('div', { class: 'btn-group', style: 'margin-top:.5rem' },
        el('button', { class: 'btn btn-sm btn-secondary', type: 'button', onclick: () => Editor.copy(p.full) }, 'Copy'),
        Stocks.enabled() ? el('button', {
          class: 'btn btn-sm', type: 'button', title: "Add it to the lab's primers in Lab Stocks, numbered there",
          onclick: (e) => this.save(e.currentTarget, doc, [{ name: `${(doc.name || 'primer').slice(0, 60)}-${p.strand === 1 ? 'F' : 'R'}`,
            sequence: p.full, direction: p.strand === 1 ? 'forward' : 'reverse', ...(site ? { site } : {}) }], { about: res.about }),
        }, 'Save to primer stock') : null,
        site ? el('button', { class: 'btn btn-sm btn-secondary', type: 'button', onclick: () => this.annotate([site]) }, 'Annotate binding site') : null,
        Notebook.button('The primer, with its sequence, Tm and GC, and its hairpin and self-dimer drawn.', async () => {
          const drawn = await Structure.notebook(p.full, null, 0);
          return {
            pictures: [drawn.picture],
            section: {
              type: 'section', title: `Primer: ${doc.name || 'Untitled'}${site ? ` ${fmt(p.start + 1)}–${fmt(p.end)}` : ''}`,
              source: { kind: 'primers', id: doc.id || '', name: doc.name || '' },
              blocks: [
                { type: 'text', html: (site
                  ? `<p>A ${p.strand === 1 ? 'forward' : 'reverse'} primer on ${fmt(p.start + 1)}–${fmt(p.end)} of ${Notebook.plasmid(doc)}`
                  : `<p>A primer edited from a selection of ${Notebook.plasmid(doc)}, not binding it as edited`)
                  + `${p.edited ? ' (edited by hand)' : ''}. ${esc(TmSettings.aboutText(res.about))}</p>` },
                Notebook.table('Primer', [["Sequence 5'→3'"], ["5' tail"], ['Length', 'number', 'nt'], ['Tm', 'number', '°C'],
                  ['GC', 'number', '%'], ['Ordered', 'check']], [[p.full, p.tail, p.full.length, r.tm, r.gc, null]]),
                ...drawn.blocks,
              ],
            },
          };
        })));
  },

  /* --- a pair, designed within ranges ---------------------------------------- */

  design() {
    const doc = Tools.doc();
    if (!doc) return;
    const sel = Editor.view.selection;
    if (!sel || Editor.view.selectionLength() < 40) { toast('Select the region to amplify (at least 40 bp)', 'error'); return; }
    const n = doc.sequence.length;
    const MAX_LEN = 30;   // the longest primer allowed, to start with
    const num = (id, value, attrs = {}) => el('input', { type: 'number', id, value, ...attrs });
    modal({
      title: 'Design primers',
      wide: true,
      build: (body) => {
        const inStock = el('div', { id: 'dpStockPick' });
        body.append(
          el('p', { class: 'hint' }, `Region ${fmt(sel.start + 1)}–${fmt(sel.end)} (${fmt(Editor.view.selectionLength())} bp). `
            + 'Widen a window to let the designer choose where in it each primer goes.'),
          TmSettings.control(),
          el('div', { class: 'field-row' },
            el('div', { class: 'field' }, el('label', { for: 'dpFFrom' }, 'Forward starts between'),
              el('div', { class: 'inline-pair' }, num('dpFFrom', sel.start + 1, { min: 1, max: n }), ' and ',
                num('dpFTo', Math.min(n, sel.start + MAX_LEN), { min: 1, max: n }))),
            el('div', { class: 'field' }, el('label', { for: 'dpRFrom' }, 'Reverse ends between'),
              el('div', { class: 'inline-pair' }, num('dpRFrom', Math.max(1, sel.end - MAX_LEN + 1), { min: 1, max: n }), ' and ',
                num('dpRTo', sel.end, { min: 1, max: n })))),
          el('p', { class: 'hint', id: 'dpWindowNote' }, 'Each window spans at least the longest primer allowed.'),
          el('div', { class: 'field-row' },
            el('div', { class: 'field' }, el('label', { for: 'dpTm' }, 'Target Tm (°C)'), num('dpTm', '55', { step: '0.5' })),
            el('div', { class: 'field' }, el('label', { for: 'dpMin' }, 'Length'),
              el('div', { class: 'inline-pair' }, num('dpMin', '18', { min: 8, max: 60 }), ' to ',
                num('dpMax', String(MAX_LEN), { min: 8, max: 60, onchange: () => widen() }))),
            el('div', { class: 'field' }, el('label', { for: 'dpGcMin' }, 'GC %'),
              el('div', { class: 'inline-pair' }, num('dpGcMin', '40', { min: 0, max: 100 }), ' to ', num('dpGcMax', '60', { min: 0, max: 100 }))),
            el('div', { class: 'field' }, el('label', { for: 'dpEnd' }, "3′ end"),
              el('select', { id: 'dpEnd' },
                el('option', { value: '' }, 'No preference'), el('option', { value: 'AT' }, 'A or T'), el('option', { value: 'GC' }, 'G or C')))),
          el('div', { class: 'field-row' },
            el('div', { class: 'field' }, el('label', { for: 'dpFTail' }, "Forward 5′ tail"),
              el('input', { type: 'text', id: 'dpFTail', class: 'mono', placeholder: 'GGTCTCAAATG' })),
            el('div', { class: 'field' }, el('label', { for: 'dpRTail' }, "Reverse 5′ tail"),
              el('input', { type: 'text', id: 'dpRTail', class: 'mono', placeholder: 'GGTCTCAAGCTT' }))),
          el('details', { class: 'dp-existing' },
            el('summary', {}, 'Pair it with a primer I have'),
            el('p', { class: 'hint' }, 'Its partner is designed. Where it binds decides whether it is the forward or the reverse, '
              + 'and the window for its own side is not used. Leave Target Tm empty to aim at its Tm.'),
            el('div', { class: 'field' }, el('label', { for: 'dpExisting' }, "Its sequence, 5′→3′"),
              el('input', { type: 'text', id: 'dpExisting', class: 'mono', placeholder: 'paste it, or choose one from Lab Stocks' })),
            Stocks.enabled() ? inStock : null),
          el('div', { class: 'btn-group', style: 'margin-top:.5rem' },
            el('button', { class: 'btn btn-sm', type: 'button', onclick: () => run() }, 'Design')),
          el('div', { id: 'dpOut', style: 'margin-top:.75rem' }));
        if (Stocks.enabled()) this.stockPicker(inStock, (p) => {
          document.getElementById('dpExisting').value = p.sequence;
          document.getElementById('dpExisting').dataset.name = `${p.code} ${p.name}`;
          document.getElementById('dpTm').value = '';
        });

        /**
         * A window narrower than the longest primer allowed (one position, say, or "between 1 and 1")
         * leaves the designer almost nowhere to put a primer: widen each one to at least that many
         * positions, the forward towards the inside of the region and the reverse likewise, and say so.
         */
        const widen = () => {
          const field = (id) => document.getElementById(id);
          const len = Math.max(1, Number(field('dpMax').value) || MAX_LEN);
          const changed = [];
          const ff = Number(field('dpFFrom').value) || 1;
          if ((Number(field('dpFTo').value) || 0) - ff + 1 < len) {
            field('dpFTo').value = Math.min(n, ff + len - 1);
            changed.push('forward');
          }
          const rt = Number(field('dpRTo').value) || n;
          if (rt - (Number(field('dpRFrom').value) || 0) + 1 < len) {
            field('dpRFrom').value = Math.max(1, rt - len + 1);
            changed.push('reverse');
          }
          field('dpWindowNote').textContent = changed.length
            ? `The ${changed.join(' and ')} window${changed.length > 1 ? 's were' : ' was'} widened to ${len} positions, the longest primer allowed.`
            : 'Each window spans at least the longest primer allowed.';
        };

        const run = async () => {
          const out = document.getElementById('dpOut');
          widen();
          out.replaceChildren(el('span', { class: 'spin' }));
          const v = (id) => document.getElementById(id).value;
          const existing = v('dpExisting').toUpperCase().replace(/[^ACGTRYKMSWBDHVN]/g, '');
          try {
            const res = await API.post('/api/tools/design-primers', {
              document: Editor.payloadDoc(),
              forward_start_from: Number(v('dpFFrom')) - 1, forward_start_to: Number(v('dpFTo')) - 1,
              reverse_end_from: Number(v('dpRFrom')), reverse_end_to: Number(v('dpRTo')),
              target_tm: v('dpTm') === '' ? null : Number(v('dpTm')),
              min_len: Number(v('dpMin')), max_len: Number(v('dpMax')),
              gc_min: Number(v('dpGcMin')), gc_max: Number(v('dpGcMax')), three_prime: v('dpEnd'),
              forward_tail: v('dpFTail'), reverse_tail: v('dpRTail'),
              existing: existing ? { sequence: existing, name: document.getElementById('dpExisting').dataset.name || 'My primer' } : null,
              conditions: await TmSettings.full(),
            });
            this.pairs(out, doc, res, { ftail: v('dpFTail'), rtail: v('dpRTail') });
          } catch (err) {
            out.replaceChildren(el('div', { class: 'alert alert-error', text: err.message }));
          }
        };
      },
      buttons: [{ label: 'Close', kind: 'secondary' }],
    });
  },

  /** A Lab Stocks primer to pair with, searched by code, name or sequence. */
  async stockPicker(box, onPick) {
    box.replaceChildren(el('span', { class: 'hint' }, 'Loading the lab\'s primers…'));
    try {
      const { primers } = await Stocks.call('GET', '/primers/sequences');
      box.replaceChildren();
      new Combobox(box, {
        items: primers, fields: ['code', 'name', 'sequence'], placeholder: 'Search the lab\'s primers by code, name or sequence',
        label: (p) => `${p.code} ${p.name}`,
        render: (p) => el('div', {}, el('b', {}, p.code), ` ${p.name} `, el('span', { class: 'mono hint' }, p.sequence)),
        onSelect: onPick, emptyText: 'No primer in stock matches.',
      });
    } catch (err) {
      box.replaceChildren(el('span', { class: 'hint' }, `Lab Stocks: ${err.message}`));
    }
  },

  /** The pairs found, best first; choosing one shows it in full with what can be done with it. */
  pairs(out, doc, res, { ftail, rtail }) {
    if (!res.pairs.length) {
      out.replaceChildren(el('div', { class: 'alert alert-warning', text: res.message || 'No pair fits.' }), TmSettings.aboutBlock(res.about));
      return;
    }
    const detail = el('div', { style: 'margin-top:.6rem' });
    // One card per pair, so the two primers that go together read as one thing; each sequence on one line.
    const primerLine = (arrow, label, p) => el('div', { class: 'dp-primer' },
      el('span', { class: 'dp-dir' }, `${arrow} ${label}`),
      el('span', { class: 'mono dp-seq' }, p.full),
      el('span', { class: 'dp-stats' }, `${p.tm ?? '–'} °C · ${p.gc}%`));
    const cards = res.pairs.map((pair, i) => el('label', { class: 'dp-card' },
      el('div', { class: 'dp-card-head' },
        el('input', { type: 'radio', name: 'dpPair', checked: i === 0, onchange: () => choose(i) }),
        el('b', {}, `Pair ${i + 1}`),
        el('span', { class: 'hint' }, [`${fmt(pair.product_length)} bp product`, `ΔTm ${pair.tm_difference} °C`,
          `dimer ${pair.heterodimer_tm ? `${pair.heterodimer_tm} °C` : 'none'}`].join(' · '))),
      primerLine('→', 'Forward', pair.forward),
      primerLine('←', 'Reverse', pair.reverse)));
    const choose = (i) => {
      cards.forEach((c, j) => { c.classList.toggle('selected', i === j); c.querySelector('input').checked = i === j; });
      this.pairDetail(detail, doc, res, res.pairs[i], { ftail, rtail });
    };
    fillIn(out, 
      res.existing ? el('p', { class: 'hint' }, `Your primer binds ${fmt(res.existing.start + 1)}–${fmt(res.existing.end)} as the `
        + `${res.existing.strand === 1 ? 'forward' : 'reverse'} primer${res.existing.sites > 1 ? ` (the nearest of ${res.existing.sites} places it binds)` : ''}; `
        + `its partner aims at Tm ${res.options.target_tm} °C.`) : null,
      el('p', { class: 'hint' }, 'Sequences 5′→3′, best pair first.'),
      el('div', { class: 'dp-pairs' }, cards),
      detail);
    choose(0);
  },

  pairDetail(box, doc, res, pair, { ftail, rtail }) {
    const f = pair.forward;
    const r = pair.reverse;
    const sites = [
      { strand: 1, start: f.start, end: f.end, label: 'Forward primer' },
      { strand: -1, start: r.start, end: r.end, label: 'Reverse primer' }];
    const row = (label, p) => el('div', { class: 'field' },
      el('label', {}, `${label}${p.existing ? ' (yours)' : ''} — ${this.summary(p)} · ${this.structureNote(p)}`),
      el('input', { type: 'text', class: 'mono', readonly: true, value: p.full }));
    const fresh = [['forward', f, sites[0]], ['reverse', r, sites[1]]].filter(([, p]) => !p.existing);
    box.replaceChildren(
      row('Forward', f), row('Reverse', r),
      el('p', { class: 'hint' }, `Product: ${fmt(pair.product_length)} bp · the two Tms ${pair.tm_difference} °C apart`),
      Structure.panel(f.full, r.full),
      TmSettings.aboutBlock(res.about),
      el('div', { class: 'btn-group', style: 'margin-top:.5rem' },
        el('button', { class: 'btn btn-sm btn-secondary', type: 'button', onclick: () => Editor.copy(`${f.full}\n${r.full}`) }, 'Copy both'),
        Stocks.enabled() && fresh.length ? el('button', {
          class: 'btn btn-sm', type: 'button',
          title: fresh.length === 2 ? "Add both to the lab's primers in Lab Stocks, numbered there" : 'Add the new one to Lab Stocks; yours is there already or kept as it is',
          onclick: (e) => this.save(e.currentTarget, doc, fresh.map(([dir, p, site]) => ({
            name: `${(doc.name || 'primer').slice(0, 60)}-${dir === 'forward' ? 'F' : 'R'}`, sequence: p.full, direction: dir, site })),
          { about: res.about }),
        }, fresh.length === 2 ? 'Save to primer stock' : 'Save the new one to primer stock') : null,
        el('button', { class: 'btn btn-sm btn-secondary', type: 'button', onclick: () => this.annotate(sites) }, 'Annotate binding sites'),
        Notebook.button('The primer pair, with its sequences, tails, lengths, Tm and GC, and its hairpins and dimers drawn.', async () => {
          const drawn = await Structure.notebook(f.full, r.full, 0);
          return {
            pictures: [drawn.picture],
            section: {
              type: 'section', title: `Primers: ${doc.name || 'Untitled'} ${fmt(f.start + 1)}–${fmt(r.end)}`,
              source: { kind: 'primers', id: doc.id || '', name: doc.name || '' },
              blocks: [
                { type: 'text', html: `<p>Primers to amplify ${fmt(f.start + 1)}–${fmt(r.end)} of `
                  + `${Notebook.plasmid(doc)}: a ${fmt(pair.product_length)} bp product. ${esc(TmSettings.aboutText(res.about))}</p>` },
                Notebook.table('Primers', [['Primer'], ["Sequence 5'→3'"], ["5' tail"], ['Length', 'number', 'nt'],
                  ['Tm', 'number', '°C'], ['GC', 'number', '%'], ['Ordered', 'check']],
                [['Forward', f, ftail], ['Reverse', r, rtail]].map(([name, p, tail]) => [name, p.full, p.existing ? (p.tail || '') : (tail || ''),
                  p.full.length, p.tm, p.gc, null])),
                ...drawn.blocks,
              ],
            },
          };
        })));
  },

  /* --- the menu on a selection --------------------------------------------- */

  /** A double click inside the selection: what to make of it. */
  selectionMenu(x, y) {
    document.querySelector('.sel-menu')?.remove();
    const close = () => { menu.remove(); document.removeEventListener('mousedown', outside, true); document.removeEventListener('keydown', key); };
    const outside = (e) => { if (!menu.contains(e.target)) close(); };
    const key = (e) => { if (e.key === 'Escape') close(); };
    const item = (label, title, action) => el('button', { class: 'tool-btn', type: 'button', title,
      onclick: () => { close(); action(); } }, label);
    const menu = el('div', { class: 'sel-menu', role: 'menu' },
      item('Add feature…', 'Make a feature from the selection', () => Editor.newFeature()),
      item('Primer from selection…', 'One primer from exactly these bases, checked on its own', () => this.single()),
      item('Design primers…', 'A pair to amplify the selection, chosen within ranges', () => this.design()));
    document.body.append(menu);
    const w = menu.offsetWidth;
    const h = menu.offsetHeight;
    menu.style.left = `${Math.min(x, window.innerWidth - w - 8)}px`;
    menu.style.top = `${Math.min(y, window.innerHeight - h - 8)}px`;
    setTimeout(() => {
      document.addEventListener('mousedown', outside, true);
      document.addEventListener('keydown', key);
    }, 0);
    menu.querySelector('button').focus();
  },
};

if (typeof module !== 'undefined') module.exports = { TmSettings, Primers };
