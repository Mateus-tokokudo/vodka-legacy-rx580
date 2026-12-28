# Bounded final-gather lineage audit (diagnostics only)
V100 0d7cf2a source-key developer build A/B actually selected the rough
specular guard, but the silver bed remained visible in both groups after
61 seconds. The cover's display code mean was 183.44 vs 166.85; the bed
edge 146.31 vs 119.35. Views were not pixel-identical; the right window
also appeared darker. Neither visual quality nor FPS passed. Keep the
previous guard default off. No claim that this is a lighting fix.

In the exact Continued/Legacy source both 2dc364df5d3278b8 and
940c2635dc1312f4 FinalGather programs sample the octahedral probe atlas
and write primary specular at title t1+12 UAV, secondary at +13, unpacked
diffuse +14 and packed diffuse +15. The metadata at +11 sets bit 7 for
zero RIS weight (fallback probe selection). That fallback score omits
the plane-distance weight; a bright probe could leak through an interior
surface. This is a source hypothesis only. The physical producer identity
of 34fb51b8a0312e82 t1+11 SRV (fresh primary specular) remains unresolved.
The gather's t1+12 is not the temporal shader's numeric t1+11; match resource,
host, format, crop and fresh bytes, not a descriptor index alone.

The dedicated diagnostic mode is enabled by all of:
- LARP_RECORD_PROBE_LINEAGE=1
- LARP_RECORD=2dc364df5d3278b8,940c2635dc1312f4,34fb51b8a0312e82
- LARP_RECORD_CROP=0.35,0.35,0.40,0.40 (or a tighter verified ROI).
- F8 once per capture; **automatically stops after eight presented frames**.
  Max three sessions per process, hard cumulative reservation cap 96 MiB
  including footprint alignment allowance, 2 executions/pass/frame and
  48 copies/frame. Refusal or dropped frames remain missing evidence.
  64 MiB readback pool, 8 MiB chunks, no constants, depth, general writer
  tracking, raw buffers, atlas, raster/clear records or pre-F8 texture copies.
  Outside the selected exact mode other recording behavior is unchanged.

Gather texture views: title t1+5/+8/+10 SRVs (norm/roughness, flags,
spec norm/rough), +11..+15 UAVs pre/post. Temporal +5/+6/+8/+9/+11/+15
SRVs and +19/+24 UAVs pre/post. The actual depth/stencil view may be refused
as before. Filter verified promoted .tsrvs/.tuavs table indices, not HLSL
register numbers. Fresh copies before/after use the existing layout-preserving
copy code. No new production shader or runtime policy. The finite reservation
cap is independent of the asynchronous disk-write counter. Metadata/indices
are small additional files; do not interpret byte cap as an exact disk total.

Run only in the matched diagnostic package on idle V100, use previous
identical translation signature if verified, no concurrent compute, no
large new cache or deletion. Keep 1 GiB disk floor. Use same independent bed
save at GI High, confidence=1, ONCE=0, rough guard=0; stationary daytime
capture after settled silver bed, then reset GI and capture freshly dark
bed, then optional third capture when silver returns. Do not press F8
repeatedly; verify automatic stop logs and 8-frame cap. Stop if game fails.
No perf conclusions from diagnostics. No raw texture upload.

Local probe-lineage.py verifies unique earlier same-frame gather/temporal
read identity and actual fresh cropped bytes, optionally reports exact
producer before/after changed pixels and noProbeFound bit on verified R8_UINT
metadata. The script's synthetic fixture passes exact bytes, fallback bit,
reused and mismatched evidence checks. Same-recorded-order identity alone
is not exhaustive GPU or alias proof. For physical bed ROI compare the
matched output and metadata pixel coordinates with nearby wall/cover and
screenshot; do not treat an unrelated crop's average as root cause. If
there is no match, use refused/ambiguous binding receipts to narrow next
writer rather than enable heuristics blindly.
