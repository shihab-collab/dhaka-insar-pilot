# InSAR Pilot — Progress Log

## Goal
Pilot-scale Sentinel-1 InSAR preprocessing validation over Dhaka, Bangladesh.
4 scenes, 3 interferometric pairs (12-day, dry season 2023). Toolchain proof
before any full 2017–2025 processing.

## Environment
- VM: 2 CPUs, 7.7 GB RAM, 100 GB disk (budget: <70 GB) — current use 2.6 GB
- Python 3.12 venv at ~/workspace/insar-pilot/venv

## Status (2026-10-19)
- [x] 1. Tool setup: asf_search 14.1.0, SNAP 14.0 GPT, snaphu 2.0.5, rasterio+matplotlib — all verified
- [x] 2. Data selection: 4 S1 IW SLC asc, rel. orbit 114, VV, slice covering
       Purbachal; dates 2023-11-19 / 12-01 / 12-13 / 12-25; pairs P1–P3 (12 d)
       -> data/scene_inventory.csv, data/pair_plan.csv
- [x] 3. AOI defined: Purbachal/Jolshiri zone, POLYGON((90.45 23.80, 90.60 23.80,
       90.60 23.95, 90.45 23.95)) -> data/pilot_aoi.wkt
- [x] 4. Processing graphs (7) + driver scripts written and XML-validated
- [x] 5. Download COMPLETE (2026-10-19, second session): 4/4 scenes, 7.92 GB each,
       verified zips (46 files each). Notes: (a) inventory 12-13 scene name was
       stale (reprocessed in archive) -> replaced ...8BBB with ...8CB6 in
       scene_inventory.csv + pair_plan.csv; (b) scripts/download_scenes.py
       rewritten for chunked (64 MB) Range-resume downloads after stalls;
       (c) snaphu rebuilt into insar-pilot/bin/ (persistent; /usr/local/bin
       copy was wiped by VM restart).
- [ ] 6. QC + verdict: processing P1-P3 next

## Next (to resume)
1. Obtain credentials (see report/REPORT.md "How to unblock").
2. Run: venv/bin/python scripts/download_scenes.py   (needs EARTHDATA_USER/PASS)
   -> 4 scenes x ~7.9 GB = ~32 GB into data/raw/
3. For each pair in data/pair_plan.csv:
      bash scripts/process_pair.sh P1 data/raw/<master>.zip data/raw/<slave>.zip
   (unzips, finds AOI bursts, runs g1..g7, snaphu, QC; cleans intermediates)
