import asf_search as asf
from asf_search.constants import INTERNAL
INTERNAL.CMR_TIMEOUT = 180
import csv

wkt = "POLYGON((90.2 23.6, 90.6 23.6, 90.6 24.0, 90.2 24.0, 90.2 23.6))"
results = asf.search(
    platform=asf.PLATFORM.SENTINEL1,
    processingLevel=asf.PRODUCT_TYPE.SLC,
    beamMode=asf.BEAMMODE.IW,
    flightDirection=asf.FLIGHT_DIRECTION.ASCENDING,
    start="2023-06-01T00:00:00Z",
    end="2024-06-30T23:59:59Z",
    intersectsWith=wkt,
    maxResults=300,
)
print(f"Found {len(results)} scenes")
rows = []
for r in results:
    p = r.properties
    rows.append({
        "sceneName": p.get("sceneName"),
        "startTime": str(p.get("startTime")),
        "relativeOrbit": p.get("pathNumber"),
        "orbit": p.get("orbit"),
        "flightDirection": p.get("flightDirection"),
        "polarization": p.get("polarization"),
        "sizeMB": round(p.get("bytes", 0) / 1e6, 1) if p.get("bytes") else "",
    })
rows.sort(key=lambda x: (str(x["relativeOrbit"]), x["startTime"]))
with open("data/scene_candidates.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)
from collections import Counter
print("per relative orbit:", Counter(str(r["relativeOrbit"]) for r in rows))
for r in rows[:40]:
    print(r["startTime"][:10], r["relativeOrbit"], r["sceneName"])
