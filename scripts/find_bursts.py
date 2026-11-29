#!/usr/bin/env python3
"""Find Sentinel-1 IW subswath + bursts intersecting the pilot AOI.

Usage: find_bursts.py <unzipped_SAFE_dir>
Prints: SUBSWATH=IWn BURSTS=a,b,...

Annotation XML layout: <burstList>/<burst> elements carry azimuthTime only;
the per-pixel <geolocationGridPointList>/<geolocationGridPoint> section is
separate. Each grid point is assigned to the burst whose azimuth-time window
contains the point's azimuthTime; a burst "intersects" if its points' bbox
overlaps the AOI bbox.
"""
import sys, glob, re, os
from datetime import datetime
import xml.etree.ElementTree as ET

SAFE = sys.argv[1]
AOI_FILE = sys.argv[2] if len(sys.argv) > 2 else \
    "/home/hatch/workspace/insar-pilot/data/pilot_aoi.wkt"
wkt = open(AOI_FILE).read().strip()
coords = re.findall(r"([\d.]+)\s+([\d.]+)", wkt.split("((", 1)[1])
aoi = (min(float(c[0]) for c in coords), max(float(c[0]) for c in coords),
       min(float(c[1]) for c in coords), max(float(c[1]) for c in coords))
# aoi = (lonmin, lonmax, latmin, latmax)

def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", ""))

def burst_intersects(lons, lats):
    return not (max(lons) < aoi[0] or min(lons) > aoi[1] or
                max(lats) < aoi[2] or min(lats) > aoi[3])

hits = {}
for sw in ["IW1", "IW2", "IW3"]:
    files = glob.glob(f"{SAFE}/annotation/*-{sw.lower()}-slc-vv-*.xml")
    if not files:
        continue
    root = ET.parse(files[0]).getroot()
    bursts = root.findall(".//burst")
    if not bursts:
        continue
    baz = [parse_t(b.findtext("azimuthTime")) for b in bursts]
    # per-burst lon/lat buckets (1-based burst index to match SNAP TOPS-Split)
    blons = {i + 1: [] for i in range(len(bursts))}
    blats = {i + 1: [] for i in range(len(bursts))}
    for pt in root.findall(".//geolocationGridPoint"):
        t = parse_t(pt.findtext("azimuthTime"))
        la = pt.findtext("latitude"); lo = pt.findtext("longitude")
        if la is None or lo is None:
            continue
        # find burst window: largest i with baz[i] <= t
        idx = 0
        for i, bt in enumerate(baz):
            if bt <= t:
                idx = i
        blons[idx + 1].append(float(lo)); blats[idx + 1].append(float(la))
    sel = [str(i) for i in sorted(blons)
           if blons[i] and burst_intersects(blons[i], blats[i])]
    if sel:
        hits[sw] = sel

if not hits:
    print("ERROR: no bursts intersect AOI", file=sys.stderr)
    sys.exit(1)
# prefer the subswath with fewest bursts covering AOI (smallest product)
best = min(hits, key=lambda s: len(hits[s]))
print(f"SUBSWATH={best} BURSTS={','.join(hits[best])}")
