/*
 * Primer analysis, in a window of its own: primers pasted in, each measured on its own (Tm, GC, 3' end,
 * hairpin, self-dimer), every two of them together, and where each binds one of My sequences if chosen.
 * The pasted text is kept for this window, so a reload does not lose it.
 */
const PrimerCheck = {
  KEY: 'editor.primerCheck',
  doc: null,

  init() {
    const text = document.getElementById('pcText');
    try { text.value = sessionStorage.getItem(this.KEY) || ''; } catch (e) { /* not kept */ }
    text.addEventListener('input', () => { try { sessionStorage.setItem(this.KEY, text.value); } catch (e) { /* not kept */ } });
    document.getElementById('pcTm').append(TmSettings.control(() => { if (this.last) this.run(); }));
    document.getElementById('pcRun').addEventListener('click', () => this.run());
    document.getElementById('pcClear').addEventListener('click', () => {
      text.value = '';
      try { sessionStorage.removeItem(this.KEY); } catch (e) { /* nothing kept */ }
      document.getElementById('pcOut').replaceChildren('Paste primers and choose Analyse.');
      this.last = null;
    });
    text.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) this.run(); });
    this.sequences();
  },

  async sequences() {
    const info = document.getElementById('pcSeqInfo');
    try {
      const { sequences } = await API.get('/api/sequences');
      new Combobox(document.getElementById('pcSeqCombo'), {
        items: sequences, fields: ['name', 'description'], placeholder: 'Search My sequences by name or description…',
        emptyText: 'No sequence matches.', label: (s) => s.name,
        render: (s, query) => el('div', {}, el('div', { class: 'combo-name' }, highlight(s.name, query)),
          el('div', { class: 'combo-meta' }, el('span', {}, `${fmt(s.length)} bp`), el('span', {}, s.circular ? 'circular' : 'linear'))),
        onSelect: async (s) => {
          info.textContent = 'Loading…';
          try {
            const { sequence } = await API.get(`/api/sequences/${encodeURIComponent(s.id)}`);
            this.doc = sequence;
            info.replaceChildren(`${fmt(sequence.sequence.length)} bp, ${sequence.circular ? 'circular' : 'linear'}. `,
              el('button', { class: 'btn btn-sm btn-secondary', type: 'button', onclick: () => {
                this.doc = null; info.textContent = 'None chosen.'; document.querySelector('#pcSeqCombo input').value = '';
              } }, 'None'));
            if (this.last) this.run();
          } catch (err) { info.textContent = err.message; }
        },
      });
    } catch (err) { info.textContent = `My sequences could not be read: ${err.message}`; }
  },

  /** "name sequence" per line, a bare sequence, or FASTA. */
  parse(text) {
    const out = [];
    let fasta = null;
    for (const raw of text.split(/\r?\n/)) {
      const line = raw.trim();
      if (!line) continue;
      if (line.startsWith('>')) { fasta = { name: line.slice(1).trim(), sequence: '' }; out.push(fasta); continue; }
      const m = /^(.*?)[\s,;:]+([ACGTURYKMSWBDHVN\s-]+)$/i.exec(line);
      if (fasta && /^[ACGTURYKMSWBDHVN\s-]+$/i.test(line)) { fasta.sequence += line.replace(/[\s-]/g, ''); continue; }
      fasta = null;
      if (/^[ACGTURYKMSWBDHVN\s-]+$/i.test(line)) out.push({ name: '', sequence: line.replace(/[\s-]/g, '') });
      else if (m && m[1]) out.push({ name: m[1].trim(), sequence: m[2].replace(/[\s-]/g, '') });
      else out.push({ name: line, sequence: '' });
    }
    return out.map((p, i) => ({ name: p.name || `Primer ${i + 1}`, sequence: p.sequence.toUpperCase().replace(/U/g, 'T') }));
  },

  async run() {
    const out = document.getElementById('pcOut');
    const primers = this.parse(document.getElementById('pcText').value);
    if (!primers.length) { out.replaceChildren('Paste at least one primer.'); return; }
    out.replaceChildren(el('span', { class: 'spin' }));
    try {
      const res = await API.post('/api/tools/primer-check', {
        primers, conditions: await TmSettings.full(),
        document: this.doc ? { name: this.doc.name, sequence: this.doc.sequence, circular: this.doc.circular, features: [] } : null,
      });
      this.last = res;
      this.show(out, res);
    } catch (err) {
      out.replaceChildren(el('div', { class: 'alert alert-error', text: err.message }));
    }
  },

  show(out, res) {
    // Below 0 °C a structure cannot form in any reaction: said so, rather than as a negative Tm.
    const st = (r) => (!r ? 'none' : r.tm < 0 ? 'below 0 °C' : `${r.tm} °C`);
    const detail = el('div', { style: 'margin-top:.75rem' });
    const figs = (title, list) => [el('h4', { class: 'pc-sub' }, title),
      ...list.map(([t, r]) => Structure.figure(t, r, false))];
    const where = (p) => {
      if (!p.sites) return null;
      if (p.length < 15) return 'too short to place';
      if (!p.sites.length) return 'does not bind';
      return p.sites.slice(0, 4).map((s) => `${fmt(s.start + 1)}–${fmt(s.end)} ${s.strand === 1 ? '→' : '←'}`).join(', ')
        + (p.sites.length > 4 ? ` and ${p.sites.length - 4} more` : '');
    };
    const rows = res.primers.map((p, i) => el('tr', { class: 'clickable', onclick: () => detail.replaceChildren(
      el('p', {}, el('b', {}, p.name), ' ', el('span', { class: 'mono' }, p.sequence)),
      ...figs('Alone', [['Hairpin', p.hairpin], ['Self-dimer', p.homodimer]]),
      ...(res.pairs.some((x) => x.a === i || x.b === i)
        ? figs('With the others', res.pairs.filter((x) => x.a === i || x.b === i)
          .map((x) => [`With ${res.primers[x.a === i ? x.b : x.a].name}`, x.heterodimer]))
        : [])) },
      el('td', {}, p.name),
      el('td', { class: 'mono' }, p.sequence),
      el('td', {}, `${p.length}`),
      el('td', {}, p.tm == null ? '–' : `${p.tm} °C`),
      el('td', {}, `${p.gc}%`),
      el('td', { class: 'mono' }, `…${p.three_prime_end}`, el('span', { class: 'hint' }, ` ${p.three_prime_gc} G/C`)),
      el('td', {}, st(p.hairpin)),
      el('td', {}, st(p.homodimer)),
      this.doc ? el('td', {}, where(p)) : null));
    const head = ['Primer', "5′→3′", 'nt', 'Tm', 'GC', "3′ end", 'Hairpin', 'Self-dimer'].concat(this.doc ? [`On ${this.doc.name}`] : []);
    const together = res.pairs.length ? el('div', { style: 'margin-top:.75rem' },
      el('h4', { class: 'pc-sub' }, 'Every two together'),
      el('div', { class: 'table-wrap' }, el('table', {},
        el('thead', {}, el('tr', {}, ['Primers', 'Dimer Tm', 'ΔG'].map((h) => el('th', {}, h)))),
        el('tbody', {}, res.pairs.map((x) => el('tr', { class: 'clickable', onclick: () => detail.replaceChildren(
          ...figs(`${res.primers[x.a].name} with ${res.primers[x.b].name}`, [['Dimer', x.heterodimer]])) },
          el('td', {}, `${res.primers[x.a].name} + ${res.primers[x.b].name}`),
          el('td', {}, st(x.heterodimer)),
          el('td', {}, x.heterodimer ? `${x.heterodimer.dg} kcal/mol` : '–'))))))) : null;
    out.replaceChildren(
      el('div', { class: 'table-wrap' }, el('table', {},
        el('thead', {}, el('tr', {}, head.map((h) => el('th', {}, h)))), el('tbody', {}, rows))),
      el('p', { class: 'hint' }, 'Click a primer, or a pair, to see its hairpins and dimers drawn. Below about 40 °C, '
        + 'well under the annealing temperature, they seldom matter.'),
      together, detail, TmSettings.aboutBlock(res.about));
    rows[0].click();
  },
};

PrimerCheck.init();
