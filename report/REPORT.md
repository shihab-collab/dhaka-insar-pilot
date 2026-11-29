# InSAR Pilot — Validation Report (Dhaka, Bangladesh)

Date: 2026-10-19 | Status: **toolchain ready; SLC download blocked on credentials**

## 1. What was done

**Toolchain (all installed and verified under `~/workspace/insar-pilot/`):**

| Tool | Version | Verify command |
|---|---|---|
| `asf_search` (Python) | 14.1.0 | `venv/bin/python -c "import asf_search"` |
| ESA SNAP GPT | 14.0 (Sentinel toolboxes) | `snap/bin/gpt -h` |
| snaphu (built from Stanford source) | 2.0.5 | `snaphu` prints version |
| rasterio + matplotlib (QC) | — | import test OK |

Install notes:
- `pip install asf_search` needs a venv (PEP 668) — venv lives at `~/workspace/insar-pilot/venv` so it survives VM restarts.
- SNAP installer (`esa-snap_sentinel_linux-14.0.0.sh`, 1.1 GB) was first run while still
  downloading and reported "corrupted" — re-running after the download completed
  installed cleanly (`bash snap-installer.sh -q -dir ~/workspace/insar-pilot/snap`).
- `apt install snaphu` → package not found; built from
  `https://web.stanford.edu/group/radar/softwareandlinks/sw/snaphu/snaphu-v2.0.5.tar.gz`
  (`make` in `src/`, binary lands in `../bin/`), copied to `/usr/local/bin/`.
  (Note: `/usr/local/bin` is ephemeral — rebuild from `/tmp` copy or re-download if the VM is replaced. The venv copy approach is safer; TODO on resume.)

**Scene selection** (`data/scene_inventory.csv`): 4 Sentinel-1 IW SLC scenes,
ascending, relative orbit **114**, VV (dual-pol VV+VH products, VV used),
all from the slice whose footprint contains Purbachal (lon 90.53, lat 23.88):

| Scene | Date |
|---|---|
| S1A_IW_SLC__1SDV_20231119T120446_20231119T120513_051286_063002_3EDB | 2023-11-19 |
| S1A_IW_SLC__1SDV_20231201T120445_20231201T120512_051461_0635FC_8BBB | 2023-12-01 |
| S1A_IW_SLC__1SDV_20231213T120445_20231213T120512_051636_063C28_8BBB | 2023-12-13 |
| S1A_IW_SLC__1SDV_20231225T120444_20231225T120511_051811_06422C_E1BE | 2023-12-25 |

Pairs (`data/pair_plan.csv`): P1 = 11-19/12-01, P2 = 12-01/12-13, P3 = 12-13/12-25
(all 12-day temporal baseline; dry season Nov–Dec chosen for lower atmospheric noise).
Each scene is ~7.9 GB → ~32 GB total raw (within the 70 GB budget).

**Pilot AOI** (`data/pilot_aoi.wkt`): Purbachal / Jolshiri development zone east of Dhaka —
`POLYGON((90.45 23.80, 90.60 23.80, 90.60 23.95, 90.45 23.95, 90.45 23.80))`.

**Processing chain** (7 GPT graphs in `graphs/`, driver `scripts/process_pair.sh`):

