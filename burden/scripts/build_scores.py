"""Build Climate Burden Index scores for Philadelphia census tracts.

Follows methodology.md:
  1. Each of the five components is ranked against every U.S. census tract.
  2. Components are combined with the published weights.
  3. The composite is ranked again against every U.S. tract (0-100).
  4. Tiers come from that final score.

National ranking needs national data, which is large. So the GitHub workflow
downloads it into data/raw/national/ (not committed), and this script turns it
into data/national-reference.json: 1,001 quantiles per component and for the
composite. With that file committed, anyone can rebuild Philadelphia's scores
exactly, offline:  python3 scripts/build_scores.py

Inputs (committed): data/raw/eji2024-philadelphia.json,
  data/raw/svi2022-philadelphia.json, data/raw/zcta-tract-philadelphia.csv,
  data/raw/neighborhoods.geojson
Output: data/cbi-philadelphia.json (read by index.html)
"""
import bisect, csv, json, math, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
NATIONAL = RAW / "national"
REFERENCE = ROOT / "data" / "national-reference.json"
OUTPUT = ROOT / "data" / "cbi-philadelphia.json"

VERSION = "1.1"
WEIGHTS = {"social": 0.25, "heat": 0.22, "flood": 0.20, "air": 0.18, "housing": 0.15}
LABELS = {"social": "Social Vulnerability", "heat": "Heat Exposure", "flood": "Flood Risk",
          "air": "Air Quality", "housing": "Housing Instability"}
TIERS = [(80, "Critical", "critical"), (60, "High", "high"), (40, "Elevated", "elevated"),
         (20, "Moderate", "moderate"), (0, "Lower", "lower")]
QUANTILES = 1001


def val(x):
    """CDC uses -999 for 'no data'. Return None for anything missing or negative."""
    if x is None or x == "":
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if v < 0 or math.isnan(v) else v


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def raw_components(eji, svi):
    """Map one tract's EJI 2024 + SVI 2022 fields to the five raw component values (0-1)."""
    pm = val(eji.get("EPL_PM")) if (val(eji.get("E_PM")) or 0) > 0 else None  # PM2.5 of 0 means missing
    return {
        "social": val(svi.get("RPL_THEMES")),
        "heat": mean([val(eji.get("EPL_NEHD")), val(eji.get("EPL_HOUAGE"))]),
        "flood": max([v for v in (val(eji.get("EPL_RFLD")), val(eji.get("EPL_CFLD"))) if v is not None], default=None),
        "air": mean([pm, val(eji.get("EPL_OZONE")), val(eji.get("EPL_DSLPM"))]),
        "housing": mean([val(svi.get("EPL_HBURD")), val(svi.get("EPL_CROWD"))]),
    }


def quantiles(values, n=QUANTILES):
    s = sorted(values)
    if not s:
        return []
    return [round(s[min(len(s) - 1, int(round(i * (len(s) - 1) / (n - 1))))], 6) for i in range(n)]


def pct_rank(x, q):
    """Percent of U.S. tracts with a strictly lower value (0-100). Ties at zero stay at zero."""
    if x is None or not q:
        return None
    return 100.0 * bisect.bisect_left(q, x) / len(q)


def composite(ranks):
    if any(ranks[k] is None for k in WEIGHTS):
        return None
    return sum(WEIGHTS[k] * ranks[k] for k in WEIGHTS)


def tier_for(score):
    for cut, name, cls in TIERS:
        if score >= cut:
            return name, cls
    return TIERS[-1][1], TIERS[-1][2]


# ── National reference ────────────────────────────────────────────────────

def build_reference():
    eji = {r["GEOID"]: r for r in csv.DictReader((NATIONAL / "eji2024-us.csv").open())}
    svi = {r["FIPS"]: r for r in csv.DictReader((NATIONAL / "svi2022-us.csv").open())}
    comps = {k: [] for k in WEIGHTS}
    rows = []
    for g in eji.keys() & svi.keys():
        if (val(svi[g].get("E_TOTPOP")) or 0) <= 0:
            continue
        c = raw_components(eji[g], svi[g])
        rows.append(c)
        for k, v in c.items():
            if v is not None:
                comps[k].append(v)
    ref = {"components": {k: quantiles(v) for k, v in comps.items()},
           "counts": {k: len(v) for k, v in comps.items()}}
    composites = [composite({k: pct_rank(c[k], ref["components"][k]) for k in WEIGHTS}) for c in rows]
    composites = [x for x in composites if x is not None]
    ref["composite"] = quantiles(composites)
    ref["counts"]["composite"] = len(composites)
    ref["tracts_compared"] = len(composites)
    ref["built"] = time.strftime("%Y-%m-%d")
    ref["note"] = ("Quantiles of each raw component and of the weighted composite across all U.S. census "
                   "tracts with residents in both CDC/ATSDR EJI 2024 and SVI 2022 (continental U.S.).")
    REFERENCE.write_text(json.dumps(ref, separators=(",", ":")) + "\n")
    print(f"national reference: {len(composites)} tracts")
    return ref


# ── Philadelphia helpers ──────────────────────────────────────────────────

