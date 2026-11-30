"""Build Disability Climate Vulnerability Index (DCVI) scores for Philadelphia tracts.

Implements the methodology in README.md:
  DCVI = 0.40 x DPS (Disability Prevalence) + 0.35 x CHES (Climate Hazard Exposure)
       + 0.25 x ACS (Adaptive Capacity, inverse: higher = more vulnerable)

Every variable becomes a 0-100 percentile (higher = more vulnerable):
  * national percentiles where the data is national (ACS disability measures,
    FEMA NRI scores, CDC/ATSDR EJI and SVI rankings)
  * Philadelphia percentiles for the two local distance measures (nearest cooling
    site, nearest adult emergency department), since those lists are City data

Inputs: data/raw/*.json written by scripts/fetch_sources.py (committed).
Outputs: data/dcvi-philadelphia.csv, data/dcvi-philadelphia.json and
         docs/findings_philadelphia.md. Rebuild offline: python3 scripts/build_dcvi.py
"""
import bisect, csv, json, math, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
VERSION = "0.2"

DIMENSIONS = {"DPS": 0.40, "CHES": 0.35, "ACS": 0.25}
DPS_WEIGHTS = {"any_disability": 0.30, "ambulatory": 0.15, "self_care": 0.10, "independent_living": 0.10, "disability_poverty": 0.35}
# Urban Heat Island intensity (25% in the methodology) has no national tract dataset
# the pipeline can reach yet, so the other CHES weights are scaled up to sum to 1.
CHES_SPEC = {"heat_eal": 0.30, "flood_eal": 0.25, "wildfire_risk": 0.10, "winter_risk": 0.10}
CHES_WEIGHTS = {k: v / sum(CHES_SPEC.values()) for k, v in CHES_SPEC.items()}
ACS_WEIGHTS = {"no_vehicle": 0.20, "cooling_distance": 0.20, "er_distance": 0.20, "no_internet": 0.15, "renters": 0.15, "uninsured": 0.10}
TIERS = [(80, "Critical"), (60, "High"), (40, "Moderate"), (20, "Low"), (0, "Minimal")]
LABELS = {
    "any_disability": "% with any disability", "ambulatory": "% with ambulatory difficulty", "self_care": "% with self-care difficulty",
    "independent_living": "% with independent living difficulty", "disability_poverty": "% of Disabled residents below poverty",
    "heat_eal": "Heat wave expected annual loss (FEMA NRI)", "flood_eal": "Flood expected annual loss (FEMA NRI, inland or coastal)",
    "wildfire_risk": "Wildfire risk (FEMA NRI)", "winter_risk": "Winter weather risk (FEMA NRI)",
    "no_vehicle": "% households without a vehicle", "cooling_distance": "Distance to nearest cooling site",
    "er_distance": "Distance to nearest adult emergency department", "no_internet": "% without internet",
    "renters": "% renter households", "uninsured": "% without health insurance",
}


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if v < 0 or math.isnan(v) else v


def pct_rank(x, q):
    """Percent of reference values strictly below x (0-100)."""
    if x is None or not q:
        return None
    return 100.0 * bisect.bisect_left(q, x) / len(q)


def local_rank(values):
    """Philadelphia percentile (0-100) for each key, ties share the lower rank."""
    s = sorted(v for v in values.values() if v is not None)
    return {k: (None if v is None else 100.0 * bisect.bisect_left(s, v) / len(s)) for k, v in values.items()}


def weighted(parts, weights):
    if any(parts.get(k) is None for k in weights):
        return None
    return sum(weights[k] * parts[k] for k in weights)


def tier_for(score):
    return next(name for cut, name in TIERS if score >= cut)


