/* Cloning simulation page: Golden Gate, Gibson, restriction-ligation, recombination. */

const HELP = {
  gibson: 'Pick fragments in the order they should be joined. Each neighbouring pair must share terminal homology; a fragment is flipped automatically if only its reverse complement overlaps.',
  ligate: 'Pick exactly two sequences: the vector first, then the insert. Choose the enzymes for each and which fragment to use.',
  recombine: 'Pick the donor first, then the acceptor. The donor segment is swapped into the acceptor at two places where their recombination sites (attL×attR, attB×attP, loxP, FRT) carry the same short stretch of DNA - the core, where the crossover happens. Both products are listed: in a Gateway LR, the expression clone and the by-product.',
};

const Cloning = {
  method: 'gibson',
  sources: [],
  picked: [],

  async init() {
    document.querySelectorAll('[data-method]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.method = btn.dataset.method;
        document.querySelectorAll('[data-method]').forEach((b) => b.classList.toggle('on', b === btn));
        this.picked = [];
        this.renderPicked();
        this.renderOptions();
        document.getElementById('methodHelp').textContent = HELP[this.method];
        document.getElementById('result').replaceChildren(
          el('div', { class: 'empty' }, 'Choose parts and run the reaction.'));
      });
    });
    document.getElementById('search').addEventListener('input', () => this.renderSources());
    document.getElementById('btnClear').addEventListener('click', () => {
      this.picked = [];
      this.renderPicked();
    });
    document.getElementById('btnRun').addEventListener('click', () => this.run());
    document.getElementById('methodHelp').textContent = HELP[this.method];
    this.renderPicked();
    this.renderOptions();
    await this.loadSources();
  },

  async loadSources() {
    try {
      const { sequences } = await API.get('/api/sequences');
      this.sources = sequences.map((s) => ({ ...s, origin_kind: 'editor' }));
      const status = await API.get('/api/moclo/status').catch(() => ({ available: {} }));
      if (status.available?.parts) {
        const { parts } = await API.get('/api/moclo/parts');
        this.sources.push(...parts.map((p) => ({ ...p, origin_kind: 'moclo-part' })));
      }
      this.renderSources();
    } catch (err) {
      toast(err.message, 'error');
    }
  },

  renderSources() {
    const q = document.getElementById('search').value.trim().toLowerCase();
    const list = document.getElementById('sourceList');
    const items = this.sources.filter((s) => !q || s.name.toLowerCase().includes(q));
    if (!items.length) {
      list.replaceChildren(el('li', { class: 'empty' }, 'Nothing matches.'));
      return;
    }
    list.replaceChildren(...items.slice(0, 250).map((s) => el('li', {
      class: 'item',
      onclick: () => this.pick(s),
    },
      el('span', { class: 'item-name' }, s.name,
        el('span', { class: 'item-meta' },
          s.origin_kind === 'moclo-part' ? ' · MoClo part' : (s.circular ? ' · circular' : ' · linear'),
          s.overhang_5prime ? ` · ${s.overhang_5prime}…${s.overhang_3prime}` : '')),
      el('span', { class: 'item-meta' }, `${fmt(s.length)} bp +`))));
  },

  async pick(source) {
    try {
      const doc = source.origin_kind === 'moclo-part'
        ? (await API.get(`/api/moclo/parts/${source.id}`)).document
        : (await API.get(`/api/sequences/${source.id}`)).sequence;
      this.picked.push({ ...doc, label: source.name });
      this.renderPicked();
    } catch (err) {
      toast(err.message, 'error');
    }
  },

  renderPicked() {
    const list = document.getElementById('pickedList');
    document.getElementById('pickCount').textContent = this.picked.length ? `${this.picked.length} selected` : '';
    if (!this.picked.length) {
      list.replaceChildren(el('li', { class: 'empty' }, 'No parts chosen yet.'));
      return;
    }
    const roles = { ligate: ['Vector', 'Insert'], recombine: ['Donor', 'Acceptor'] };
    list.replaceChildren(...this.picked.map((p, i) => el('li', { class: 'item' },
      el('span', { class: 'item-name' },
        roles[this.method]?.[i] ? el('span', { class: 'badge', text: roles[this.method][i] }) : null,
        ` ${i + 1}. ${p.label}`,
        el('span', { class: 'item-meta' }, ` ${fmt(p.sequence.length)} bp`)),
      el('span', { class: 'item-meta nowrap' },
        i > 0 ? el('button', { class: 'tool-btn', title: 'Move up',
          onclick: () => { [this.picked[i - 1], this.picked[i]] = [this.picked[i], this.picked[i - 1]]; this.renderPicked(); } }, glyph('arrow-up')) : null,
        el('button', { class: 'tool-btn', title: 'Remove',
          onclick: () => { this.picked.splice(i, 1); this.renderPicked(); } }, glyph('close'))))));
    if (this.method === 'ligate') this.renderOptions();
  },

  renderOptions() {
    const box = document.getElementById('options');
    if (this.method === 'gibson') {
      box.replaceChildren(
        el('div', { class: 'field-row' },
          el('div', { class: 'field' },
            el('label', { for: 'gbOverlap' }, 'Minimum overlap (bp)'),
            el('input', { type: 'number', id: 'gbOverlap', value: '15', min: '10' })),
          el('div', { class: 'field' },
            el('label', { class: 'checkbox', style: 'margin-top:1.3rem' },
              el('input', { type: 'checkbox', id: 'gbCircular', checked: true }),
              el('span', {}, 'Circular product')))));
    } else if (this.method === 'ligate') {
      const enzymeField = (id, label, doc) => el('div', { class: 'field' },
        el('label', { for: id }, label),
        el('input', { type: 'text', id, placeholder: 'EcoRI, BamHI' }));
      box.replaceChildren(
        el('div', { class: 'field-row' },
          enzymeField('ligVecEnz', 'Vector enzymes'),
          el('div', { class: 'field' },
            el('label', { for: 'ligVecFrag' }, 'Vector fragment #'),
            el('input', { type: 'number', id: 'ligVecFrag', value: '0', min: '0' }))),
        el('div', { class: 'field-row' },
          enzymeField('ligInsEnz', 'Insert enzymes'),
          el('div', { class: 'field' },
            el('label', { for: 'ligInsFrag' }, 'Insert fragment #'),
            el('input', { type: 'number', id: 'ligInsFrag', value: '1', min: '0' }))),
        el('p', { class: 'hint' },
          'Fragments are numbered as the digest lists them, starting at 0. Run a digest in the editor to see them.'));
    } else {
      box.replaceChildren(
        el('p', { class: 'hint' },
          'The ', el('b', {}, 'core'), ' is the short stretch of identical DNA that two partner sites share, '
          + 'where the strands cross over. It is much shorter than the site around it: a Gateway attL and attR '
          + 'are 100+ bp each but share only 15 bp at att1 and 19 bp at att2, while loxP and FRT share all 34 bp.'),
        el('p', { class: 'hint' },
          'Nothing to set: your two sequences are read for att sites of the same number (attL1 with attR1, '
          + 'attB2 with attP2) and the core is measured on the pair, so it is whatever those vectors really '
          + 'share. With no att sites, any stretch of 15 bp or more counts, which covers loxP and FRT.'),
        el('details', { class: 'rec-advanced' },
          el('summary', {}, 'Set the core length myself'),
          el('div', { class: 'field-row' },
            el('div', { class: 'field' },
              el('label', { for: 'recMin' }, 'Shortest core (bp)'),
              el('input', { type: 'number', id: 'recMin', value: '', min: '8', placeholder: 'measured',
                            title: 'Leave it empty to measure the att sites. Below about 12 bp, two sequences match here and there by chance and the matches look like crossovers' })),
            el('div', { class: 'field' },
              el('label', { for: 'recMax' }, 'Longest core (bp)'),
              el('input', { type: 'number', id: 'recMax', value: '60', min: '20',
                            title: 'Longer shared stretches are backbone the two plasmids have in common (an origin, a marker), not recombination sites' })))));
    }
  },

  payload(doc) {
    return { name: doc.label || doc.name, sequence: doc.sequence, circular: doc.circular,
             description: doc.description || '', features: doc.features || [] };
  },

  async run() {
    const out = document.getElementById('result');
    if (this.picked.length < 2) { toast('Choose at least two parts', 'error'); return; }
    out.replaceChildren(el('span', { class: 'spin' }));
    try {
      if (this.method === 'gibson') {
        const res = await API.post('/api/tools/gibson', {
          documents: this.picked.map((p) => this.payload(p)),
          min_overlap: Number(document.getElementById('gbOverlap').value) || 15,
          circular: document.getElementById('gbCircular').checked,
        });
        this.showProducts([res.product], res.junctions);
      } else if (this.method === 'ligate') {
        const parse = (id) => document.getElementById(id).value.split(/[,\s]+/).filter(Boolean);
        const res = await API.post('/api/tools/ligate', {
          vector: this.payload(this.picked[0]),
          insert: this.payload(this.picked[1]),
          vector_enzymes: parse('ligVecEnz'),
          insert_enzymes: parse('ligInsEnz'),
          vector_fragment: Number(document.getElementById('ligVecFrag').value) || 0,
          insert_fragment: Number(document.getElementById('ligInsFrag').value) || 0,
        });
        this.showProducts(res.products);
      } else {
        const res = await API.post('/api/tools/recombine', {
          donor: this.payload(this.picked[0]),
          acceptor: this.payload(this.picked[1]),
          // Empty: the att sites are measured instead of a length being assumed.
          min_core: document.getElementById('recMin').value.trim() || null,
          max_core: Number(document.getElementById('recMax').value) || 60,
        });
        // Both halves of a double crossover come back (in Gateway LR: the expression clone and the
        // by-product), so each says how much of it came from where.
        this.showProducts(res.products.map((r) => r.document), null,
          res.products.map((r) => {
            // Where it crossed over: the att sites by name when they were found, else the cores themselves.
            const where = r.sites && r.sites.length === 2
              ? `crossed over at ${r.sites[0]} (${r.core_1.length} bp) and ${r.sites[1]} (${r.core_2.length} bp)`
              : `crossed over at ${r.core_1.slice(0, 12)}… and ${r.core_2.slice(0, 12)}… (the shared cores)`;
            const caution = (r.sites && r.sites.length === 2) || r.at_sites ? ''
              : ' · neither crossover is in a labelled site: this may be backbone the two share, not a real reaction';
            return `${r.length} bp · ${r.from_donor} bp from the donor, `
              + `${r.from_acceptor} bp from the acceptor · ${where}${caution}`;
          }),
          // Where each crossover sits in the two parents, so the swap can be drawn.
          res.products.map((r) => this.crossoverPlan(r)));
      }
    } catch (err) {
      out.replaceChildren(el('div', { class: 'alert alert-error', text: err.message }));
    }
  },

  /**
   * Where a recombination's two cores lie in the donor and the acceptor, and where the donor's
   * stretch ends up in the product: what AssemblyView.crossover draws. Null if a core cannot be
   * placed (the product came from the flipped acceptor, whose coordinates are not the ones here).
   */
  crossoverPlan(r) {
    const donor = this.picked[0];
    const acceptor = this.picked[1];
    if (!donor || !acceptor || r.acceptor_flipped) return null;
    const find = (doc, core) => {
      const hay = (doc.sequence || '').toUpperCase();
      const at = hay.indexOf(core.toUpperCase());
      // A core across the origin of a circular parent is found in the doubled sequence.
      return at >= 0 ? at : (doc.circular ? (hay + hay).indexOf(core.toUpperCase()) : -1);
    };
    const d = [find(donor, r.core_1), find(donor, r.core_2)];
    const a = [find(acceptor, r.core_1), find(acceptor, r.core_2)];
    if ([...d, ...a].some((x) => x < 0)) return null;
    return {
      donor: { name: donor.label || donor.name, length: donor.sequence.length, at: d },
      acceptor: { name: acceptor.label || acceptor.name, length: acceptor.sequence.length, at: a },
      // The product keeps the acceptor's start, then the donor's stretch, then the rest.
      product: { name: r.document.name, length: r.length, at: [Math.min(...a), Math.min(...a) + r.from_donor] },
      sites: r.sites,
    };
  },

  showProducts(products, junctions, notes, plans) {
    const out = document.getElementById('result');
    const nodes = [];
    if (junctions) {
      nodes.push(el('details', { class: 'av-table' }, el('summary', {}, 'Junctions, as a table'),
        el('table', {},
          el('thead', {}, el('tr', {},
            el('th', {}, 'Left'), el('th', {}, 'Right'), el('th', { class: 'num' }, 'Overlap'),
            el('th', { class: 'num' }, 'Tm'), el('th', {}, 'Flipped'))),
          el('tbody', {}, junctions.map((j) => el('tr', {},
            el('td', { text: j.left }), el('td', { text: j.right }),
            el('td', { class: 'num', text: `${j.overlap} bp` }),
            el('td', { class: 'num', text: j.tm ? `${j.tm} °C` : '–' }),
            el('td', { text: j.flipped ? 'yes' : 'no' })))))));
    }
    if (!products || !products.length || !products[0]) {
      nodes.push(el('div', { class: 'alert alert-warning' }, 'No product was formed.'));
      out.replaceChildren(...nodes);
      return;
    }
    products.forEach((p, i) => {
      nodes.push(el('div', { class: 'alert alert-success', style: 'margin-top:.5rem' },
        el('div', {}, el('b', {}, `${p.name} — ${fmt(p.sequence.length)} bp `),
          p.circular ? 'circular' : 'linear',
          notes?.[i] ? ` · ${notes[i]}` : ''),
        p.assembly
          ? el('div', { class: 'hint' }, p.assembly
            .map((a) => `${a.source}${a.reversed ? ' (rev)' : ''} ${fmt(a.length)} bp`).join(' → '))
          : null,
        // The parts coming together, and each join close up.
        p.assembly?.length
          ? AssemblyView.storyboard(p.assembly.map((a) => ({ name: a.source, length: a.length, reversed: a.reversed })),
                                    p.circular)
          : null,
        // A Gibson run makes one product, so its junctions are that product's; a ligation
        // carries each product's own.
        AssemblyView.junctions(p.junctions || junctions, p.junctions ? 'sticky' : 'gibson'),
        plans?.[i] ? AssemblyView.crossover(plans[i]) : null,
        el('div', { class: 'btn-group', style: 'margin-top:.5rem' },
          el('button', {
            class: 'btn btn-sm',
            onclick: async (ev) => {
              ev.currentTarget.disabled = true;
              try {
                const saved = await API.post('/api/sequences', { document: p });
                toast('Saved — opening in the editor', 'success');
                window.location.href = url(`/editor?open=${saved.sequence.id}`);
              } catch (err) {
                toast(err.message, 'error');
                ev.currentTarget.disabled = false;
              }
            },
          }, 'Save and open in editor'),
          el('button', {
            class: 'btn btn-sm btn-secondary',
            onclick: async () => {
              if (await copyText(p.sequence)) toast('Sequence copied', 'success', 2000);
              else toast('Copying is blocked here: select the sequence in the editor and copy it', 'error');
            },
          }, 'Copy sequence'),
          Notebook.button(`The map of ${p.name} (${fmt(p.sequence.length)} bp), how it was made, and its features.`,
            () => this.productSection(p, junctions, notes?.[i])))));
    });
    out.replaceChildren(...nodes);
  },

  /** A product as a section for the Lab Notebook: how it was made, its map, its parts and junctions. */
  productSection(p, junctions, note) {
    const method = document.querySelector(`[data-method="${this.method}"]`)?.textContent.trim() || this.method;
    const parts = this.picked.map((x) => (x.origin_kind === 'editor' && x.id
      ? `<a data-plasmid="${Notebook.esc(x.id)}">${Notebook.esc(x.name)}</a>` : `<b>${Notebook.esc(x.name)}</b>`));
    const extra = [];
    if (p.assembly) {
      extra.push(Notebook.table('Assembly', [['Order', 'number'], ['Part'], ['Reversed'], ['Length', 'number', 'bp']],
        p.assembly.map((a, k) => [k + 1, a.source, a.reversed ? 'yes' : 'no', a.length])));
    }
    if (junctions?.length) {
      extra.push(Notebook.table('Junctions', [['Left'], ['Right'], ['Overlap', 'number', 'bp'], ['Tm', 'number', '°C'], ['Flipped']],
        junctions.map((j) => [j.left, j.right, j.overlap, j.tm ?? '', j.flipped ? 'yes' : 'no'])));
    }
    return PlasmidMap.section(p, [], {
      kind: 'cloning-product', title: `Cloning product: ${p.name}`,
      lead: `<p>${Notebook.esc(method)} of ${parts.join(', ')}, simulated in the Sequence Editor`
        + `${note ? ` (${Notebook.esc(note)})` : ''}.</p>`,
      extra,
    });
  },
};

document.addEventListener('DOMContentLoaded', () => Cloning.init());
