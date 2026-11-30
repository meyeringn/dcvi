import json, re, urllib.parse, urllib.request
from pathlib import Path
OUT = Path("data/raw/_discovery"); OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "dcvi (github.com/meyeringn/dcvi)"}
log = []
def get(url, timeout=90):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()
def step(name, fn):
    try:
        fn(); log.append(f"OK {name}")
    except Exception as e:
        log.append(f"FAIL {name}: {type(e).__name__}: {e}")
SF = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/"
def sf():
    for sub in ["", "data/", "data/5YRData/", "documentation/"]:
        html = get(SF + sub).decode("utf-8", "replace")
        links = re.findall(r'href="([^"?/][^"]*)"[^<]*</a>\s*</td>\s*<td[^>]*>([^<]*)</td>\s*<td[^>]*>\s*([^<]*)<', html)
        names = [l for l in links if re.search(r"b1810[157]|b18130|shell|Shell|geo|Geo", l[0])] or links[:40]
        (OUT / f"sf-{sub.strip('/').replace('/', '_') or 'root'}.json").write_text(json.dumps(names, indent=0))
step("summary file listing", sf)
def head_b18130():
    req = urllib.request.Request(SF + "data/5YRData/acsdt5y2024-b18130.dat", headers=dict(UA, Range="bytes=0-6000"))
    with urllib.request.urlopen(req, timeout=60) as r:
        (OUT / "b18130-head.txt").write_bytes(r.read())
step("b18130 head", head_b18130)
def nri():
    s = json.loads(get("https://www.arcgis.com/sharing/rest/search?f=json&num=10&q=" + urllib.parse.quote('title:"National Risk Index Census Tracts" type:"Feature Service"')))
    hits = [{k: r.get(k) for k in ("title", "owner", "url", "modified")} for r in s.get("results", [])]
    out = {"hits": hits}
    for h in hits:
        if h["title"] == "National Risk Index Census Tracts" and h["url"]:
            meta = json.loads(get(h["url"] + "/0?f=json"))
            out["service"] = h["url"]; out["maxRecordCount"] = meta.get("maxRecordCount")
            out["fields"] = [f["name"] for f in meta.get("fields", [])]
            break
    (OUT / "nri.json").write_text(json.dumps(out, indent=0))
step("nri", nri)
def city():
    res = {}
    for q in ["library", "libraries", "recreation", "older adult", "senior", "cooling", "hospitals", "PPR"]:
        s = json.loads(get("https://www.arcgis.com/sharing/rest/search?f=json&num=30&q=" + urllib.parse.quote(f'{q} AND (orgid:fLeGjb7u4uXqeF9q) type:"Feature Service"')))
        res[q] = [{k: r.get(k) for k in ("title", "owner", "url", "modified", "snippet")} for r in s.get("results", [])]
    (OUT / "city.json").write_text(json.dumps(res, indent=1))
step("city layers", city)
(OUT / "log2.txt").write_text("\n".join(log) + "\n"); print("\n".join(log))
