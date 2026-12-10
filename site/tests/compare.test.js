// Run: node --test site/tests/*.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const core = require('../core.js');

const ROOT = path.join(__dirname, '..', '..');

test('city ranks run 0 to 1 and ties share a rank', () => {
  assert.deepEqual(core.cityRanks([10, 20, 30]), [0, 0.5, 1]);
  const r = core.cityRanks([5, 5, 9, 1]);
  assert.equal(r[0], r[1]);
  assert.equal(r[3], 0);
  assert.equal(r[2], 1);
});

test('spearman of identical ranks is 1, of reversed ranks is -1', () => {
  assert.equal(Math.round(core.spearman([0, 0.5, 1], [0, 0.5, 1]) * 100), 100);
  assert.equal(Math.round(core.spearman([0, 0.5, 1], [1, 0.5, 0]) * 100), -100);
});

test('a tract is "missed" only when it is top quarter on the DCVI and bottom half on the general index', () => {
  const cbi = {}, dcvi = [];
  for (let i = 0; i < 8; i++) {
    const g = String(i);
    cbi[g] = { score: [10, 20, 30, 40, 50, 60, 70, 80][i], tier: 'x' };
    dcvi.push({ geoid: g, tract: 't' + i, neighborhood: '', population: '100', dcvi: String([10, 20, 30, 90, 50, 60, 70, 15][i]), tier: 'y' });
  }
  const r = core.compare(cbi, dcvi);
  assert.deepEqual(r.missed.map((t) => t.geoid), ['3']); // DCVI 90 (highest), general index 40 (bottom half)
  assert.equal(r.missedPopulation, 100);
});

test('tracts missing a score on either index are left out, never filled in', () => {
  const r = core.compare({ a: { score: null }, b: { score: 50 } }, [{ geoid: 'a', dcvi: '80' }, { geoid: 'b', dcvi: '' }, { geoid: 'c', dcvi: '70' }]);
  assert.equal(r.tracts.length, 0);
  assert.equal(r.dropped, 3);
});

test('the real data joins cleanly when the Climate Burden Index file is available', (t) => {
  const cbiPath = process.env.CBI_JSON;
  if (!cbiPath || !fs.existsSync(cbiPath)) return t.skip('set CBI_JSON to a copy of cbi-philadelphia.json to run');
  const cbi = JSON.parse(fs.readFileSync(cbiPath, 'utf8')).tracts;
  const dcvi = core.parseCSV(fs.readFileSync(path.join(ROOT, 'data', 'dcvi-philadelphia.csv'), 'utf8'));
  const r = core.compare(cbi, dcvi);
  assert.ok(r.tracts.length > 300);
  for (const m of r.missed) { assert.ok(m.dcviRank >= 0.75); assert.ok(m.cbiRank < 0.5); }
});

test('every English string has a Spanish string, with the same {placeholders}', () => {
  const I = new Function(fs.readFileSync(path.join(__dirname, '..', 'i18n.js'), 'utf8') + '; return DC_I18N;')();
  assert.deepEqual(Object.keys(I.en).sort(), Object.keys(I.es).sort());
  const ph = (s) => (s.match(/\{\w+\}/g) || []).sort().join();
  for (const k of Object.keys(I.en)) assert.equal(ph(I.en[k]), ph(I.es[k]), k);
});

test('identity-first language and no em dashes in interface copy', () => {
  const copy = fs.readFileSync(path.join(__dirname, '..', 'i18n.js'), 'utf8') + fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  assert.ok(!/people with disabilities|personas con discapacidad/i.test(copy));
  assert.ok(!copy.includes('—'));
});
