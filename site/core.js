// "What a general climate index misses": pure logic, no DOM or network, tested with node --test.
// Joins the DCVI (this repo) with the Climate Burden Index (meyeringn/climate-burden-index) by
// census tract GEOID, ranks both within Philadelphia, and finds where they disagree.
//
// Why ranks: the Climate Burden Index scores tracts against the whole country, while the DCVI
// ranks within Philadelphia. Comparing where each tract stands inside the city is the fair test.
(function (root) {
  'use strict';

  function parseCSV(text) {
    const rows = []; let row = [], field = '', q = false;
    text = String(text).replace(/^﻿/, '');
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (q) { if (c === '"' && text[i + 1] === '"') { field += '"'; i++; } else if (c === '"') q = false; else field += c; continue; }
      if (c === '"') q = true; else if (c === ',') { row.push(field); field = ''; }
      else if (c === '\n') { row.push(field); rows.push(row); row = []; field = ''; } else if (c !== '\r') field += c;
    }
    if (field !== '' || row.length) { row.push(field); rows.push(row); }
    const [head, ...body] = rows.filter((r) => r.some((v) => v !== ''));
    return head ? body.map((r) => Object.fromEntries(head.map((h, k) => [h, r[k] ?? '']))) : [];
  }

  const num = (v) => (v === '' || v == null ? null : Number(v));

  // Fraction of the city ranked below each value: 0 = lowest in Philadelphia, 1 = highest.
  function cityRanks(values) {
    const order = values.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]);
    const out = new Array(values.length);
    // Ties share the average of their positions.
    for (let k = 0; k < order.length;) {
      let j = k; while (j + 1 < order.length && order[j + 1][0] === order[k][0]) j++;
      const r = (k + j) / 2 / (order.length - 1);
      for (let m = k; m <= j; m++) out[order[m][1]] = r;
      k = j + 1;
    }
    return out;
  }

  function spearman(a, b) {
    const n = a.length, ma = a.reduce((s, x) => s + x, 0) / n, mb = b.reduce((s, x) => s + x, 0) / n;
    let num_ = 0, da = 0, db = 0;
    for (let i = 0; i < n; i++) { num_ += (a[i] - ma) * (b[i] - mb); da += (a[i] - ma) ** 2; db += (b[i] - mb) ** 2; }
    return num_ / Math.sqrt(da * db);
  }

  function median(xs) {
    const s = xs.filter((x) => x != null && !Number.isNaN(x)).sort((a, b) => a - b);
    if (!s.length) return null;
    const m = Math.floor(s.length / 2);
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }

  const FIELDS = ['pct_any_disability', 'pct_ambulatory', 'pct_self_care', 'pct_disability_poverty', 'cooling_km', 'er_km'];

  // cbiTracts: the "tracts" object from cbi-philadelphia.json, keyed by GEOID.
  // dcviRows: parsed dcvi-philadelphia.csv.
  function compare(cbiTracts, dcviRows, opts = {}) {
    const top = opts.top ?? 0.75, bottom = opts.bottom ?? 0.5;
    const joined = [];
    for (const d of dcviRows) {
      const c = cbiTracts[d.geoid];
      const dv = num(d.dcvi);
      if (!c || c.score == null || dv == null) continue;
      const row = { geoid: d.geoid, tract: d.tract, neighborhood: d.neighborhood, population: num(d.population) || 0,
        cbi: c.score, cbiTier: c.tier, dcvi: dv, dcviTier: d.tier };
      for (const f of FIELDS) row[f] = num(d[f]);
      joined.push(row);
    }
    const rc = cityRanks(joined.map((r) => r.cbi)), rd = cityRanks(joined.map((r) => r.dcvi));
    joined.forEach((r, i) => { r.cbiRank = rc[i]; r.dcviRank = rd[i]; });
    const missed = joined.filter((r) => r.dcviRank >= top && r.cbiRank < bottom).sort((a, b) => b.dcvi - a.dcvi);
    const reverse = joined.filter((r) => r.cbiRank >= top && r.dcviRank < bottom);
    const medians = (list) => Object.fromEntries(FIELDS.map((f) => [f, median(list.map((r) => r[f]))]));
    const pop = (list) => list.reduce((s, r) => s + r.population, 0);
    return {
      tracts: joined, missed, reverse,
      rho: spearman(rc, rd),
      missedPopulation: pop(missed), reversePopulation: pop(reverse),
      missedMedians: medians(missed), cityMedians: medians(joined),
      dropped: dcviRows.length - joined.length,
    };
  }

  const api = { parseCSV, cityRanks, spearman, median, compare, FIELDS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.DCVICompare = api;
})(typeof window !== 'undefined' ? window : globalThis);
