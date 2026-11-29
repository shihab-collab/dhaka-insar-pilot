#!/usr/bin/env bash
# Pilot DInSAR processing for ONE pair using SNAP GPT + snaphu.
# Usage: process_pair.sh <PAIR_ID> <MASTER_SAFE_or_zip> <SLAVE_SAFE_or_zip>
# Produces GeoTIFFs in products/<PAIR_ID>/: coherence, interferogram,
# unwrapped displacement. Cleans intermediates to stay under disk budget.
set -euo pipefail
PILOT=/home/hatch/workspace/insar-pilot
GPT="$PILOT/snap/bin/gpt"
PAIR=$1; MASTER_IN=$2; SLAVE_IN=$3
WORK=$PILOT/work/$PAIR
PROD=$PILOT/products/$PAIR
mkdir -p "$WORK" "$PROD"
log() { echo "[$(date +%H:%M:%S)] $PAIR $*"; }

# 0a. Sync SNAP auxdata (orbits, EGM96) from persistent workspace copy,
# because /root/.snap does NOT survive VM restarts.
if [ -d "$PILOT/auxdata" ]; then
  mkdir -p /root/.snap/auxdata
  cp -rn "$PILOT/auxdata/"* /root/.snap/auxdata/ 2>/dev/null || true
  log "auxdata synced"
fi

# 0. unzip if needed
prep() {
  local in=$1 out=$2
  if [[ "$in" == *.zip ]]; then
    log "unzipping $in"
    unzip -q -o "$in" -d "$WORK/raw" && echo "$WORK/raw/$(basename "$in" .zip).SAFE" > "$out"
  else
    echo "$in" > "$out"
  fi
}
prep "$MASTER_IN" "$WORK/master.safe.txt"
prep "$SLAVE_IN" "$WORK/slave.safe.txt"
MSAFE=$(cat "$WORK/master.safe.txt"); SSAFE=$(cat "$WORK/slave.safe.txt")