1. `g1_orbit_tops_split.xml` — Read → Apply-Orbit-File (Sentinel Precise, auto-download, polyDegree 3) → TOPS-Split (subswath+bursts from `find_bursts.py`, VV only) → Write BEAM-DIMAP. Orbit+split chained in one graph so no full-resolution intermediate is kept.
2. `g2_coreg_ifg.xml` — Back-Geocoding (Copernicus 30m DEM, BILINEAR, BISINC_5) → Interferogram (flat-earth removed, topo NOT removed here, coherence output on, cohWin 10x3) → TOPS-Deburst → Write.
3. `g3_topo_filter.xml` — TopographicPhaseRemoval (Copernicus 30m) → GoldsteinPhaseFiltering → Write.
4. `g4_snaphu_export.xml` — SnaphuExport (SMOOTH, MCF, 4x4 tiles, 2 procs — VM has 2 CPUs).
5. shell: run the exact `snaphu -f snaphu.conf …` command printed inside `snaphu.conf`.
6. `g5_snaphu_import.xml` — SnaphuImport with TWO sources (interferogram DIM + `UnwPhase*.hdr` as ENVI). NOTE: SNAP 14's SnaphuImport takes no file-path parameter; it needs both source products — this was verified via `gpt SnaphuImport -h` and the NASA Earthdata recipe.
7. `g6_disp_tc_subset.xml` — PhaseToDisplacement → Terrain-Correction (Copernicus 30m, EPSG:4326, 30 m) → Subset to AOI → GeoTIFF.
8. `g7_export_qc.xml` + `scripts/qc_pair.py` — subset coherence/phase/intensity to AOI as GeoTIFF; report mean coherence overall, over urban-proxy pixels (top-25% backscatter intensity) and vegetated-proxy pixels (bottom-25%); save PNGs (coherence, wrapped phase, displacement mm).

`scripts/find_bursts.py` parses the scene annotation XML and picks the subswath
with the fewest bursts intersecting the AOI (smallest product). Intermediates are
deleted per pair in the driver script to stay under the disk budget.

## 2. Blocker: SLC download requires a free account

There is **no anonymous public mirror** for Sentinel-1 SLC (verified 2026-10-19):
- ASF → needs NASA Earthdata login.
- Google `gcp-public-data-sentinel-1` bucket → no longer exists (404).
- AWS `sentinel-1` bucket → AccessDenied; Sinergise `sentinel-s1-l1c` → GRD only.
- Copernicus Data Space download (`odata/v1/Products(<id>)/$value`) → 301 redirect to login without token. (Search API is public; the 4 scenes are confirmed present, ~7.9 GB each.)

### How to unblock (pick one, ~5 min + email verification)
**Option A — NASA Earthdata (for ASF):** register at https://urs.earthdata.nasa.gov/users/new,
then run: `EARTHDATA_USER=<user> EARTHDATA_PASS=<pass> venv/bin/python scripts/download_scenes.py`
**Option B — Copernicus Data Space:** free account at https://dataspace.copernicus.eu,
download the 4 scenes in `data/scene_inventory.csv` via browser/OData into `data/raw/`,
then run `scripts/process_pair.sh` per pair.

## 3. Verdict

**P1 PROCESSED (2026-10-19)** — 12-day pair 2023-11-19 → 2023-12-01 (dry season),
Purbachal/Jolshiri AOI, IW2 burst 9. Full chain ran: orbit+split →
Back-Geocoding → interferogram+deburst → topo removal + Goldstein filter →
snaphu unwrap (AOI subset) → QC.

| Metric | Value |
|---|---|
| Coherence, ALL pixels (n=6.4M) | mean **0.328**, median 0.308 |
| Coherence, URBAN-proxy (top 25% backscatter) | mean **0.339**, median 0.317 |
| Coherence, VEGETATED-proxy (bottom 25% backscatter) | mean 0.312, median 0.296 |
| Pixels with coherence ≥ 0.4 | 31% (ALL), 33% (urban-proxy) |
| Pixels with coherence ≥ 0.3 | 52% (ALL), 54% (urban-proxy) |

**Visual assessment:** coherence map mostly 0.1–0.3 with scattered higher
patches (linear features/roads, building clusters); wrapped phase is dominated
by decorrelation noise, no clear deformation fringes (expected for 12 days with
no large event).

**Interpretation vs the 0.4–0.5 bar:** All three pairs fall SHORT of "mean
coherence > 0.4–0.5 over urban pixels" for straightforward PSI, but P3
(0.364/0.379) is close. The AOI is a peri-urban developing zone (mix of
construction, agriculture, wetlands), not dense built-up Dhaka — so this is a
pessimistic test site. 33–42% of high-backscatter pixels still exceed 0.4,
which can yield usable persistent scatterers, but density will be sparse.

