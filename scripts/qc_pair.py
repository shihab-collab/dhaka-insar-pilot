#!/usr/bin/env python3
"""QC for one processed pair.

Reads products/<PAIR>/displacement.tif (unwrapped LOS displacement, metres)
and products/<PAIR>/qc_stack.tif (phase, coherence, intensity subset to AOI).
Reports:
  - mean coherence overall
  - mean coherence over 'urban proxy' pixels (high backscatter intensity)
  - mean coherence over 'vegetated proxy' pixels (low backscatter intensity)
  - displacement stats
Writes PNGs: coherence map, wrapped phase (from qc stack), displacement map.

Urban/vegetation split via intensity is a PROXY for this pilot (no land-cover
map used); documented as such in the report.
"""
import sys, os
import numpy as np

PAIR = sys.argv[1]
PILOT = "/home/hatch/workspace/insar-pilot"
PROD = f"{PILOT}/products/{PAIR}"
os.makedirs(f"{PILOT}/report/figs", exist_ok=True)

import rasterio

def read_first(path):
    with rasterio.open(path) as src:
        return src.read(1).astype(np.float64), src.profile

disp, prof = read_first(f"{PROD}/displacement.tif")
print(f"displacement.tif shape={disp.shape} valid={np.isfinite(disp).sum()}")

# qc_stack bands: find coherence + intensity by name
coh = inten = phase = None
with rasterio.open(f"{PROD}/qc_stack.tif") as src:
    names = src.descriptions
    print("qc_stack bands:", names)
    arr = src.read()
    for i, n in enumerate(names):
        nl = (n or "").lower()
        if "coh" in nl and coh is None:
            coh = arr[i].astype(np.float64)
        if ("intensity" in nl or "sigma" in nl) and inten is None:
            inten = arr[i].astype(np.float64)
        if "phase" in nl and "unw" not in nl and phase is None:
            phase = arr[i].astype(np.float64)

def stats(a, mask=None, name=""):
    v = a[mask] if mask is not None else a
    v = v[np.isfinite(v)]
    if v.size == 0:
        print(f"{name}: no valid pixels"); return
    print(f"{name}: n={v.size} mean={v.mean():.3f} median={np.median(v):.3f} "
          f"std={v.std():.3f} p10={np.percentile(v,10):.3f} p90={np.percentile(v,90):.3f}")

stats(coh, name="coherence ALL")
if inten is not None:
    iv = inten[np.isfinite(inten)]
    hi, lo = np.percentile(iv, 75), np.percentile(iv, 25)
    urban = np.isfinite(coh) & (inten >= hi)
    veg = np.isfinite(coh) & (inten <= lo)
    stats(coh, urban, "coherence URBAN-proxy (top 25% intensity)")
    stats(coh, veg, "coherence VEGETATED-proxy (bottom 25% intensity)")
stats(disp, name="displacement[m] ALL")

# PNGs
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def save_png(a, title, fname, cmap="viridis", vmin=None, vmax=None):
    plt.figure(figsize=(7, 6))
    m = np.ma.masked_invalid(a)
    plt.imshow(m, cmap=cmap, vmin=vmin, vmax=vmax)
    plt.colorbar(shrink=0.8); plt.title(f"{PAIR} {title}"); plt.axis("off")
    plt.tight_layout(); plt.savefig(fname, dpi=110); plt.close()
    print("wrote", fname)

F = f"{PILOT}/report/figs"
if coh is not None:
    save_png(coh, "coherence", f"{F}/{PAIR}_coherence.png", vmin=0, vmax=1)
if phase is not None:
    save_png(phase, "wrapped phase [rad]", f"{F}/{PAIR}_phase.png", cmap="hsv", vmin=-np.pi, vmax=np.pi)
save_png(disp * 1000.0, "LOS displacement [mm]", f"{F}/{PAIR}_displacement.png", cmap="RdBu_r")
print("QC done for", PAIR)
