# Disability Climate Vulnerability Index (DCVI)

Python pipeline and policy framework scoring Philadelphia census tracts by disability prevalence, climate hazard exposure, and adaptive capacity. Outputs are data files and docs, plus one static page (`index.html` + `site/`, GitHub Pages from `main`) comparing the DCVI with the Climate Burden Index.

## Commands
- `python3 -m unittest discover tests -v`: run after every change.
- `python3 scripts/build_dcvi.py`: rebuild `data/dcvi-philadelphia.csv`, `data/dcvi-philadelphia.json`, and `docs/findings_philadelphia.md` from the committed snapshots in `data/raw/` (no network).
- `cd burden && python3 -m unittest discover tests -v`: Climate Burden Index tests. `cd burden && python3 scripts/build_scores.py` rebuilds `burden/data/cbi-philadelphia.json` offline.
- `python3 scripts/fetch_sources.py`: re-download sources (needs network). The `fetch-data` workflow runs it on a schedule and commits results, so pull before you push.

## Rules
- `burden/` is the Climate Burden Index (its own repo until December 2026). The two indexes stay separate: never mix their inputs, weights or scores. A change to its weights or method needs a matching update to `burden/methodology.md` and a test. `fetch-burden-data` refreshes it quarterly.
- Comparison page: logic in `site/core.js` (pure, tested), DOM in `site/app.js`, every string in `site/i18n.js` in English and Spanish. It reads `data/dcvi-philadelphia.csv` and `burden/data/cbi-philadelphia.json`; never hard-code a number on the page. Compare within-city ranks, never raw scores (the two indexes use different reference groups). Text colors only from the computed pairs in `site/styles.css`; `--accent` is for marks, never text. Run `node --test site/tests/*.test.js` and `node .github/a11y/axe-check.mjs` after changes.
- The formula and weights in `build_dcvi.py` must match the README methodology. Change both together, with a test.
- Never invent or hand-edit a score, a hospital, or a cooling site. Inputs come from `data/raw/` and `config/receiving_hospitals.csv`, each with a cited source.
- Use identity-first language: "Disabled people", "Disabled residents". Census variable names stay as published.
- `docs/policy_brief_draft.md` is a draft for policymakers: every statistic needs a citation.
- Don't commit `__pycache__/` (it's in `.gitignore`).
