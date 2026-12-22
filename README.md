# Disability Climate Vulnerability Index (DCVI)

[![Tests](https://github.com/meyeringn/dcvi/actions/workflows/tests.yml/badge.svg)](https://github.com/meyeringn/dcvi/actions/workflows/tests.yml) [![Accessibility check](https://github.com/meyeringn/dcvi/actions/workflows/accessibility.yml/badge.svg)](https://github.com/meyeringn/dcvi/actions/workflows/accessibility.yml) [![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/meyeringn/dcvi/badge)](https://scorecard.dev/viewer/?uri=github.com/meyeringn/dcvi) [![License](https://img.shields.io/github/license/meyeringn/dcvi)](LICENSE) [![Latest release](https://img.shields.io/github/v/release/meyeringn/dcvi?label=release)](https://github.com/meyeringn/dcvi/releases/latest)

> *Disabled people are among the most climate-vulnerable populations in the United States — yet almost no climate adaptation frameworks treat disability as a primary variable. This project aims to change that.*

[![Status](https://img.shields.io/badge/status-Philadelphia%20scores%20published-green)](https://github.com/meyeringn/dcvi)
[![Audience](https://img.shields.io/badge/audience-policy%20%26%20government-blue)](https://github.com/meyeringn/dcvi)

-----

## 🧭 What Is This?

The **Disability Climate Vulnerability Index (DCVI)** is an open-source policy framework and data methodology that cross-references **disability prevalence** with **climate hazard exposure** and **social vulnerability** at the U.S. census tract level.

The goal: give planners, policymakers, and climate equity advocates a replicable tool to identify which communities face compounded risk — where Disabled residents are most concentrated *and* most exposed to climate hazards — so that adaptation resources reach the people who need them most.

**Philadelphia, PA** serves as the primary case study.

-----

## 🔍 See it live: What a general climate index misses

[![A scatter chart of every Philadelphia census tract, ranked on a general climate index across and on the Disability Climate Vulnerability Index up. A shaded corner, high on the DCVI and low on the general index, holds a cluster of larger red dots, under the title: What a general climate index misses.](og-image.png)](https://meyeringn.github.io/dcvi/)

**[meyeringn.github.io/dcvi](https://meyeringn.github.io/dcvi/)** compares the DCVI with the [Climate Burden Index](https://meyeringn.github.io/dcvi/burden/), a general climate-vulnerability score built from CDC/ATSDR data, tract by tract. It ranks every Philadelphia tract within the city on both indexes and lists the tracts where they disagree most: top quarter on the DCVI, bottom half on the general index. Those tracts have more Disabled residents and are farther from cooling sites and emergency rooms than the city as a whole. The page recalculates everything from the two published datasets each time it loads, in English and Spanish. Code: `index.html` and `site/`; tests: `node --test site/tests/*.test.js`.

### The Climate Burden Index lives here too

**[Look up a ZIP code or tract](https://meyeringn.github.io/dcvi/burden/)** · [Method](burden/methodology.md) · [Data](burden/data/cbi-philadelphia.json) · [About](burden/README.md)

The Climate Burden Index used to have its own repository. It's the general index this page compares the DCVI with, so since December 2026 both live here: the DCVI in `data/` and `scripts/`, the Climate Burden Index in `burden/`. Each keeps its own method, pipeline and tests.

-----

## 🔥 The Problem

When Hurricane Katrina struck New Orleans in 2005, Disabled people died at disproportionate rates. When Texas experienced its 2021 grid failure, Disabled residents who depended on powered medical equipment were among the first to die. When extreme heat events strike cities, Disabled people — particularly those with mobility impairments, chronic illness, or limited access to transportation — face barriers to reaching cooling centers that their non-disabled neighbors do not.

Despite this, **most federal and municipal climate adaptation frameworks do not disaggregate vulnerability data by disability status.** CDC/ATSDR’s Social Vulnerability Index (SVI) includes a disability variable, but it is weighted equally among 15 other indicators — not surfaced as a priority dimension.

The DCVI treats disability as a **first-class variable** in climate vulnerability analysis.

-----

## 📐 Index Methodology

The DCVI scores each census tract on three dimensions, then produces a composite vulnerability score.

### Dimension 1: Disability Prevalence Score (DPS)

|Variable                                       |Source                             |Weight|
|-----------------------------------------------|-----------------------------------|------|
|% population with any disability               |ACS 5-Year Estimates (Table S1810) |30%   |
|% population with ambulatory difficulty        |ACS 5-Year Estimates (Table S1810) |15%   |
|% population with self-care difficulty         |ACS 5-Year Estimates (Table S1810) |10%   |
|% population with independent living difficulty|ACS 5-Year Estimates (Table S1810) |10%   |
|% disability population below poverty line     |ACS 5-Year Estimates (Table B18130)|35%   |

### Dimension 2: Climate Hazard Exposure Score (CHES)

|Variable                         |Source                       |Weight|
|---------------------------------|-----------------------------|------|
|Extreme heat expected annual loss|FEMA National Risk Index     |30%   |
|Flood expected annual loss       |FEMA National Risk Index     |25%   |
|Wildfire risk rating             |FEMA National Risk Index     |10%   |
|Winter storm risk rating         |FEMA National Risk Index     |10%   |
|Urban Heat Island intensity      |EPA EnviroAtlas / Landsat LST|25%   |

### Dimension 3: Adaptive Capacity Score (ACS) *(inverse — higher = more vulnerable)*

|Variable                                      |Source                       |Weight|
|----------------------------------------------|-----------------------------|------|
|% households without vehicle                  |ACS 5-Year Estimates         |20%   |
|Distance to nearest cooling center (km)       |Local government open data   |20%   |
|Distance to nearest emergency medical facility|CMS Provider Data            |20%   |
|Broadband access rate                         |FCC Broadband Data Collection|15%   |
|% rental housing (housing instability proxy)  |ACS 5-Year Estimates         |15%   |
|Healthcare coverage rate                      |ACS 5-Year Estimates         |10%   |

### How v0.2 builds each variable

|Dimension|Variable|Data actually used (v0.2)|
|---|---|---|
|DPS|Any disability, ambulatory, self-care, independent living|ACS 2020–2024 5-year, tables B18101, B18105, B18106, B18107 (Census summary files), ranked against every U.S. tract|
|DPS|Disabled residents below poverty|ACS 2020–2024, table C18130, ranked nationally|
|CHES|Heat wave and flood expected annual loss|FEMA National Risk Index scores (heat wave; the higher of inland and coastal flooding)|
|CHES|Wildfire and winter weather risk|FEMA National Risk Index risk scores|
|CHES|Urban Heat Island intensity|**Not yet included.** No national tract-level dataset is reachable by the pipeline yet, so the other four CHES weights are scaled up to sum to 100%.|
|ACS|No vehicle|CDC/ATSDR SVI 2022 national percentile|
|ACS|Distance to nearest cooling site|City of Philadelphia warming/cooling sites marked as cooling sites, plus all 54 Free Library branches; straight-line km from tract center, ranked within Philadelphia|
|ACS|Distance to nearest emergency department|The City EMS *Philadelphia Receiving Hospitals Capabilities List* (March 2026), adult hospitals only (pediatric-only and maternity hospitals excluded), including the four just outside the city line; ranked within Philadelphia|
|ACS|Broadband, renters, health coverage|CDC/ATSDR EJI 2024 national percentiles (no internet, renter households, uninsured)|

Every variable is a 0–100 percentile where higher means more vulnerable. See `docs/philly_methodology_notes.md` and `docs/findings_philadelphia.md`.

### Composite DCVI Score

```
DCVI = (DPS × 0.40) + (CHES × 0.35) + (ACS × 0.25)
```

Each dimension is a weighted average of 0–100 percentiles (national, except the two Philadelphia distance measures). Tracts are then classified:

|DCVI Score|Tier      |Interpretation                                                   |
|----------|----------|-----------------------------------------------------------------|
|80–100    |🔴 Critical|Highest compound risk; priority for climate adaptation investment|
|60–79     |🟠 High    |Significant compound risk; targeted intervention warranted       |
|40–59     |🟡 Moderate|Emerging risk; monitoring and planning recommended               |
|20–39     |🟢 Low     |Lower compound risk; standard planning applies                   |
|0–19      |⚪ Minimal |Lowest compound risk                                             |

-----

## 🏙️ Philadelphia Case Study

Philadelphia offers a high-stakes case study: it is one of the most rapidly warming cities on the East Coast, has a Disabled population of approximately **300,000 residents** (ACS 2022), and faces concentrated poverty and aging housing stock in the same neighborhoods where disability prevalence is highest.

Before any scores existed, the project predicted that these Philadelphia ZIP codes would be **Critical or High DCVI tier**. **The v0.2 scores confirm all four as High** (population-weighted DCVI: 19132: 71.8, 19133: 72.9, 19143: 67.2, 19134: 73.2):

- **19132** (North Philadelphia West) — high disability prevalence, elevated heat risk, low vehicle access
- **19133** (North Philadelphia East / Kensington) — high disability + poverty concentration, limited cooling infrastructure
- **19143** (Southwest Philadelphia / Kingsessing) — significant ambulatory disability, heat island intensity
- **19134** (Port Richmond / Fishtown North) — aging population, high renter concentration, flood exposure

### v0.2 results (November 2026)

All **388 Philadelphia census tracts with residents** are scored: 12 Critical, 242 High, 119 Moderate, 14 Low, 1 Minimal. The highest compound risk is in Penrose (Southwest Philadelphia), Elmwood, Juniata Park, Grays Ferry and West Parkside. The median tract is 1.7 km from the nearest adult emergency department; 44 tracts are more than 3 km away. Full tables: [`docs/findings_philadelphia.md`](docs/findings_philadelphia.md). Data: [`data/dcvi-philadelphia.csv`](data/dcvi-philadelphia.csv).

**Validation:** the ACS disability percentages match CDC's independent EJI estimates for the same tracts (correlation 0.88). Rebuilding from the committed snapshots reproduces every score exactly, and 10 automated tests check the math and the data.

-----

## 🌍 National Application

The DCVI methodology is designed to be **replicable at national scale** using publicly available federal datasets. Any municipality or researcher can apply this framework using:

- [U.S. Census Bureau American Community Survey](https://www.census.gov/programs-surveys/acs)
- [FEMA National Risk Index](https://hazards.fema.gov/nri/)
- [CDC/ATSDR Social Vulnerability Index](https://www.atsdr.cdc.gov/placeandhealth/svi/index.html)
- [EPA EnviroAtlas](https://www.epa.gov/enviroatlas)
- [CMS Medicare Provider Data](https://data.cms.gov/)

See `/docs/data_dictionary.md` for full variable definitions and download instructions.

-----

## 🔗 Related Projects

The DCVI Adaptive Capacity dimension feeds directly into the **ClimateReady Score** framework ([github.com/meyeringn/climateready-score](https://github.com/meyeringn/climateready-score)), which evaluates city-level climate preparedness across transit, housing, health, and equity dimensions. Philadelphia’s DCVI performance is a scored input in that rubric.

-----

## 📂 Repository Structure

```
dcvi/
├── README.md
├── scripts/
│   ├── fetch_sources.py          # Downloads Census, FEMA, CDC and City data (runs on GitHub Actions; no API keys)
│   └── build_dcvi.py             # Scores every tract and writes the findings page
├── config/receiving_hospitals.csv  # City EMS receiving-hospital list with addresses
├── data/
│   ├── dcvi-philadelphia.csv     # One row per tract: score, tier, dimensions, every input
│   ├── dcvi-philadelphia.json    # Same data plus ZIP code summaries
│   ├── raw/                      # Philadelphia source snapshots + fetch log
│   └── schema/                   # Original tract schema
├── docs/
│   ├── findings_philadelphia.md  # Generated results
│   ├── data_dictionary.md · philly_methodology_notes.md · policy_brief_draft.md
├── burden/                       # The Climate Burden Index: lookup page, scores, pipeline, tests
├── tests/test_dcvi.py
└── .github/workflows/            # Quarterly data refresh and tests
```

Rebuild offline: `python3 scripts/build_dcvi.py`. Re-download everything: `python3 scripts/fetch_sources.py && python3 scripts/build_dcvi.py`. Tests: `python3 -m unittest discover tests`.

-----

## 🤝 Contributing & Partnership

This project is actively seeking:

- **Transit agencies** with accessibility equipment and ridership data
- **Municipal OEMs / emergency management offices** with cooling center and resource data
- **Public health researchers** with heat illness hospitalization datasets
- **Climate equity organizations** interested in co-publishing findings

Open an issue or reach out via [LinkedIn](https://linkedin.com/in/nicolasmeyering).

-----

## 👤 About

Built by **Nicolas Meyering** — Disabled civic technologist, Chairman of the Philadelphia Mayor’s Commission on People with Disabilities, and 2026 graduate of the Equitech Futures Civic Tech Institute. This project emerged from coursework in the CTI and reflects a commitment to centering disability in climate justice conversations where it has historically been absent.

*“If your climate adaptation plan doesn’t mention disabled people, it isn’t finished.”*
