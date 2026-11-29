# Dhaka InSAR Pilot — Sentinel-1 land-subsidence feasibility (2023)

Pilot processing code and reports for the paper
"Sentinel-1 InSAR Feasibility Assessment for Land Subsidence Monitoring in
Dhaka, Bangladesh: A Pilot Study Using 2023 Data"
(submitted to the Journal of Remote Sensing and Environment, SPARRSO, Vol. 6).

## What this is
- 4 Sentinel-1A IW SLC scenes (19 Nov, 1 Dec, 13 Dec, 25 Dec 2023),
  relative orbit 114, ascending, VV — 3 interferometric pairs (P1, P2, P3)
  plus a dense-urban retest (P3U, 13–25 Dec 2023).
- The pilot measures interferometric coherence only. It does NOT estimate
  land-subsidence rates. A full 2017–2025 time-series analysis is planned
  as future work.

## Contents
- `graphs/` — SNAP 14 GPT graphs (g1–g7, incl. g2b, g4b, g8) named in
  Section 2.3 of the paper.
- `scripts/` — driver (`process_pair.sh`, `process_pair_urban.sh`),
  burst finder (`find_bursts.py`), QC (`qc_pair.py`), scene search and
  download helpers (`search_scenes.py`, `download_scenes.py`).
- `snaphu.conf` — the exact snaphu configuration used (Section 2.3, step 4).
- `report/` — pilot QC report (`REPORT.md`), dense-urban retest
  (`URBAN_RETEST.md`) and figures.
- `PROGRESS.md` — processing log.
- `inventory/` — full-run scene inventory, 2017–2025 (273 dates, 539 SLC
  products, ASF search 28 Nov 2026). Planned only; not downloaded.
- `logs/` — processing logs for P1, P2, P3, P3U and the scene download.
- `data/` — pair plan, scene lists and AOI boundary files (.csv, .wkt).
- `products/P3U/` — dense-urban results (coherence, mask, unwrapped phase
  as .npy).
- The SRTM DEM tile (`data/dem/`) is NOT included: it is a standard public
  dataset, freely available from NASA SRTM.

## Raw data (not in this repository)
The raw SLC scenes (~7.9 GB each, ~32 GB total) are NOT included — they
are freely available from the Alaska Satellite Facility (ASF). Product IDs
are given in Table 1 / Section 2.2 of the paper. To download, register for
a free NASA Earthdata account and run:
`EARTHDATA_USER=<user> EARTHDATA_PASS=<pass> python scripts/download_scenes.py`
No credentials are stored in this repository.

## Requirements
ESA SNAP 14 (GPT), snaphu 2.0.5, Python 3 with rasterio and matplotlib.
See `report/REPORT.md` for the exact tool versions and parameters.
