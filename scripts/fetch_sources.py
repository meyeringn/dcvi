"""Download the DCVI's source data for Philadelphia. Runs on GitHub Actions.

Standard library only. Writes small Philadelphia snapshots to data/raw/ (committed)
and logs every step to data/raw/fetch-log.txt.

Sources
  ACS 2020-2024 5-year, Census Bureau table-based summary files (no API key):
    B18101 disability status, B18105 ambulatory, B18106 self-care,
    B18107 independent living, C18130 disability by poverty.
    Percentages are computed for every U.S. tract and saved as national
    quantiles, so Philadelphia can be ranked nationally.
  FEMA National Risk Index, census tracts (FEMA's ArcGIS Online service)
  CDC/ATSDR EJI 2024 and SVI 2022 (national percentile fields; tract centroids)
  City of Philadelphia: Warming_Cooling_Sites_pub and Hospitals (maps.phl.data)
"""
import bisect, csv, io, json, sys, time, urllib.parse, urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
LOG = RAW / "fetch-log.txt"
UA = {"User-Agent": "dcvi (github.com/meyeringn/dcvi)"}
COUNTY = "42101"

SF = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/"
SHELLS = SF + "documentation/ACS20245YR_Table_Shells.txt"
TABLES = {"b18101": "any", "b18105": "ambulatory", "b18106": "selfcare", "b18107": "indliving", "c18130": "dispov"}
NRI = "https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Census_Tracts/FeatureServer/0"
EJI = "https://onemap.cdc.gov/onemapservices/rest/services/EJI/EJI_2024_Data_Service/MapServer/0"
SVI = "https://onemap.cdc.gov/onemapservices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/MapServer/2"
CITY = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/"
CITY_LAYERS = {"cooling_sites": "Warming_Cooling_Sites_pub", "hospitals": "Hospitals", "libraries": "library_locations"}
# CMS Hospital General Information (Care Compare), filtered to Philadelphia.
CMS = "https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0"


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def open_url(url, timeout=300):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)


def get_json(url):
    with open_url(url, 120) as r:
        return json.loads(r.read().decode("utf-8"))


def step(name, fn):
    try:
        fn()
    except Exception as e:
        log(f"FAIL {name}: {type(e).__name__}: {e}")


def query(base, where, fields="*", geometry=False, order=None):
    feats, offset = [], 0
    while True:
        p = {"where": where, "outFields": fields, "f": "json", "returnGeometry": "true" if geometry else "false",
             "resultOffset": str(offset), "resultRecordCount": "1000"}
        if order:
            p["orderByFields"] = order
        if geometry:
            p.update({"outSR": "4326", "geometryPrecision": "5"})
        d = get_json(f"{base}/query?" + urllib.parse.urlencode(p))
        if "error" in d:
            raise RuntimeError(json.dumps(d["error"])[:300])
        page = d.get("features", [])
        feats += page
        if not page or not d.get("exceededTransferLimit"):
            return feats
        offset += len(page)


def save(name, obj):
    (RAW / name).write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")


# ── ACS summary files ────────────────────────────────────────────────────

def read_shells():
    """Return {table: [(uid, indent, label), ...]} for the five tables."""
    want = {t.upper() for t in TABLES}
    out = {}
    with open_url(SHELLS) as r:
        text = io.TextIOWrapper(r, encoding="latin-1")
        first = text.readline().rstrip("\n")
        delim = "|" if first.count("|") > first.count("\t") else "\t"
        header = first.split(delim)
        idx = {h.strip().lower(): i for i, h in enumerate(header)}
        log(f"shell columns: {header}")
        ti = idx.get("table id", 0)
        ui = next(i for h, i in idx.items() if "unique" in h)
        li = next(i for h, i in idx.items() if h == "label" or h == "stub")
        ii = next((i for h, i in idx.items() if "indent" in h), None)
        for line in text:
            parts = line.rstrip("\n").split(delim)
            if len(parts) <= max(ti, ui, li) or parts[ti].strip() not in want:
                continue
            label = parts[li].strip()
            indent = int(parts[ii]) if ii is not None and parts[ii].strip().isdigit() else None
            out.setdefault(parts[ti].strip(), []).append((parts[ui].strip(), indent, label))
    return out


def classify(table, shells):
    """Map each estimate column (e.g. B18105_E004) to a role used for the percentage."""
    rows = shells[table.upper()]
    roles, parent_disab = {}, None
    for uid, indent, label in rows:
        if "_" not in uid:
            continue
        col = uid.replace("_", "_E", 1)
        lab = label.rstrip(":").strip().lower()
        if table == "c18130":
            if lab.startswith("with a disability"):
                parent_disab = True
            elif lab.startswith("no disability"):
                parent_disab = False
            elif parent_disab and "below poverty" in lab:
                roles[col] = "num"
            if parent_disab and lab.startswith("with a disability"):
                roles[col] = "den"
        elif table == "b18101":
            if uid.endswith("_001"):
                roles[col] = "den"
            elif lab.startswith("with a disability"):
                roles[col] = "num"
        else:
            if lab.startswith("with a"):
                roles[col] = "num"
            elif lab.startswith("no "):
                roles[col] = "no"
    return roles


