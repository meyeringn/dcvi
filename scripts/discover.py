import json, os, time, urllib.parse, urllib.request
from pathlib import Path
OUT = Path("data/raw/_discovery"); OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "dcvi (github.com/meyeringn/dcvi)"}
KEY = os.environ.get("CENSUS_API_KEY", "")
log = []
def get(url, name, limit=400000):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
            body = r.read()
        (OUT / name).write_bytes(body[:limit])
        log.append(f"OK {r.status} {len(body)} {name} {url[:150]}")
    except Exception as e:
        log.append(f"FAIL {name}: {type(e).__name__}: {e} {url[:150]}")
k = f"&key={KEY}" if KEY else ""
get("https://api.census.gov/data/2024/acs/acs5/subject/groups/S1810.json", "census-S1810-vars.json")
get("https://api.census.gov/data/2024/acs/acs5/groups/B18130.json", "census-B18130-vars.json")
get("https://api.census.gov/data/2024/acs/acs5/subject?get=NAME,S1810_C03_001E&for=tract:*&in=state:42%20county:101" + k, "census-test-query.json", 5000)
srch = "https://www.arcgis.com/sharing/rest/search?f=json&num=25&q="
get(srch + urllib.parse.quote('"National Risk Index" Census Tracts type:"Feature Service"'), "agol-nri.json")
get(srch + urllib.parse.quote('Philadelphia cooling centers'), "agol-cooling.json")
get(srch + urllib.parse.quote('Philadelphia hospitals'), "agol-hospitals.json")
get("https://opendataphilly.org/api/3/action/package_search?q=cooling", "odp-cooling.json")
get("https://hazards.fema.gov/nri/data-resources", "fema-nri-page.html", 60000)
(OUT / "log.txt").write_text("\n".join(log) + "\n")
print("\n".join(log))
