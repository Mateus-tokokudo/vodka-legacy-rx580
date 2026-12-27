# Stage70: measure compact mesh-only command coverage without another GPU wait

Stage69 can reduce the exact maximum number of packets recorded for
mesh-only pipelines. To distinguish a live benefit from a synthetic one,
the existing opt-in LMB_NOMESH_METRICS recorder interval now reports:

- compact_single_commands: successfully recorded single-title commands
  using actually omitted generic scratch words.
- compact_full_reference_packets: exact counterfactual full layout packet
  count at the same selected scratch bytes and same title group limit.
- compact_recorded_packets: actual compute packets recorded for those
  same commands (raster count must agree).

No baseline comparison is counted for a partial/failed, multi-record,
or inconsistent command. The packet count uses the identical checked
capacity helper as the real iterator. The reference is NEVER used to
size a dispatch or skip a group. All extra calculations are opt-in,
CPU-only and use no allocation or GPU wait. The prior GPU admitted group
and packet counters remain distinct. Compare identical caches, scene,
resolution, frame timings and these counters on physical V100. No FPS
claim before the result.
