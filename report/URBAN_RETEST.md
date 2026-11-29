# Dense-Urban Dhaka Coherence Retest (P3U)

Date: 2026-10-19 | Pair: **P3U = 2023-12-13 → 2023-12-25** (12-day, dry season;
same master/slave scenes as peri-urban P3 — best-behaved pair of the first pilot).

## Why retest
The first pilot (P1–P3) ran over a peri-urban AOI (Purbachal/Jolshiri) and found
MARGINAL coherence for PSI (urban-proxy means 0.339 / 0.344 / 0.379). That AOI is
a pessimistic site (fields, wetlands, construction). This retest runs the IDENTICAL
chain over dense urban Dhaka to answer: is city coherence sufficient for PSI?

## AOI
`data/urban_aoi.wkt`:
`POLYGON((90.38 23.71, 90.44 23.71, 90.44 23.77, 90.38 23.77, 90.38 23.71))`
≈ 6.5 × 6.7 km over Motijheel / Old Dhaka / central Dhaka.
Backup of peri-urban AOI kept at `data/pilot_aoi_periurban.wkt`.

Coverage check: scenes (rel. orbit 114) cover the AOI —
`find_bursts.py` → `SUBSWATH=IW2 BURSTS=8,9` (master 2023-12-13). No new downloads.

## Chain
Same 7 graphs + driver as the first pilot (`scripts/process_pair_urban.sh`
= `process_pair.sh` with AOI path swapped to `data/urban_aoi.wkt`;
`find_bursts.py` now takes an optional AOI path argument).
Products: `products/P3U/` (displacement.tif, qc_stack.tif);
figures: `report/figs/P3U_*.png`.

## Results — P3U (2023-12-13 → 2023-12-25, 12-day, dry season)

Coherence computed per-pixel from the product's own tie-point lat/lon grids
(explicit AOI mask, lon 90.38–90.44 / lat 23.71–23.77 — the SNAP `Subset`
+`geoRegion` on radar-geometry products was found unreliable, so the mask was
built in Python; see "Pipeline notes").

| Metric | P3U (dense urban) | P3 peri-urban (same dates) |
|---|---|---|
| Coherence ALL mean (median) | **0.542** (0.564), n=789,550 | 0.364 (0.345), n=6.4M |
| Coherence URBAN-proxy mean (median) | **0.587** (0.619) | 0.379 |
| Coherence VEGETATED-proxy mean | 0.510 | 0.341 |
| % px coh ≥ 0.4 (urban-proxy) | **78%** | 42% |
| % px coh ≥ 0.3 (urban-proxy) | 87% | 61% |
| % px coh ≥ 0.4 (ALL) | 74% | 40% |

Visual: `report/figs/P3U_coherence.png` shows dense, structured high coherence
(green/yellow, 0.5–0.8) across the city with linear features (roads/river);
`P3U_phase.png` shows the wrapped phase. Night-and-day vs the peri-urban
pilot's mostly 0.1–0.3 noise field.

QC note on unwrapping: snaphu (single-tile, AOI crop, 2.9M px) completed in
2m39s, but the unwrapped field carries a strong azimuth phase ramp (~34 cycles
across the crop; row medians 7→203 rad, column medians flat) — physically
implausible as 12-day deformation, so orbital/residual ramp, not signal. The
full run will need ramp/deramp correction and careful reference selection.
Coherence (the PSI-feasibility metric) is unaffected.

## Verdict — PSI: YES for dense urban Dhaka

The bar was "mean coherence > 0.4–0.5 over urban pixels". Dense-urban Dhaka
clears it comfortably: urban-proxy mean **0.587** (above the top of the bar),
78% of urban-proxy pixels ≥ 0.4. The peri-urban result (0.379) was a
pessimistic site effect, not a Dhaka effect.

**Recommendation for the full 2017–2025 run: PSI as the primary method over
built-up Dhaka** (dense PS network expected), with SBAS/DS as a complement for
peri-urban fringe where coherence drops. MintPy remains the recommended stack.

## Pipeline notes (fixes learned this round)
- `find_bursts.py` now takes an optional AOI path argument; new driver
  `scripts/process_pair_urban.sh` (copy of `process_pair.sh` using
  `data/urban_aoi.wkt`). Peri-urban AOI backed up at
  `data/pilot_aoi_periurban.wkt`.
- **Do NOT trust SNAP `Subset`+`geoRegion` on radar-geometry (pre-TC)
  products** — it returned a wrong region (bounds did not match the AOI).
  Subset only AFTER Terrain-Correction, or build the AOI mask in Python from
  the product's tie-point lat/lon grids (done here via bilinear interpolation
  of the 11×21 grids).
- **Terrain-Correction operator fails in this SNAP 14 build** with
  `java.lang.ArithmeticException: / by zero` at graph init (tested with and
  without BandSelect, on ifg_filt.dim). Geocoded products therefore cannot be
  produced via TC here — workaround with Python-side masking/geocoding, or
  investigate on the full-run machine.
- `SnaphuExport` writes into `$targetFolder/<product>/` (not `$targetFolder/`
  directly) — the driver's `grep snaphu.conf` in `$WORK/snaphu` misses it;
  run snaphu from the actual subdirectory. Also: single-tile only
  (NTILEROW=NTILECOL=1, NPROC=1) — tiled mode child crashes; drop the bogus
  `CORRFILE .snaphu.img` line SNAP writes.
- g4b/g6/g7 graphs had the peri-urban `geoRegion` hardcoded — now
  parametrized as `${wktAoi}` (pass `-PwktAoi`).
- `snaphu` binary must be on PATH from `insar-pilot/bin/` (`/usr/local/bin`
  copy does not survive VM restarts).

## Implication for the full 2017–2025 run
1. **Method: PSI-first for Dhaka city.** Coherence supports a dense PS network;
   expect far better PS density than the peri-urban pilot suggested.
2. **AOI strategy:** process the full metropolitan envelope, but expect
   coherence (and PS density) to fall off toward agricultural/wetland fringe —
   plan SBAS/DS there or accept sparser coverage.
3. **Compute:** the chain is proven; the full stack (~200 scenes) still needs
   the cloud VM (16 GB+ RAM). The SNAP 14 TC bug should be re-tested there —
   if it persists, do geocoding/masking in Python (proven here) or via MintPy.
4. Products: `products/P3U/` (`aoi_coh.npy`, `aoi_phase.npy`, `aoi_mask.npy` —
   coherence/phase/mask on the exact urban AOI in radar geometry; no
   `qc_stack.tif` because the g7 radar-geometry subset was unreliable —
   stats were computed directly from the masked arrays);
   figures: `report/figs/P3U_coherence.png`, `P3U_phase.png`.