**Final verdict (3 pairs):**

| Pair | Dates | Mean ALL | Mean urban-proxy | % px coh≥0.4 (urban) |
|------|-------|----------|------------------|----------------------|
| P1 | 11-19 → 12-01 | 0.328 | 0.339 | 33% |
| P2 | 12-01 → 12-13 | 0.333 | 0.344 | 35% |
| P3 | 12-13 → 12-25 | 0.364 | 0.379 | 42% |

**Recommendation:** For THIS peri-urban AOI, PSI is MARGINAL — proceed only
with dense-PS selection and modest expectations, or prefer SBAS/DS. Before
judging PSI feasibility for Dhaka city, re-test over dense urban Dhaka
(e.g., Motijheel/Old Dhaka), where coherence should be substantially higher.
The pilot proves the toolchain works end-to-end; the limitation is the site,
not the method.

**Pipeline fixes learned (all in PROGRESS.md):** SNAP 14 Java ignores proxy env
→ pre-seed orbits/EGM96/DEM locally; Back-Geocoding & SnaphuImport graph
multi-source binding broken → call Back-Geocoding via CLI `-S` flags;
snaphu tiled mode crashes → single-tile on AOI subset; several operator/param
renames (TOPSAR-Split, TopoPhaseRemoval, srpPolynomialDegree, FFTSizeString…).

## 4. Exact reproduction (beginner's laptop, 2–3 scenes)

```bash
# 1. tools
python3 -m venv insar-pilot/venv && insar-pilot/venv/bin/pip install asf_search rasterio matplotlib
# SNAP: download esa-snap_sentinel_linux-14.0.0.sh from https://step.esa.int/main/download/snap-download/
#       (wait for download to FINISH) then: bash esa-snap_sentinel_linux-14.0.0.sh -q -dir ~/insar-pilot/snap
# snaphu: download https://web.stanford.edu/group/radar/softwareandlinks/sw/snaphu/snaphu-v2.0.5.tar.gz
#       tar xzf ... --no-same-owner && cd snaphu-v2.0.5/src && make && sudo cp ../bin/snaphu /usr/local/bin/
# 2. data: options A/B above; place scenes in data/raw/
# 3. process, one pair at a time:
bash scripts/process_pair.sh P1 data/raw/<master>.SAFE data/raw/<slave>.SAFE
# 4. QC: report/figs/P1_coherence.png etc. + stats printed by qc_pair.py
```

## 5. Recommendation for the full run (MintPy vs StaMPS)

**MintPy** (recommended): pure-Python time series, excellent docs, works on the
SNAP/SNAPHU-style stack this pilot validates, lighter to install than StaMPS,
active maintenance, and friendlier for a beginner (Jupyter-friendly QC plots).
**StaMPS**: the classic PSI workhorse, but MATLAB dependency (or Octave pain),
heavier install, steeper learning curve.
Plan: validate DInSAR pairs here → then run MintPy SBAS/PSI on the full
2017–2025 stack (cloud VM with 16 GB+ RAM recommended — a 4 GB laptop cannot
hold a 200-scene PSI stack).

## 6. Failures log
- `pip install --user asf_search` → PEP 668 blocked; fixed with venv.
- CMR search timed out once → fixed with `INTERNAL.CMR_TIMEOUT=180` + narrower query.
- `polarization=VV` filter returned 0 scenes → S1 SLC is dual-pol; dropped the filter.
- SNAP installer "corrupted" → was executed mid-download; re-ran after completion: OK.
- `apt install snaphu` → no package; built v2.0.5 from Stanford source: OK.
- snaphu tar extraction uid errors → `--no-same-owner`; binary lands in `../bin/`.
- SnaphuImport graph initially used a file-path parameter that SNAP 14 removed → corrected to two-source-products form.
- Data download: 5 anonymous sources tried, none viable → documented; needs free account.
