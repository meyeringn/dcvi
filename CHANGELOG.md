# Changelog

Notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and each version matches a tag on [GitHub Releases](https://github.com/meyeringn/dcvi/releases).

## [Unreleased]

- Bring the Climate Burden Index into this repository as `burden/`, with its lookup page, data, pipeline and tests. Its scores and method are unchanged.
- Pin every GitHub Action to an exact commit, add an OpenSSF Scorecard check, a standard row of README badges, and this changelog.

## [v1.0.0] - 2026-12-11

Predicting which communities face compounded climate and disability vulnerability - so adaptation resources reach the people who need them most. XGBoost methodology. Seeking public health and municipal partners

Live: https://meyeringn.github.io/dcvi/

Changes merged through pull requests:
- Build the DCVI: real scores for every Philadelphia tract (v0.2) (#5, 2026-11-30)
- Add CITATION.cff (Cite this repository button, Zenodo-ready) (#7, 2026-12-10)
- Update GitHub Actions versions (Dependabot) (#6, 2026-12-10)
- Data workflow: run its push trigger on main only (#8, 2026-12-10)
- Add a live page: what a general climate index misses (#9, 2026-12-10)

Earlier work was committed straight to main; the commit history has every change. Known accessibility issues are tracked in ACCESSIBILITY.md.

Cite it:
Use Cite this repository on the repo page (from CITATION.cff).

[Unreleased]: https://github.com/meyeringn/dcvi/compare/v1.0.0...HEAD
[v1.0.0]: https://github.com/meyeringn/dcvi/releases/tag/v1.0.0
