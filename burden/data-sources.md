# Data Sources

All data used in the Climate Burden Index is public, federally produced, and free to access. No proprietary datasets. No paywalls. No API keys.

Version 1.1 (November 2026) covers **Philadelphia County, PA**. Every Philadelphia tract is ranked against every U.S. census tract with residents (82,744 tracts), so scores are national percentiles, as the methodology requires.

The pipeline is `scripts/fetch_sources.py` (download) and `scripts/build_scores.py` (scoring). The **Fetch source data** GitHub workflow runs both every quarter and on demand from the Actions tab.

-----

## 1. CDC/ATSDR Environmental Justice Index (EJI) 2024

- **Service:** `https://onemap.cdc.gov/onemapservices/rest/services/EJI/EJI_2024_Data_Service/MapServer/0` (CDC's official map service; queried per state)
- **Documentation:** <https://www.atsdr.cdc.gov/place-health/php/eji/>
- **Geography:** 2020 U.S. census tracts, continental U.S.
- **Fields used** (`EPL_` fields are national percentile ranks from 0 to 1):

|Field|Meaning|CBI component|
|---|---|---|
|`EPL_NEHD`|Extreme heat days (annual mean, 2018–2022, CDC Environmental Public Health Tracking Network)|Heat Exposure|
|`EPL_HOUAGE`|Older housing stock (proxy for poor thermal performance)|Heat Exposure|
|`EPL_RFLD`, `EPL_CFLD`|Recorded riverine and coastal floods per year (1996–2019, from FEMA's National Risk Index)|Flood Risk (the higher of the two)|
|`EPL_OZONE`|Ozone|Air Quality|
|`EPL_DSLPM`|Diesel particulate matter|Air Quality|
|`EPL_PM`|PM2.5|Air Quality, **only when `E_PM` is above 0**|
|`E_DISABL`, `E_MINRTY`, `E_POV200`|% Disabled, % people of color, % below 200% of poverty|Equity audits only (not scored)|

- **Known issue:** EJI 2024 reports PM2.5 as 0 for every Philadelphia tract, which can't be a real reading. The pipeline treats a PM2.5 value of 0 as missing, so Philadelphia's air quality component uses ozone and diesel PM.

-----

## 2. CDC/ATSDR Social Vulnerability Index (SVI) 2022

- **Service:** `https://onemap.cdc.gov/onemapservices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/MapServer/2` (U.S. tract layer; national rankings)
- **Documentation:** <https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html>
- **Fields used:**

|Field|Meaning|CBI component|
|---|---|---|
|`RPL_THEMES`|Overall SVI national percentile|Social Vulnerability|
|`EPL_HBURD`|Housing cost burden|Housing Instability|
|`EPL_CROWD`|Crowded housing (more people than rooms)|Housing Instability|
|`E_TOTPOP`|Total population|Tracts with no residents are not scored|

- **Notes:** `-999` means no data and is treated as missing.

-----

## 3. U.S. Census Bureau 2020 ZCTA-to-tract relationship file

- **URL:** <https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tract20_natl.txt>
- **Used for:** matching ZIP codes (ZIP Code Tabulation Areas) to census tracts. A ZIP code's summary score is the population-weighted average of its tracts, weighted by the share of each tract's land area inside the ZIP.

-----

## 4. Philadelphia neighborhood boundaries

- **Source:** OpenDataPhilly, Philadelphia Neighborhoods, Abaca Labs (formerly Azavea), CC BY 4.0. See `data/raw/LICENSE-neighborhoods.txt`.
- **Used for:** labeling each tract with the neighborhood its center falls in.

-----

## Sources replaced since version 1.0

|v1.0 source|What happened|v1.1 replacement|
|---|---|---|
|EPA EJScreen (air quality)|EPA removed EJScreen from its website on February 5, 2025.|EJI 2024 ozone and diesel PM, from the same EPA source data|
|FEMA NFHL + First Street (flood)|NFHL is parcel-level and needs GIS processing; First Street is not freely licensed.|EJI 2024 flood frequency, from FEMA's National Risk Index|
|CDC PLACES + NOAA Heat Watch (heat)|NOAA Heat Watch covers selected cities only.|EJI 2024 extreme heat days and housing age|
|HUD CHAS (housing)|Requires separate download and tract crosswalk.|SVI 2022 housing cost burden and crowding|

FEMA's National Risk Index download server refused requests from the build machine (HTTP 403) in November 2026, which is another reason the pipeline reads FEMA's flood measures through the EJI.

-----

## Data not yet incorporated

- **Urban heat island intensity.** Extreme heat days come from county-scale climate data, so heat exposure varies little within Philadelphia. The City's Heat Vulnerability Index or satellite land-surface temperature would capture block-to-block differences, but neither is national.
- **Mapped floodplain share.** The share of each tract inside FEMA's Special Flood Hazard Area would sharpen the flood component.
- **Tree canopy, drinking water quality, wildfire smoke transport.**

## License note

The federal datasets listed on this page are in the public domain. The methodology, composite scoring pipeline, and documentation in this repository are original work, covered by the [MIT License](../LICENSE).