4. Inspect report/figs/*.png, fill QC numbers into report/REPORT.md, verdict.

## Fixes applied 2026-10-19 (third session, P1 debugging)
- find_bursts.py: annotation glob fixed (`*-iwN-slc-vv-*.xml`); geolocationGridPoint
  elements are NOT inside <burst> -> assign via azimuthTime windows. P1 master:
  SUBSWATH=IW2 BURSTS=9 (bbox fully contains AOI).
- g1/g2 graphs: operator names fixed (TOPS-Split->TOPSAR-Split,
  TOPS-Deburst->TOPSAR-Deburst). g1: `<bursts>` param does not exist ->
  replaced with `<wktAoi>${wktAoi}</wktAoi>`; process_pair.sh passes AOI WKT.
- g3 graph: operator is `TopoPhaseRemoval` (not `TopographicPhaseRemoval`).
- SNAP 14 cannot reach the net (Java ignores proxy env): pre-downloaded
  POEORB orbits (61 files, Nov+Dec 2023) -> /root/.snap/auxdata/Orbits/...;
  EGM96 ww15mgh_b.zip -> /root/.snap/auxdata/dem/egm96/.
- DEM: Copernicus 30m tile N23_00_E090_00 from AWS S3 -> data/dem/; graphs
  g2/g3/g6 switched from auto-download demName to externalDEMFile.
- Back-Geocoding: graph <sources> binding fails in SNAP 14
  ("Source product not found: <productname>"); direct CLI with
  -SsourceProduct=... -SsourceProduct.1=... works. Driver now calls
  Back-Geocoding via CLI, then g2b_ifg_deburst.xml (new) for ifg+deburst.
- NOTE: _JAVA_OPTIONS proxy trick leaks the proxy password into GPT logs
  ("Picked up _JAVA_OPTIONS...") -> do NOT use; sanitized P1.log.

## Fixes 2026-10-19 (fourth session)
- /root/.snap does NOT persist across VM restarts (VM rebooted, orbits+EGM96
  wiped). Auxdata now kept persistently in insar-pilot/auxdata/ (283 MB:
  POEORB Nov+Dec 2023 + EGM96 ww15mgh_b.zip/.grd); process_pair.sh syncs it
  to /root/.snap/auxdata at startup (step 0a).
- Back-Geocoding graph <sources> binding broken in SNAP 14
  ("Source product not found: <name>"); direct CLI with
  -SsourceProduct=... -SsourceProduct.1=... works. Driver calls it via CLI,
  new graph g2b_ifg_deburst.xml handles Interferogram+TOPSAR-Deburst.
- Interferogram params renamed: degreeOfFlatEarthPoly->srpPolynomialDegree,
  numberOfFlatEarthPoints->srpNumberPoints.
- TopoPhaseRemoval has no demResamplingMethod param (removed).
- GoldsteinPhaseFiltering: adaptiveFilterFunctionSize->FFTSizeString.
- P1 status: g1 orbit+split OK, Back-Geocoding OK, g2b ifg+deburst OK,
  g3 topo+filter OK, g4 snaphu export OK -> snaphu unwrapping running.

## P1 RESULTS (2026-10-19)
P1 (2023-11-19 -> 2023-12-01, 12-day, dry season):
- Coherence ALL: mean=0.328 median=0.308 (n=6.4M pixels)
- URBAN-proxy (top 25% backscatter): mean=0.339
- VEGETATED-proxy (bottom 25% backscatter): mean=0.312
- Frac coh>=0.4: ALL=31%, URBAN=33% | Frac coh>=0.3: ALL=52%, URBAN=54%
- Visual: coherence map mostly 0.1-0.3 with scattered higher patches;
  wrapped phase shows mostly decorrelation noise, no clear fringes.
- Pipeline notes: snaphu tiled mode child crashes (use single-tile);
  SNAP's snaphu.conf has wrong CORRFILE (.snaphu.img) and wrong nlines;
  unwrapping works on AOI subset (6.5M px, 7.5 min) without corrfile.
  SnaphuImport graph has the multi-source binding bug (skipped for pilot).

## P2 RESULTS (2026-10-19)
P2 (2023-12-01 -> 2023-12-13, 12-day):
- Coherence ALL: mean=0.333 median=0.314 (n=6.4M)
- URBAN-proxy: mean=0.344 | VEGETATED-proxy: mean=0.316
- Frac coh>=0.4: ALL=33%, URBAN=35% | Frac coh>=0.3: ALL=53%, URBAN=55%
- Consistent with P1: low coherence (~0.33) across both pairs.
- P3 (12-13 -> 12-25) processing.

## P3 RESULTS (2026-10-19, redo)
P3 (2023-12-13 -> 2023-12-25, 12-day):
- First attempt gave mean=0.052 (corrupt: VM restarted during Back-Geocoding).
- REDO: Coherence ALL mean=0.364 median=0.345 (n=6.4M)
- URBAN-proxy: mean=0.379 | VEGETATED-proxy: mean=0.341
- Frac coh>=0.4: ALL=40%, URBAN=42% | Frac coh>=0.3: ALL=59%, URBAN=61%
- Best of the three pairs.

## FINAL COHERENCE SUMMARY
| Pair | Dates | Mean ALL | Mean urban-proxy | % px coh>=0.4 (urban) |
|------|-------|----------|------------------|----------------------|
| P1 | 11-19 -> 12-01 | 0.328 | 0.339 | 33% |
| P2 | 12-01 -> 12-13 | 0.333 | 0.344 | 35% |
| P3 | 12-13 -> 12-25 | 0.364 | 0.379 | 42% |
All 12-day, dry season, Purbachal/Jolshiri AOI (peri-urban).

## DENSE-URBAN RETEST (2026-10-19) — P3U
Same pair as P3 (2023-12-13 -> 2023-12-25) reprocessed over dense urban Dhaka
AOI `data/urban_aoi.wkt` = POLYGON((90.38 23.71, 90.44 23.71, 90.44 23.77,
90.38 23.77)) (~Motijheel/Old Dhaka). Scenes cover it (IW2 bursts 8,9); no new
downloads. Chain: same graphs via `scripts/process_pair_urban.sh`.

| Metric | P3U dense-urban | P3 peri-urban (same dates) |
|---|---|---|
| Coherence ALL mean (median) | 0.542 (0.564), n=789,550 | 0.364 (0.345) |
| Coherence URBAN-proxy mean | **0.587** | 0.379 |
| % px coh>=0.4 (urban-proxy) | **78%** | 42% |

Coherence masked per-pixel from the product's own tie-point lat/lon grids
(SNAP Subset+geoRegion on radar-geometry products proved unreliable; TC
operator broken in this SNAP 14 build — see report/URBAN_RETEST.md).
snaphu single-tile unwrap of AOI crop: OK (2m39s); unwrapped field shows a
strong azimuth phase ramp (~34 cycles — orbital/residual, needs ramp
correction in full run; not deformation).
Figs: report/figs/P3U_coherence.png, P3U_phase.png, P3U_unwrapped.png.
Full write-up: report/URBAN_RETEST.md.

**VERDICT: PSI VIABLE for dense urban Dhaka** (urban-proxy mean 0.587 clears
the 0.4–0.5 bar; 78% px >= 0.4). Peri-urban marginality was a site effect.
Full-run plan: PSI-first over built-up Dhaka (+SBAS/DS for fringe), MintPy.
