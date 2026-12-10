// DOM wiring for "What a general climate index misses". Logic is in core.js, text in i18n.js.
// Both datasets come from meyeringn.github.io (this site and the Climate Burden Index site).
(function () {
  'use strict';
  const core = window.DCVICompare, T = window.DC_I18N;
  const CBI_URL = 'https://meyeringn.github.io/climate-burden-index/data/cbi-philadelphia.json';
  const DCVI_URL = 'data/dcvi-philadelphia.csv';
  const NS = 'http://www.w3.org/2000/svg';
  let lang = 'en';
  try { if (localStorage.getItem('dc.lang') === 'es') lang = 'es'; } catch (e) { /* storage blocked */ }
  let R = null;

  const $ = (id) => document.getElementById(id);
  const say = (k, v) => (T[lang][k] || T.en[k] || k).replace(/\{(\w+)\}/g, (_, x) => (v && v[x] != null ? v[x] : ''));
  const loc = () => (lang === 'es' ? 'es-US' : 'en-US');
  const n0 = (x) => new Intl.NumberFormat(loc()).format(Math.round(x));
  const n1 = (x) => new Intl.NumberFormat(loc(), { maximumFractionDigits: 1, minimumFractionDigits: 1 }).format(x);
  const el = (tag, opts, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(opts || {})) { if (k === 'text') e.textContent = v; else if (k === 'class') e.className = v; else e.setAttribute(k, v); }
    for (const c of kids) if (c != null) e.append(c);
    return e;
  };
  const sv = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); return e; };
  const fmt = (f, v) => (v == null ? '·' : f.endsWith('_km') ? say('km', { v: n1(v) }) : say('pct', { v: n1(v) }));

  function applyStatic() {
    document.documentElement.lang = lang;
    document.title = say('docTitle');
    document.querySelectorAll('[data-i]').forEach((n) => { n.textContent = say(n.dataset.i); });
    $('lang').setAttribute('lang', lang === 'en' ? 'es' : 'en');
  }

  // Square scatter: x = city rank on the general index, y = city rank on the DCVI.
  function drawChart() {
    const W = 560, H = 560, m = { l: 64, r: 20, t: 48, b: 72 }, pw = W - m.l - m.r, ph = H - m.t - m.b;
    const X = (r) => m.l + r * pw, Y = (r) => m.t + (1 - r) * ph;
    const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': say('chartLabel', { total: R.tracts.length, n: R.missed.length }) });
    // The corner where the indexes disagree: top quarter on the DCVI, bottom half on the general index.
    svg.append(sv('rect', { x: X(0), y: Y(1), width: X(0.5) - X(0), height: Y(0.75) - Y(1), fill: 'var(--zone)', stroke: 'var(--accent)', 'stroke-width': 1 }));
    const zl = sv('text', { x: X(0), y: m.t - 16, fill: 'var(--ink)', 'font-size': 20, 'font-weight': 700, 'aria-hidden': 'true' }); zl.textContent = say('zone'); svg.append(zl);
    for (const g of [0, 0.25, 0.5, 0.75, 1]) {
      svg.append(sv('line', { x1: X(g), x2: X(g), y1: Y(0), y2: Y(1), stroke: 'var(--grid)', 'stroke-width': 1 }));
      svg.append(sv('line', { x1: X(0), x2: X(1), y1: Y(g), y2: Y(g), stroke: 'var(--grid)', 'stroke-width': 1 }));
      const tx = sv('text', { x: X(g), y: Y(0) + 26, 'text-anchor': 'middle', fill: 'var(--muted)', 'font-size': 19, 'aria-hidden': 'true' }); tx.textContent = String(g * 100); svg.append(tx);
      const ty = sv('text', { x: X(0) - 10, y: Y(g) + 7, 'text-anchor': 'end', fill: 'var(--muted)', 'font-size': 19, 'aria-hidden': 'true' }); ty.textContent = String(g * 100); svg.append(ty);
    }
    const ax = sv('text', { x: X(0.5), y: H - 12, 'text-anchor': 'middle', fill: 'var(--ink)', 'font-size': 20, 'aria-hidden': 'true' }); ax.textContent = say('axisX'); svg.append(ax);
    const ay = sv('text', { x: 18, y: Y(0.5), 'text-anchor': 'middle', fill: 'var(--ink)', 'font-size': 20, transform: `rotate(-90 18 ${Y(0.5)})`, 'aria-hidden': 'true' }); ay.textContent = say('axisY'); svg.append(ay);
    const missed = new Set(R.missed.map((t) => t.geoid));
    const order = [...R.tracts].sort((a, b) => missed.has(a.geoid) - missed.has(b.geoid)); // highlighted dots on top
    for (const t of order) {
      const hot = missed.has(t.geoid);
      svg.append(sv('circle', { cx: X(t.cbiRank), cy: Y(t.dcviRank), r: hot ? 6 : 4, fill: hot ? 'var(--accent)' : 'var(--other)', stroke: 'var(--paper)', 'stroke-width': 2, 'aria-hidden': 'true' }));
    }
    // Nearest-point hover: the tooltip adds detail; every highlighted tract is also in the table.
    const tip = $('tip');
    const hide = () => { tip.hidden = true; };
    svg.addEventListener('pointermove', (ev) => {
      const box = svg.getBoundingClientRect(), s = W / box.width;
      const px = (ev.clientX - box.left) * s, py = (ev.clientY - box.top) * s;
      let best = null, bd = 24 * s;
      for (const t of R.tracts) { const d = Math.hypot(X(t.cbiRank) - px, Y(t.dcviRank) - py); if (d < bd) { bd = d; best = t; } }
      if (!best) return hide();
      tip.replaceChildren(el('strong', { text: `${best.neighborhood || best.tract}` }), el('span', { text: `${best.tract} · ${n0(best.population)}` }), el('br'),
        el('span', { text: say('tipRanks', { d: Math.round(best.dcviRank * 100), c: Math.round(best.cbiRank * 100) }) }));
      tip.hidden = false;
      const fig = tip.parentElement.getBoundingClientRect();
      tip.style.left = `${Math.min(ev.clientX - fig.left + 14, fig.width - tip.offsetWidth)}px`;
      tip.style.top = `${ev.clientY - fig.top + 14}px`;
    });
    svg.addEventListener('pointerleave', hide);
    $('plot').replaceChildren(svg);
  }

  function render() {
    applyStatic();
    if (!R) return;
    const n = R.missed.length;
    $('status').textContent = '';
    $('lede').textContent = say('lede', { n, pop: n0(R.missedPopulation) });
    // Comparison table
    $('cmp').replaceChildren(
      el('caption', { text: say('compareCaption') }),
      el('thead', null, el('tr', null, el('th', { scope: 'col', text: say('colMeasure') }), el('th', { scope: 'col', class: 'num', text: say('colThese', { n }) }), el('th', { scope: 'col', class: 'num', text: say('colCity') }))),
      el('tbody', null, ...core.FIELDS.map((f) => el('tr', null, el('th', { scope: 'row', text: say('m_' + f) }), el('td', { class: 'num these', text: fmt(f, R.missedMedians[f]) }), el('td', { class: 'num', text: fmt(f, R.cityMedians[f]) })))),
    );
    drawChart();
    $('agree').textContent = say('agree', { rho: new Intl.NumberFormat(loc(), { maximumFractionDigits: 2, minimumFractionDigits: 2 }).format(R.rho) });
    // The tracts
    $('tbl-h').textContent = say('tableHeading', { n });
    $('tbl').replaceChildren(
      el('caption', { text: say('tableCaption') }),
      el('thead', null, el('tr', null, ...[['colTract'], ['colNeighborhood'], ['colPeople', 'num'], ['colDcvi', 'num'], ['colGeneral', 'num'], ['colDisabled', 'num'], ['colCooling', 'num']].map(([k, c]) => el('th', { scope: 'col', class: c || '', text: say(k) })))),
      el('tbody', null, ...R.missed.map((t) => el('tr', null,
        el('th', { scope: 'row', text: t.tract.replace('Census Tract ', '') }),
        el('td', { text: t.neighborhood || '' }),
        el('td', { class: 'num', text: n0(t.population) }),
        el('td', { class: 'num tier', text: `${n1(t.dcvi)} (${say('tier_' + t.dcviTier)})` }),
        el('td', { class: 'num tier', text: `${n1(t.cbi)} (${say('tier_' + t.cbiTier)})` }),
        el('td', { class: 'num', text: fmt('pct_any_disability', t.pct_any_disability) }),
        el('td', { class: 'num', text: fmt('cooling_km', t.cooling_km) }),
      ))),
    );
    $('reverse').textContent = say('reverse', { n: R.reverse.length, pop: n0(R.reversePopulation) });
    $('method3').textContent = say('method3', { total: R.tracts.length });
  }

  $('lang').addEventListener('click', () => { lang = lang === 'en' ? 'es' : 'en'; try { localStorage.setItem('dc.lang', lang); } catch (e) { /* fine */ } render(); $('lang').focus(); });
  applyStatic();
  Promise.all([fetch(CBI_URL).then((r) => { if (!r.ok) throw 0; return r.json(); }), fetch(DCVI_URL).then((r) => { if (!r.ok) throw 0; return r.text(); })])
    .then(([cbi, csv]) => { R = core.compare(cbi.tracts, core.parseCSV(csv)); render(); })
    .catch(() => { $('status').textContent = say('loadError'); });
})();