def acs_table(table, roles):
    """Stream one national summary file; return {tract_geoid: percent} for every U.S. tract."""
    url = f"{SF}data/5YRData/acsdt5y2024-{table}.dat"
    out = {}
    with open_url(url, 900) as r:
        text = io.TextIOWrapper(r, encoding="utf-8")
        header = text.readline().rstrip("\n").split("|")
        cols = {h: i for i, h in enumerate(header)}
        num = [cols[c] for c, role in roles.items() if role == "num" and c in cols]
        den = [cols[c] for c, role in roles.items() if role == "den" and c in cols]
        no = [cols[c] for c, role in roles.items() if role == "no" and c in cols]
        if not num or not (den or no):
            raise RuntimeError(f"{table}: no matching columns (num {len(num)}, den {len(den)}, no {len(no)})")
        gi = cols.get("GEO_ID", 0)
        for line in text:
            p = line.rstrip("\n").split("|")
            g = p[gi]
            if not g.startswith("1400000US"):
                continue
            def s(ix):
                t = 0.0
                for i in ix:
                    try:
                        t += float(p[i])
                    except ValueError:
                        pass
                return t
            n = s(num)
            d = s(den) if den else n + s(no)
            out[g[9:]] = (100.0 * n / d) if d > 0 else None
    log(f"{table}: {len(out)} tracts, {len(num)} numerator cols, {len(den) or len(no)} denominator cols")
    return out


def quantiles(values, n=1001):
    s = sorted(v for v in values if v is not None)
    return [round(s[min(len(s) - 1, int(round(i * (len(s) - 1) / (n - 1))))], 4) for i in range(n)] if s else []


def fetch_acs():
    shells = read_shells()
    save("_acs-shells.json", shells)
    philly, reference = {}, {}
    for table, name in TABLES.items():
        try:
            roles = classify(table, shells)
            vals = acs_table(table, roles)
        except Exception as e:
            log(f"FAIL acs {table}: {type(e).__name__}: {e}")
            continue
        reference[name] = quantiles(vals.values())
        for g, v in vals.items():
            if g.startswith(COUNTY):
                philly.setdefault(g, {})[name] = None if v is None else round(v, 2)
    save("acs-philadelphia.json", {"source": "ACS 2020-2024 5-year, table-based summary files", "retrieved": time.strftime("%Y-%m-%d"), "tracts": philly})
    save("acs-national-quantiles.json", {"note": "1,001 quantiles of each percentage across all U.S. census tracts", "built": time.strftime("%Y-%m-%d"), "quantiles": reference})
    log(f"saved ACS for {len(philly)} Philadelphia tracts; national quantiles for {list(reference)}")


# ── Hazards, EJI/SVI, City sites ──────────────────────────────────────────

def fetch_nri():
    meta = get_json(NRI + "?f=json")
    names = [f["name"] for f in meta.get("fields", [])]
    keep = [n for n in names if n in ("TRACTFIPS", "STCOFIPS", "POPULATION", "NRI_VER") or
            any(n.startswith(p) and n.endswith(("_EALS", "_RISKS", "_EALR", "_RISKR")) for p in ("HWAV", "IFLD", "RFLD", "CFLD", "WFIR", "WNTW"))]
    feats = query(NRI, f"STCOFIPS='{COUNTY}'", ",".join(keep), order="TRACTFIPS")
    save("nri-philadelphia.json", {"source": NRI, "retrieved": time.strftime("%Y-%m-%d"), "fields": keep, "rows": [f["attributes"] for f in feats]})
    log(f"saved NRI for {len(feats)} tracts; fields {keep}")


def centroid(rings):
    best, best_a = None, 0.0
    for ring in rings:
        a = cx = cy = 0.0
        for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
            c = x1 * y2 - x2 * y1
            a += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
        if a and abs(a) > best_a:
            best_a, best = abs(a), [round(cx / (3 * a), 5), round(cy / (3 * a), 5)]
    return best