def point_in_ring(x, y, ring):
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def neighborhood_lookup():
    path = RAW / "neighborhoods.geojson"
    if not path.exists():
        return lambda pt: None
    feats = json.loads(path.read_text())["features"]

    def find(pt):
        if not pt:
            return None
        x, y = pt
        for f in feats:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                if point_in_ring(x, y, poly[0]) and not any(point_in_ring(x, y, h) for h in poly[1:]):
                    p = f["properties"]
                    return p.get("LISTNAME") or p.get("MAPNAME") or p.get("NAME") or p.get("name")
        return None
    return find


def tract_label(location):
    return (location or "").split(";")[0].strip() or None


def build_philadelphia(ref):
    eji = {r["GEOID"]: r for r in json.loads((RAW / "eji2024-philadelphia.json").read_text())["rows"]}
    svi = {r["FIPS"]: r for r in json.loads((RAW / "svi2022-philadelphia.json").read_text())["rows"]}
    hood = neighborhood_lookup()
    tracts = {}
    for g in sorted(eji.keys() & svi.keys()):
        e, s = eji[g], svi[g]
        pop = int(val(s.get("E_TOTPOP")) or 0)
        rec = {"tract": tract_label(e.get("LOCATION")), "neighborhood": hood(e.get("centroid")), "population": pop}
        c = raw_components(e, s)
        ranks = {k: pct_rank(c[k], ref["components"][k]) for k in WEIGHTS}
        comp = composite(ranks)
        if pop <= 0 or comp is None:
            rec["score"] = None
            rec["reason"] = "No residents counted" if pop <= 0 else "Not enough data"
        else:
            score = round(pct_rank(comp, ref["composite"]), 1)
            name, cls = tier_for(score)
            driver = max(WEIGHTS, key=lambda k: ranks[k])
            rec.update({
                "score": score, "tier": name, "tier_class": cls, "primary_driver": LABELS[driver],
                "components": {LABELS[k]: round(ranks[k]) for k in WEIGHTS},
            })
        rec["context"] = {
            "percent_disabled": val(e.get("E_DISABL")),
            "percent_minority": val(e.get("E_MINRTY")),
            "percent_below_200pct_poverty": val(e.get("E_POV200")),
            "extreme_heat_days": val(e.get("E_NEHD")),
        }
        tracts[g] = rec

    # Local driver: the component where a tract sits furthest above Philadelphia's
    # median. The national "primary driver" is often air quality, because ozone and
    # diesel pollution are high citywide; the local driver shows what sets a tract apart.
    scored = [t for t in tracts.values() if t["score"] is not None]
    medians = {}
    for k in WEIGHTS:
        xs = sorted(t["components"][LABELS[k]] for t in scored)
        medians[LABELS[k]] = xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2
    for t in scored:
        gaps = {name: t["components"][name] - medians[name] for name in medians}
        best = max(gaps, key=lambda n: (gaps[n], WEIGHTS[[k for k in LABELS if LABELS[k] == n][0]]))
        t["local_driver"] = best if gaps[best] > 0 else None

    zips = {}
    with (RAW / "zcta-tract-philadelphia.csv").open() as f:
        for row in csv.DictReader(f):
            zips.setdefault(row["zcta"], []).append((row["tract"], float(row["land_area_part"] or 0)))
    tract_land = {}
    for parts in zips.values():
        for t, a in parts:
            tract_land[t] = tract_land.get(t, 0) + a
    zip_out = {}
    for z, parts in sorted(zips.items()):
        members, wsum, wtot = [], 0.0, 0.0
        for t, a in sorted(parts):
            if t not in tracts or a <= 0:
                continue
            members.append(t)
            r = tracts[t]
            if r["score"] is not None:
                w = r["population"] * (a / tract_land[t] if tract_land[t] else 0)
                wsum += w * r["score"]; wtot += w
        if not members:
            continue
        zip_out[z] = {"tracts": members, "weighted_score": round(wsum / wtot, 1) if wtot else None}

    doc = {
        "version": VERSION,
        "built": time.strftime("%Y-%m-%d"),
        "geography": "Philadelphia County, PA census tracts (2020 boundaries)",
        "compared_against": f"{ref['tracts_compared']:,} U.S. census tracts with residents",
        "weights": {LABELS[k]: w for k, w in WEIGHTS.items()},
        "philadelphia_medians": medians,
        "sources": [
            "CDC/ATSDR Environmental Justice Index 2024 (heat days, housing age, flood frequency from FEMA NRI, ozone, diesel PM)",
            "CDC/ATSDR Social Vulnerability Index 2022 (overall SVI, housing cost burden, crowding)",
            "U.S. Census Bureau 2020 ZCTA-to-tract relationship file",
            "Philadelphia neighborhood boundaries, Abaca Labs (CC BY 4.0)",
        ],
        "tracts": tracts,
        "zips": zip_out,
    }
    OUTPUT.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n")
    scored = sum(1 for t in tracts.values() if t["score"] is not None)
    print(f"Philadelphia: {scored} scored tracts, {len(tracts) - scored} without scores, {len(zip_out)} ZIP codes")
    return doc


def main():
    if (NATIONAL / "eji2024-us.csv").exists() and (NATIONAL / "svi2022-us.csv").exists():
        ref = build_reference()
    elif REFERENCE.exists():
        ref = json.loads(REFERENCE.read_text())
    else:
        sys.exit("No national data or data/national-reference.json. Run the 'Fetch source data' workflow.")
    build_philadelphia(ref)


if __name__ == "__main__":
    main()
