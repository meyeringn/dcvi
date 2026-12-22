
# 🌡️ Climate Burden Index

> **This index moved.** It lived at `meyeringn/climate-burden-index` until December 2026. It now lives here, in `burden/`, next to the Disability Climate Vulnerability Index it's compared with. Scores and method didn't change.

[![Tests](https://github.com/meyeringn/dcvi/actions/workflows/tests.yml/badge.svg)](https://github.com/meyeringn/dcvi/actions/workflows/tests.yml)

### A composite equity score measuring cumulative climate vulnerability

### for U.S. Census tracts — starting with every tract in Philadelphia. Open, reproducible, and built to be used.

[![Data: Federal Public Domain](https://img.shields.io/badge/Data-Federal%20Public%20Domain-green.svg)](data-sources.md)
[![Methodology: Open](https://img.shields.io/badge/Methodology-Fully%20Documented-orange.svg)](methodology.md)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](notebooks/)
[![GitHub Pages](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-blueviolet)](https://meyeringn.github.io/dcvi/burden/)

**[Live Lookup Tool](https://meyeringn.github.io/dcvi/burden/) · [Methodology](methodology.md) · [Policy Uses](policy-uses.md) · [Data Sources](data-sources.md)**

</div>

[![Share card for the Climate Burden Index: one open score for all 388 Philadelphia census tracts with residents, split into five burden tiers.](og-image.png)](https://meyeringn.github.io/dcvi/burden/)

-----

> **Status (v1.1, November 2026):** real scores for all 388 Philadelphia census tracts with residents, each ranked against 82,744 U.S. tracts. Built from CDC/ATSDR EJI 2024 and SVI 2022 by an automated pipeline that refreshes every quarter. Other cities are next.

## What is the Climate Burden Index?

A neighborhood’s climate risk is never just about weather.

It’s about who lives there, what resources they have, whether they can evacuate, whether their building will flood, what the air is like on a bad day, and whether they’ll be able to recover when something goes wrong.

The **Climate Burden Index (CBI)** is an open-source composite score that makes this compounded reality legible. It combines five federally-sourced datasets into a single 0–100 score for every U.S. Census tract — where 100 means highest cumulative climate burden.

**This is not a dashboard. It’s a methodology. Fork it, weight it for your city, and use it.**

-----

## The Five Variables

|Variable              |Weight |Source           |Why It’s Here                                                      |
|----------------------|-------|-----------------|-------------------------------------------------------------------|
|🏘️ Social Vulnerability|**25%**|CDC/ATSDR SVI 2022|Adaptive capacity determines outcomes more than exposure alone     |
|🌡️ Heat Exposure       |**22%**|CDC EJI 2024: heat days + housing age|Deadliest U.S. climate hazard; Disabled and elderly most at risk   |
|🌊 Flood Risk          |**20%**|CDC EJI 2024 (FEMA NRI flood frequency)|Rapidly worsening; FEMA maps underestimate risk in low-income areas|
|💨 Air Quality         |**18%**|CDC EJI 2024: ozone + diesel PM|Industrial siting discrimination is most documented here           |
|🏠 Housing Instability |**15%**|CDC/ATSDR SVI 2022: cost burden + crowding|Determines whether communities can recover, not just survive       |

All variables are nationally normalized to percentile scores before weighting. Weights sum to 100%.

-----

## Score Interpretation

|Score |Tier          |Meaning                                        |
|------|--------------|-----------------------------------------------|
|80–100|🔴 **Critical**|Top quintile national climate burden           |
|60–79 |🟠 **High**    |Significantly above-average cumulative burden  |
|40–59 |🟡 **Elevated**|Moderate burden with multiple risk factors     |
|20–39 |🟢 **Moderate**|Below-average burden, some risk factors present|
|0–19  |⚪ **Lower**   |Lowest quintile national climate burden        |

**Plain-language example:** A CBI score of 78 means: *“This neighborhood carries more cumulative climate burden than 78% of U.S. Census tracts — driven primarily by flood risk and housing instability.”*

-----

## Equity Framework

This index is not politically neutral.

It is built on the documented reality that communities of color, low-income communities, Disabled communities, and communities with limited English proficiency bear disproportionate climate burdens they did not create. Every weight decision, variable selection, and validation step reflects that baseline.

The Social Vulnerability Index — weighted highest at 25% — explicitly includes **Disability status** as a component variable. This index treats Disabled communities as a primary equity concern, not a footnote. See [METHODOLOGY.md](methodology.md) for the full rationale.

**Equity Validation (Philadelphia, v1.1):** tracts above the city median for Disabled residents score 18 points higher than the rest; for residents of color, 20 points higher; for households below 200% of poverty, 23 points higher. These audits run as automated tests (`tests/test_scores.py`) every time the data is rebuilt.

-----

## Repository Structure

```
burden/
├── index.html                       ← Live lookup tool (GitHub Pages)
├── methodology.md                   ← Variable rationale, weighting, validation, limitations
├── data-sources.md                  ← Every source, field and known issue
├── policy-uses.md · contributing.md · about-the-author.md
├── scripts/
│   ├── fetch_sources.py             ← Downloads CDC and Census data (runs on GitHub Actions)
│   └── build_scores.py              ← Ranks, weights and scores every tract
├── data/
│   ├── cbi-philadelphia.json        ← Scores for every Philadelphia tract and ZIP code
│   ├── national-reference.json      ← National quantiles used for ranking
│   └── raw/                         ← Philadelphia source snapshots + fetch log
├── tests/test_scores.py             ← Math, data and equity-audit tests
├── notebooks/                       ← v1.0 design notebooks (superseded by scripts/)
└── .github/workflows/               ← Quarterly data refresh and tests
```

-----

## Quick Start

```bash
git clone https://github.com/meyeringn/dcvi.git
cd dcvi/burden

# Rebuild Philadelphia's scores from the committed snapshots (Python 3.10+, no packages needed)
python3 scripts/build_scores.py

# Run the tests, including the equity audits
python3 -m unittest discover tests

# Re-download everything from CDC and the Census Bureau (about 3 minutes)
python3 scripts/fetch_sources.py fetch && python3 scripts/build_scores.py
```

Join `data/cbi-philadelphia.json` to any map using the 11-digit census tract code.

-----

## Live Lookup Tool

The [GitHub Pages site](https://meyeringn.github.io/dcvi/burden/) lets you:

- Enter a Philadelphia ZIP code to see every census tract in it, highest burden first
- See each tract's score, tier and five-component breakdown
- See the component ranked highest nationally, and the one that sets the tract apart within Philadelphia

-----

## How to Cite

```
Meyering, N. (2026). Climate Burden Index: A Composite Equity Score for U.S. Census Tracts (v1.0).
GitHub. https://github.com/meyeringn/dcvi/tree/main/burden
```

-----

## Contributing

We want:

- **Methodology challenges** — If you think a weight is wrong, say so with evidence
- **City additions** — Run the pipeline for your city and submit a PR
- **Community review** — Frontline advocates who know their neighborhood’s climate burden from lived experience
- **Disability expertise** — Emergency management, accessible housing, and infrastructure domains where this index may miss important variables

See <CONTRIBUTING.md>.

-----

## Part of the “Vibe Coding for Climate Action” Portfolio

|Tool                           |Description                                                    |
|-------------------------------|---------------------------------------------------------------|
|🌡️ **Climate Burden Index**     |This repo — composite equity score for U.S. Census tracts      |
|🌿 **CanopyWatch**              |Tree canopy equity dashboard for 36 Philadelphia neighborhoods |
|⚡ **VitalGrid**                |Power outage vulnerability mapping for Philadelphia            |
|🌊 **FloodRisk Philly**         |Flood risk lookup for Philadelphia renters                     |
|🚌 **Transit Carbon Calculator**|Emissions comparison across 11 PA transit agencies             |
|🤖 **SustAInable**              |XGBoost heat illness risk prediction by ZIP code               |
|♿ **UpLift**                   |Predictive maintenance for transit accessibility infrastructure|

-----

<div align="center">

*Built in Philadelphia. Built for everywhere.*  
*[github.com/meyeringn](https://github.com/meyeringn) · [LinkedIn](https://linkedin.com/in/nickmeyering)*

</div>