def haversine_km(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def nearest_km(pt, sites):
    return round(min(haversine_km(pt, s) for s in sites), 3) if pt and sites else None


def load(name):
    return json.loads((RAW / name).read_text(encoding="utf-8"))


def cooling_sites():
    """City warming/cooling sites marked as cooling sites, plus every Free Library branch
    (the Health Department notes library branches are open and air-conditioned)."""
    pts = [f["point"] for f in load("city-cooling_sites.json")["features"]
           if str(f["attributes"].get("cooling_site") or "").strip().lower() == "yes" and f.get("point")]
    for f in load("city-libraries.json")["features"]:
        p = f.get("point")
        if p and all(haversine_km(p, q) > 0.05 for q in pts):
            pts.append(p)
    return pts


def emergency_departments():
    """City EMS receiving hospitals, adults: excludes pediatric-only and maternity hospitals."""
    hospitals = load("receiving-hospitals.json")["hospitals"]
    city = load("city-hospitals.json")["features"]
    def street(a):
        return " ".join(str(a).lower().replace(".", "").split()[:2])
    pts, missing = [], []
    for h in hospitals:
        if h["category"] != "general":
            continue
        p = h.get("point")
        if not p:  # fall back to the City hospital layer at the same street address
            want = street(h["address"].split(",")[0])
            p = next((f["point"] for f in city if street(f["attributes"].get("street_address", "")) == want), None)
        (pts if p else missing).append(p or h["name"])
    return pts, missing


def point_in_ring(x, y, ring):
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def neighborhood_finder():
    path = RAW / "neighborhoods.geojson"
    feats = json.loads(path.read_text())["features"] if path.exists() else []
    def find(pt):
        if not pt:
            return None
        for f in feats:
            g = f["geometry"]
            for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
                if point_in_ring(pt[0], pt[1], poly[0]) and not any(point_in_ring(pt[0], pt[1], h) for h in poly[1:]):
                    return f["properties"].get("name")
        return None
    return find


def write_findings(doc):
    T = doc["tracts"]
    sc = sorted((t for t in T.values() if t.get("dcvi") is not None), key=lambda t: -t["dcvi"])
    tiers = {name: sum(1 for t in sc if t["tier"] == name) for _, name in TIERS}
    def place(t):
        return f"{t['neighborhood']} ({t['tract']})" if t.get("neighborhood") else t["tract"]
    med = lambda xs: sorted(xs)[len(xs) // 2]
    L = [f"# DCVI Findings: Philadelphia (v{doc['version']}, built {doc['built']})", "",
         "_This page is generated by `scripts/build_dcvi.py` every time the data is rebuilt._", "",
         f"**{len(sc)} census tracts with residents scored.** "
         + ", ".join(f"{n}: {c}" for n, c in tiers.items()) + ".", "",
         "## Highest compound risk", "", "|Rank|Place|DCVI|Tier|Disability (DPS)|Hazard (CHES)|Adaptive capacity (ACS)|",
         "|---|---|---|---|---|---|---|"]
    for i, t in enumerate(sc[:15], 1):
        L.append(f"|{i}|{place(t)}|{t['dcvi']}|{t['tier']}|{t['DPS']}|{t['CHES']}|{t['ACS']}|")
    L += ["", "## Checking the README's preliminary ZIP codes", "",
          "The README predicted these ZIP codes would be Critical or High. Population-weighted DCVI:", "",
          "|ZIP|Predicted|DCVI|Tier|", "|---|---|---|---|"]
    for z, label in [("19132", "North Philadelphia West"), ("19133", "North Philadelphia East / Kensington"),
                     ("19143", "Southwest Philadelphia / Kingsessing"), ("19134", "Port Richmond / Fishtown North")]:
        info = doc["zips"].get(z, {})
        L.append(f"|{z} ({label})|Critical or High|{info.get('weighted_dcvi')}|{info.get('tier')}|")
    er = [t["values"]["er_km"] for t in sc]; cool = [t["values"]["cooling_km"] for t in sc]
    far_er = [t for t in sc if t["values"]["er_km"] > 3]
    L += ["", "## Distance to help", "",
          f"- **Adult emergency departments** ({doc['adult_emergency_departments']} from the City EMS receiving-hospital list): median {med(er):.1f} km "
          f"from a tract's center, farthest {max(er):.1f} km. {len(far_er)} tracts are more than 3 km away.",
          f"- **Cooling sites** ({doc['cooling_sites']}: City cooling sites plus Free Library branches): median {med(cool):.1f} km, farthest {max(cool):.1f} km.",
          "", "Straight-line distance understates the trip for wheelchair users and other Disabled residents who depend on accessible transit."]
    (ROOT / "docs" / "findings_philadelphia.md").write_text("\n".join(L) + "\n")


def build():
    acs = load("acs-philadelphia.json")["tracts"]
    refq = load("acs-national-quantiles.json")["quantiles"]
    nri = {r["TRACTFIPS"]: r for r in load("nri-philadelphia.json")["rows"]}
    cdc = load("cdc-philadelphia.json")
    eji = {r["GEOID"]: r for r in cdc["eji2024"]}
    svi = {r["FIPS"]: r for r in cdc["svi2022"]}
    cool = cooling_sites()
    ers, er_missing = emergency_departments()
    hood = neighborhood_finder()

    acs_key = {"any_disability": "any", "ambulatory": "ambulatory", "self_care": "selfcare",
               "independent_living": "indliving", "disability_poverty": "dispov"}
    raw, dist = {}, {"cooling_distance": {}, "er_distance": {}}
    for g in sorted(eji):
        e, s, n, a = eji[g], svi.get(g, {}), nri.get(g, {}), acs.get(g, {})
        pop = int(num(s.get("E_TOTPOP")) or num(e.get("E_TOTPOP")) or 0)
        flood = [v for v in (num(n.get("IFLD_EALS")), num(n.get("CFLD_EALS"))) if v is not None]
        raw[g] = {
            "population": pop,
            "values": {k: a.get(v) for k, v in acs_key.items()},
            "ches": {"heat_eal": num(n.get("HWAV_EALS")), "flood_eal": max(flood) if flood else None,
                     "wildfire_risk": num(n.get("WFIR_RISKS")), "winter_risk": num(n.get("WNTW_RISKS"))},
            "acs_nat": {"no_vehicle": None if num(s.get("EPL_NOVEH")) is None else 100 * num(s.get("EPL_NOVEH")),
                        "no_internet": None if num(e.get("EPL_NOINT")) is None else 100 * num(e.get("EPL_NOINT")),
                        "renters": None if num(e.get("EPL_RENTER")) is None else 100 * num(e.get("EPL_RENTER")),
                        "uninsured": None if num(e.get("EPL_UNINSUR")) is None else 100 * num(e.get("EPL_UNINSUR"))},
            "location": (e.get("LOCATION") or "").split(";")[0].strip(),
        }
        c = e.get("centroid")
        dist["cooling_distance"][g] = nearest_km(c, cool) if pop > 0 else None
        dist["er_distance"][g] = nearest_km(c, ers) if pop > 0 else None
    local = {k: local_rank(v) for k, v in dist.items()}

    tracts = {}
    for g, r in raw.items():
        rec = {"tract": r["location"], "neighborhood": hood(eji[g].get("centroid")), "population": r["population"],
               "values": dict(r["values"], cooling_km=dist["cooling_distance"][g], er_km=dist["er_distance"][g])}
        if r["population"] <= 0:
            rec.update(dcvi=None, reason="No residents counted"); tracts[g] = rec; continue
        dps_p = {k: pct_rank(r["values"][k], refq[acs_key[k]]) for k in DPS_WEIGHTS}
        ches_p = r["ches"]
        acs_p = dict(r["acs_nat"], cooling_distance=local["cooling_distance"][g], er_distance=local["er_distance"][g])
        dps, ches, adc = weighted(dps_p, DPS_WEIGHTS), weighted(ches_p, CHES_WEIGHTS), weighted(acs_p, ACS_WEIGHTS)
        if None in (dps, ches, adc):
            rec.update(dcvi=None, reason="Not enough data"); tracts[g] = rec; continue
        score = DIMENSIONS["DPS"] * dps + DIMENSIONS["CHES"] * ches + DIMENSIONS["ACS"] * adc
        rec.update({
            "dcvi": round(score, 1), "tier": tier_for(score),
            "DPS": round(dps, 1), "CHES": round(ches, 1), "ACS": round(adc, 1),
            "percentiles": {k: round(v) for k, v in {**dps_p, **ches_p, **acs_p}.items()},
        })
        tracts[g] = rec

    zips = {}
    with (RAW / "zcta-tract-philadelphia.csv").open() as f:
        for row in csv.DictReader(f):
            zips.setdefault(row["zcta"], []).append((row["tract"], float(row["land_area_part"] or 0)))
    land = {}
    for parts in zips.values():
        for t, a in parts:
            land[t] = land.get(t, 0) + a
    zip_out = {}
    for z, parts in sorted(zips.items()):
        ws = wt = 0.0
        members = []
        for t, a in parts:
            r = tracts.get(t)
            if not r or a <= 0:
                continue
            members.append(t)
            if r.get("dcvi") is not None:
                w = r["population"] * a / land[t]
                ws += w * r["dcvi"]; wt += w
        if members:
            s = round(ws / wt, 1) if wt else None
            zip_out[z] = {"tracts": sorted(members), "weighted_dcvi": s, "tier": tier_for(s) if s is not None else None}

    doc = {"version": VERSION, "built": time.strftime("%Y-%m-%d"),
           "geography": "Philadelphia County, PA census tracts (2020 boundaries)",
           "weights": {"dimensions": DIMENSIONS, "DPS": DPS_WEIGHTS, "CHES_as_specified": CHES_SPEC, "CHES_applied": CHES_WEIGHTS, "ACS": ACS_WEIGHTS},
           "labels": LABELS, "cooling_sites": len(cool), "adult_emergency_departments": len(ers),
           "emergency_departments_not_located": er_missing, "tracts": tracts, "zips": zip_out}
    (ROOT / "data" / "dcvi-philadelphia.json").write_text(json.dumps(doc, separators=(",", ":")) + "\n")

    write_findings(doc)
    cols = ["geoid", "tract", "neighborhood", "population", "dcvi", "tier", "DPS", "CHES", "ACS", "reason",
            "pct_any_disability", "pct_ambulatory", "pct_self_care", "pct_independent_living", "pct_disability_poverty",
            "cooling_km", "er_km"] + [f"pctl_{k}" for k in LABELS]
    with (ROOT / "data" / "dcvi-philadelphia.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(cols)
        for g, r in tracts.items():
            v, p = r["values"], r.get("percentiles", {})
            w.writerow([g, r["tract"], r.get("neighborhood"), r["population"], r.get("dcvi"), r.get("tier"), r.get("DPS"), r.get("CHES"), r.get("ACS"), r.get("reason", ""),
                        v.get("any_disability"), v.get("ambulatory"), v.get("self_care"), v.get("independent_living"), v.get("disability_poverty"),
                        v.get("cooling_km"), v.get("er_km")] + [p.get(k) for k in LABELS])
    scored = sum(1 for t in tracts.values() if t.get("dcvi") is not None)
    print(f"DCVI: {scored} scored tracts, {len(tracts) - scored} unscored, {len(zip_out)} ZIP codes, "
          f"{len(cool)} cooling sites, {len(ers)} adult EDs ({len(er_missing)} not located)")
    return doc


if __name__ == "__main__":
    build()
