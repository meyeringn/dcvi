"""Download Philadelphia's tract-level source data for the Climate Burden Index.

Runs on GitHub Actions (the build machine has internet access). Uses only the
Python standard library. Every request is logged to data/raw/fetch-log.txt so
a failed run can still be diagnosed from the committed log.

Mode "discover" saves each service's layer list and field names.
"""
import io, json, sys, time, urllib.parse, urllib.request, zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
LOG = RAW / "fetch-log.txt"
UA = {"User-Agent": "climate-burden-index/1.1 (github.com/meyeringn/dcvi)"}

SERVICES = {
    "eji2024": "https://onemap.cdc.gov/onemapservices/rest/services/EJI/EJI_2024_Data_Service/MapServer",
    "svi2022": "https://onemap.cdc.gov/onemapservices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/MapServer",
}
NRI_ITEM = "https://hazards.geoplatform.gov/portal/sharing/rest/content/items/e632a0478bfb4df3987ce9bec88605d2?f=json"
NRI_ZIPS = [
    "https://hazards.fema.gov/nri/Content/StaticDocuments/DataDownload//NRI_Table_CensusTracts/NRI_Table_CensusTracts_Pennsylvania.zip",
    "https://hazards.fema.gov/nri/Content/StaticDocuments/DataDownload/NRI_Table_CensusTracts/NRI_Table_CensusTracts_Pennsylvania.zip",
]
STATES = ["01","02","04","05","06","08","09","10","11","12","13","15","16","17","18","19","20","21","22","23","24","25","26","27","28","29","30","31","32","33","34","35","36","37","38","39","40","41","42","44","45","46","47","48","49","50","51","53","54","55","56"]
ZCTA_REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tract20_natl.txt"


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def get(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    log(f"OK {len(data):>10} bytes  {url[:160]}")
    return data


def get_json(url):
    return json.loads(get(url).decode("utf-8"))


def try_step(name, fn):
    try:
        fn()
    except Exception as e:  # keep going; the log tells us what broke
        log(f"FAIL {name}: {type(e).__name__}: {e}")


def discover():
    out = RAW / "_discovery"
    out.mkdir(exist_ok=True)
    for key, base in SERVICES.items():
        def run(key=key, base=base):
            root = get_json(base + "?f=json")
            summary = {"service": base, "layers": []}
            for lyr in root.get("layers", []):
                meta = get_json(f"{base}/{lyr['id']}?f=json")
                summary["layers"].append({
                    "id": lyr["id"], "name": lyr.get("name"), "type": meta.get("type"),
                    "maxRecordCount": meta.get("maxRecordCount"),
                    "fields": [[f["name"], f.get("alias", ""), f.get("type", "")] for f in meta.get("fields") or []],
                })
            (out / f"{key}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        try_step(f"discover {key}", run)

    def nri():
        item = get_json(NRI_ITEM)
        (out / "nri-item.json").write_text(json.dumps({k: item.get(k) for k in ("title", "url", "type", "modified")}, indent=1))
        url = item.get("url")
        if url:
            root = get_json(url + "?f=json")
            lyr = (root.get("layers") or [{"id": 0}])[0]["id"]
            meta = get_json(f"{url}/{lyr}?f=json")
            (out / "nri-service.json").write_text(json.dumps({"url": url, "layer": lyr, "fields": [[f["name"], f.get("alias", "")] for f in meta.get("fields") or []]}, indent=1))
    try_step("discover nri service", nri)

    def nri_zip():
        for u in NRI_ZIPS:
            try:
                data = get(u, timeout=300)
                z = zipfile.ZipFile(io.BytesIO(data))
                names = z.namelist()
                csv_name = next(n for n in names if n.lower().endswith(".csv"))
                with z.open(csv_name) as f:
                    header = f.readline().decode("utf-8-sig").strip()
                (out / "nri-zip.json").write_text(json.dumps({"url": u, "files": names, "csv": csv_name, "header": header.split(",")}, indent=1))
                return
            except Exception as e:
                log(f"  nri zip candidate failed: {e}")
        raise RuntimeError("no NRI zip candidate worked")
    try_step("discover nri zip", nri_zip)

    def zcta():
        req = urllib.request.Request(ZCTA_REL, headers=UA)
        with urllib.request.urlopen(req, timeout=120) as r:
            head = [r.readline().decode("utf-8-sig").strip() for _ in range(3)]
        (out / "zcta-rel.json").write_text(json.dumps({"url": ZCTA_REL, "head": head}, indent=1))
        log("OK zcta header read")
    try_step("discover zcta", zcta)


EJI_FIELDS = [
    "GEOID", "GEOID_2020", "LOCATION", "E_TOTPOP",
    "E_NEHD", "EPL_NEHD", "E_RFLD", "EPL_RFLD", "E_CFLD", "EPL_CFLD",
    "E_PM", "EPL_PM", "E_OZONE", "EPL_OZONE", "E_DSLPM", "EPL_DSLPM",
    "E_HOUBDN", "EPL_HOUBDN", "E_HOUAGE", "EPL_HOUAGE",
    "E_DISABL", "EPL_DISABL", "E_MINRTY", "EPL_MINRTY", "E_POV200", "EPL_POV200",
    "RPL_SVM", "RPL_EJI", "RPL_EJI_CBM",
]
SVI_FIELDS = ["FIPS", "LOCATION", "E_TOTPOP", "RPL_THEMES", "EPL_HBURD", "EPL_CROWD", "EP_DISABL", "EP_POV150"]


def query(base, layer, where, fields, geometry=False):
    """ArcGIS query with paging (ordered by the first field) until all rows are in."""
    feats, offset = [], 0
    while True:
        params = {"where": where, "outFields": ",".join(fields), "returnGeometry": "true" if geometry else "false",
                  "f": "json", "orderByFields": fields[0], "resultOffset": str(offset), "resultRecordCount": "2000"}
        if geometry:
            params.update({"outSR": "4326", "geometryPrecision": "5", "maxAllowableOffset": "0.0002"})
        data = get_json(f"{base}/{layer}/query?" + urllib.parse.urlencode(params))
        if "error" in data:
            raise RuntimeError(json.dumps(data["error"])[:300])
        page = data.get("features", [])
        feats += page
        if not page or not data.get("exceededTransferLimit"):
            return feats
        offset += len(page)


def ring_centroid(rings):
    """Area-weighted centroid of the largest ring (good enough for labeling)."""
    best, best_a = None, 0.0
    for ring in rings:
        a = cx = cy = 0.0
        for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
            c = x1 * y2 - x2 * y1
            a += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
        if abs(a) > best_a and a != 0:
            best_a, best = abs(a), (cx / (3 * a), cy / (3 * a))
    return [round(best[0], 5), round(best[1], 5)] if best else None


def fetch():
    out = RAW
    def eji():
        feats = query(SERVICES["eji2024"], 0, "STATEFP='42' AND COUNTYFP='101'", EJI_FIELDS, geometry=True)
        if len(feats) < 300:
            raise RuntimeError(f"only {len(feats)} EJI tracts")
        rows, shapes = [], {"type": "FeatureCollection", "features": []}
        for f in feats:
            a = f["attributes"]
            a["centroid"] = ring_centroid(f.get("geometry", {}).get("rings", []))
            rows.append(a)
            shapes["features"].append({"type": "Feature", "properties": {"GEOID": a["GEOID"]},
                                       "geometry": {"type": "Polygon", "coordinates": f.get("geometry", {}).get("rings", [])}})
        rows.sort(key=lambda r: r["GEOID"])
        (out / "eji2024-philadelphia.json").write_text(json.dumps({"source": SERVICES["eji2024"] + "/0", "retrieved": time.strftime("%Y-%m-%d"), "rows": rows}, indent=0))
        (out / "tracts-philadelphia.geojson").write_text(json.dumps(shapes, separators=(",", ":")))
        log(f"saved {len(rows)} EJI tracts")
    try_step("fetch eji", eji)

    def svi():
        feats = query(SERVICES["svi2022"], 2, "STCNTY='42101'", SVI_FIELDS)
        if len(feats) < 300:
            raise RuntimeError(f"only {len(feats)} SVI tracts")
        rows = sorted((f["attributes"] for f in feats), key=lambda r: r["FIPS"])
        (out / "svi2022-philadelphia.json").write_text(json.dumps({"source": SERVICES["svi2022"] + "/2", "retrieved": time.strftime("%Y-%m-%d"), "rows": rows}, indent=0))
        log(f"saved {len(rows)} SVI tracts")
    try_step("fetch svi", svi)

    def zcta():
        req = urllib.request.Request(ZCTA_REL, headers=UA)
        keep = []
        with urllib.request.urlopen(req, timeout=300) as r:
            header = r.readline().decode("utf-8-sig").strip().split("|")
            gi, zi, ai = header.index("GEOID_TRACT_20"), header.index("GEOID_ZCTA5_20"), header.index("AREALAND_PART")
            for raw in r:
                parts = raw.decode("utf-8").rstrip("\n").split("|")
                if parts[gi].startswith("42101") and parts[zi]:
                    keep.append(f"{parts[zi]},{parts[gi]},{parts[ai]}")
        (out / "zcta-tract-philadelphia.csv").write_text("zcta,tract,land_area_part\n" + "\n".join(sorted(keep)) + "\n")
        log(f"saved {len(keep)} ZCTA-tract pairs")
    try_step("fetch zcta", zcta)

    # National rows (no geometry, few fields) so every component can be ranked
    # against all U.S. tracts. Saved to data/raw/national/, which is not committed.
    nat = RAW / "national"
    nat.mkdir(exist_ok=True)
    eji_nat = ["GEOID", "E_TOTPOP", "EPL_NEHD", "EPL_HOUAGE", "EPL_RFLD", "EPL_CFLD", "E_PM", "EPL_PM", "EPL_OZONE", "EPL_DSLPM"]
    svi_nat = ["FIPS", "E_TOTPOP", "RPL_THEMES", "EPL_HBURD", "EPL_CROWD"]

    def national(name, base, layer, field, fields):
        rows = []
        for st in STATES:
            feats = query(base, layer, f"{field}='{st}'", fields)
            rows += [f["attributes"] for f in feats]
        if len(rows) < 70000:
            raise RuntimeError(f"only {len(rows)} national {name} rows")
        with (nat / f"{name}-us.csv").open("w", newline="") as fh:
            import csv
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader(); w.writerows(rows)
        log(f"saved {len(rows)} national {name} rows")
    try_step("fetch national eji", lambda: national("eji2024", SERVICES["eji2024"], 0, "STATEFP", eji_nat))
    try_step("fetch national svi", lambda: national("svi2022", SERVICES["svi2022"], 2, "ST", svi_nat))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "discover"
    log(f"=== start {mode} ===")
    {"discover": discover, "fetch": fetch}[mode]()
    log(f"=== end {mode} ===")