def fetch_cdc():
    eji = query(EJI, "STATEFP='42' AND COUNTYFP='101'", "GEOID,LOCATION,E_TOTPOP,E_DISABL,E_NOINT,EPL_NOINT,E_RENTER,EPL_RENTER,E_UNINSUR,EPL_UNINSUR", geometry=True, order="GEOID")
    rows = []
    for f in eji:
        a = f["attributes"]; a["centroid"] = centroid((f.get("geometry") or {}).get("rings", []))
        rows.append(a)
    svi = query(SVI, f"STCNTY='{COUNTY}'", "FIPS,E_TOTPOP,EP_NOVEH,EPL_NOVEH", order="FIPS")
    save("cdc-philadelphia.json", {"retrieved": time.strftime("%Y-%m-%d"), "eji2024": rows, "svi2022": [f["attributes"] for f in svi]})
    log(f"saved EJI {len(rows)} and SVI {len(svi)} Philadelphia tracts")


def fetch_city():
    for name, svc in CITY_LAYERS.items():
        def run(name=name, svc=svc):
            base = CITY + svc + "/FeatureServer"
            layers = get_json(base + "?f=json").get("layers", [])
            out = []
            for lyr in layers:
                feats = query(f"{base}/{lyr['id']}", "1=1", "*", geometry=True)
                for f in feats:
                    g = f.get("geometry") or {}
                    pt = [g.get("x"), g.get("y")] if "x" in g else centroid(g.get("rings", []))
                    out.append({"layer": lyr.get("name"), "point": pt, "attributes": f["attributes"]})
            save(f"city-{name}.json", {"source": base, "retrieved": time.strftime("%Y-%m-%d"), "features": out})
            log(f"saved {len(out)} {name} from {len(layers)} layer(s)")
        step(f"city {name}", run)


def fetch_cms():
    rows, offset = [], 0
    while True:
        q = {"conditions[0][property]": "citytown", "conditions[0][value]": "PHILADELPHIA", "conditions[0][operator]": "=",
             "conditions[1][property]": "state", "conditions[1][value]": "PA", "conditions[1][operator]": "=",
             "limit": "200", "offset": str(offset)}
        d = get_json(CMS + "?" + urllib.parse.urlencode(q))
        page = d.get("results", [])
        rows += page
        if len(page) < 200:
            break
        offset += 200
    keep = ["facility_id", "facility_name", "address", "citytown", "zip_code", "hospital_type", "emergency_services"]
    save("cms-hospitals-philadelphia.json", {"source": CMS, "retrieved": time.strftime("%Y-%m-%d"),
                                             "rows": [{k: r.get(k) for k in keep} for r in rows]})
    log(f"saved {len(rows)} CMS hospitals in Philadelphia ({sum(1 for r in rows if (r.get('emergency_services') or '').lower() == 'yes')} with emergency services)")


HOSPITALS = Path(__file__).resolve().parent.parent / "config" / "receiving_hospitals.csv"
GEOCODER = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
ZCTA_REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tract20_natl.txt"


def fetch_hospitals():
    """Geocode the City EMS receiving-hospital list with the Census geocoder."""
    out = []
    for row in csv.DictReader(HOSPITALS.open(encoding="utf-8")):
        q = urllib.parse.urlencode({"address": row["address"], "benchmark": "Public_AR_Current", "format": "json"})
        m = get_json(f"{GEOCODER}?{q}").get("result", {}).get("addressMatches", [])
        pt = [round(m[0]["coordinates"]["x"], 5), round(m[0]["coordinates"]["y"], 5)] if m else None
        out.append(dict(row, point=pt, matched=m[0]["matchedAddress"] if m else None))
        if not m:
            log(f"  no geocode match: {row['address']}")
    save("receiving-hospitals.json", {"source": "City of Philadelphia EMS, Philadelphia Receiving Hospitals Capabilities List (2026-03-03); geocoded with the U.S. Census Bureau geocoder",
                                      "retrieved": time.strftime("%Y-%m-%d"), "hospitals": out})
    log(f"geocoded {sum(1 for h in out if h['point'])} of {len(out)} receiving hospitals")


def fetch_zcta():
    keep = []
    with open_url(ZCTA_REL) as r:
        text = io.TextIOWrapper(r, encoding="utf-8-sig")
        header = text.readline().strip().split("|")
        gi, zi, ai = header.index("GEOID_TRACT_20"), header.index("GEOID_ZCTA5_20"), header.index("AREALAND_PART")
        for line in text:
            p = line.rstrip("\n").split("|")
            if p[gi].startswith(COUNTY) and p[zi]:
                keep.append(f"{p[zi]},{p[gi]},{p[ai]}")
    (RAW / "zcta-tract-philadelphia.csv").write_text("zcta,tract,land_area_part\n" + "\n".join(sorted(keep)) + "\n")
    log(f"saved {len(keep)} ZCTA-tract pairs")


if __name__ == "__main__":
    LOG.write_text("")
    log("=== start ===")
    step("nri", fetch_nri)
    step("cdc", fetch_cdc)
    fetch_city()
    step("cms", fetch_cms)
    step("hospitals", fetch_hospitals)
    step("zcta", fetch_zcta)
    step("acs", fetch_acs)
    log("=== end ===")