# 1. find bursts covering AOI (use master annotation)
read -r SEL <<< "$("$PILOT/venv/bin/python" "$PILOT/scripts/find_bursts.py" "$MSAFE" "$PILOT/data/urban_aoi.wkt")"
# SEL looks like: SUBSWATH=IW2 BURSTS=4,5  (used for logging; the graph
# selects bursts itself via wktAoi, which is more robust than burst indices)
SUBSWATH=${SEL#SUBSWATH=}; SUBSWATH=${SUBSWATH%% *}
BURSTS=${SEL#*BURSTS=}
WKT=$(cat "$PILOT/data/urban_aoi.wkt")
log "AOI bursts: subswath=$SUBSWATH bursts=$BURSTS"

# 2. Apply orbit + TOPS-Split per scene (one graph, no full-res intermediate kept)
for tag in master slave; do
  if [ "$tag" = master ]; then IN=$MSAFE; else IN=$SSAFE; fi
  $GPT "$PILOT/graphs/g1_orbit_tops_split.xml" \
    -Pinfile="$IN" -Psubswath="$SUBSWATH" -PwktAoi="$WKT" \
    -Poutfile="$WORK/${tag}_split.dim" >> "$PILOT/logs/${PAIR}.log" 2>&1
done
log "orbit+split done"

# 3. Back-Geocoding via direct CLI (the graph <sources> binding fails for this
# operator in SNAP 14 with "Source product not found"; -S flags work)
DEMFILE="$PILOT/data/dem/N23_00_E090_00_DEM.tif"
$GPT Back-Geocoding \
  -SsourceProduct="$WORK/master_split.dim" \
  -SsourceProduct.1="$WORK/slave_split.dim" \
  -PexternalDEMFile="$DEMFILE" -PexternalDEMNoDataValue=-32767 \
  -PdemResamplingMethod=BILINEAR_INTERPOLATION \
  -PresamplingType=BISINC_5_POINT_INTERPOLATION \
  -PmaskOutAreaWithoutElevation=true \
  -PoutputRangeAzimuthOffset=false -PoutputDerampDemodPhase=false \
  -PdisableReramp=false \
  -t "$WORK/bgc.dim" >> "$PILOT/logs/${PAIR}.log" 2>&1
log "back-geocoding done"

# 3b. Interferogram + TOPSAR-Deburst (single-source graph)
$GPT "$PILOT/graphs/g2b_ifg_deburst.xml" \
  -Pinfile="$WORK/bgc.dim" -Poutfile="$WORK/ifg.dim" >> "$PILOT/logs/${PAIR}.log" 2>&1
log "ifg+deburst done"

# 4. Topo phase removal + Goldstein filter
$GPT "$PILOT/graphs/g3_topo_filter.xml" \
  -Pinfile="$WORK/ifg.dim" -PdemFile="$DEMFILE" \
  -Poutfile="$WORK/ifg_filt.dim" >> "$PILOT/logs/${PAIR}.log" 2>&1
log "filter done"

# 5. Snaphu export -> unwrap -> import
mkdir -p "$WORK/snaphu"
$GPT "$PILOT/graphs/g4_snaphu_export.xml" \
  -Pinfile="$WORK/ifg_filt.dim" -PtargetFolder="$WORK/snaphu" >> "$PILOT/logs/${PAIR}.log" 2>&1
cd "$WORK/snaphu"
# run the exact snaphu command suggested inside snaphu.conf
SNAPHU_CMD=$(grep -m1 -oE "snaphu -f snaphu.conf [^ ]+ [0-9]+" snaphu.conf || echo "")
if [ -n "$SNAPHU_CMD" ]; then
  log "running: $SNAPHU_CMD"
  $SNAPHU_CMD >> "$PILOT/logs/${PAIR}.log" 2>&1
else
  PHASE_IMG=$(ls *.snaphu.img 2>/dev/null | head -1)
  NLINES=$(grep -m1 -i "nrow\|nlines" "${PHASE_IMG%.img}.hdr" | grep -oE "[0-9]+" | head -1)
  snaphu -f snaphu.conf "$PHASE_IMG" "$NLINES" >> "$PILOT/logs/${PAIR}.log" 2>&1
fi
cd - > /dev/null
UNW_HDR=$(ls "$WORK/snaphu"/UnwPhase*.hdr 2>/dev/null | head -1)
log "unwrapped hdr: $UNW_HDR"
$GPT "$PILOT/graphs/g5_snaphu_import.xml" \
  -Pifgfile="$WORK/ifg_filt.dim" -Punwhdr="$UNW_HDR" \
  -Poutfile="$WORK/unw.dim" >> "$PILOT/logs/${PAIR}.log" 2>&1
log "snaphu import done"

# 6. Displacement + terrain correction + AOI subset -> GeoTIFF
$GPT "$PILOT/graphs/g6_disp_tc_subset.xml" \
  -Pinfile="$WORK/unw.dim" -PdemFile="$DEMFILE" \
  -Poutfile="$PROD/displacement.tif" >> "$PILOT/logs/${PAIR}.log" 2>&1
log "displacement GeoTIFF done"

# 7. Export coherence + wrapped phase + intensity subset to AOI as GeoTIFF for QC
$GPT "$PILOT/graphs/g7_export_qc.xml" \
  -Pinfile="$WORK/ifg_filt.dim" -Poutfile="$PROD/qc_stack.tif" >> "$PILOT/logs/${PAIR}.log" 2>&1
log "qc stack GeoTIFF done"
# 7b. Run QC stats + PNGs (needs products in place)
"$PILOT/venv/bin/python" "$PILOT/scripts/qc_pair.py" "$PAIR" 2>&1 | tee -a "$PILOT/logs/${PAIR}.log"

# 8. Cleanup intermediates (keep split products + final GeoTIFF)
rm -rf "$WORK/ifg.dim" "$WORK/ifg.data" "$WORK/ifg_filt.dim" "$WORK/ifg_filt.data" \
       "$WORK/unw.dim" "$WORK/unw.data" "$WORK/snaphu"
log "cleaned intermediates; products in $PROD"
du -sh "$PILOT" | awk '{print "pilot dir now: " $1}'
