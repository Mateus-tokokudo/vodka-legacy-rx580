# Issue #18 — 0.9.2-a four-hour performance log audit

Source: [Astinix's report](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8106447018), 2026-12-26 23:33 UTC. The two text logs in the attached ZIP were read without executing or republishing anything. SHA-256 of the ZIP: `e6b2bceeaf07a49df7225090fd05afb2ebcf81e6df1683f39bb4a25063e67728`. GTX 1070, Windows driver 582.78, build `65a06186a950-20261225110622`. The preceding rotated file is a distinct approximately 51-minute run; the active file is a 252-minute run (19:16:49–23:31 UTC), 2,948 host performance records, 252 minute receipts.

## World-performance trend

Filter the host snapshots to draws/frame >= 5,000, indirect executions >= 4, and zero pipelines being made. Use median reported FPS and draw counts, **not frame-weighted FPS**. Each time block uses elapsed minutes from the first timestamp in the active log.

| Minutes | N | Native FPS | Frame ms | Prepare ms | Draws/frame | Indirect/frame |
|---|---:|---:|---:|---:|---:|---:|
| 15–60 | 263 | 10.20 | 98.30 | 8.90 | 7,197 | 7 |
| 60–120 | 247 | 10.70 | 93.50 | 8.30 | 6,648 | 8 |
| 120–180 | 132 | 8.55 | 117.15 | 10.65 | 8,939.5 | 16.5 |
| 180–240 | 195 | 9.90 | 100.80 | 9.30 | 7,116 | 14 |
| 240–252 | 57 | 10.40 | 96.50 | 9.10 | 6,294 | 8 |

Approximate matched workload: exactly 8 indirect executions and 5,000–6,999 draws/frame: 15–60 minutes 11.7 FPS (21 records), 60–120 10.7 (23), final 12 minutes 11.3 (17). For 7,000–8,999 draws/frame, the corresponding medians are 9.35 (28), 9.4 (26), 9.25 (2, insufficient late sample). This is a coarse workload match, not a controlled scene repeat. No monotonic drop is demonstrated. The middle-session slowdown coincides with more draws and indirect executions.

## Memory / lifetimes

Minute-based medians, MiB unless count.

| Field | 15–59 | 60–119 | 120–179 | 180–239 | 240–252 |
|---|---:|---:|---:|---:|---:|
| Own local GPU memory | 6372 | 6323 | 6657 | 6338 | 6677 |
| Shared GPU memory | 1127 | 1152.5 | 1222 | 1300 | 1252 |
| Local not attributed to pool | 954 | 955 | 986 | 1016 | 1033 |
| Streamed textures | 1154 | 1099.5 | 1324.5 | 1075.5 | 1265 |
| Geometry pieces | 1062 | 1009 | 1200 | 1032 | 1122 |
| Alias layout memory | 1226 | 1226 | 1226 | 1226 | 1226 |
| Held placed-buffer heaps (count) | 152 | 147 | 168 | 154 | 160 |
| Released placed-buffer heaps (count) | 119 | 164.5 | 222 | 264 | 324 |
| Process commit | 18250 | 18213 | 19106 | 18705 | 19058 |
| Pipeline cache entries | 97651 | 97669 | 97674 | 97684 | 97699 |

Peak local own VRAM 6,767 / budget 7,292 MiB (525 MiB margin). Alias layout is constant at 1 layout and 644 members throughout. Unretired tags max 8, retirement queue median 0–15 objects, with transient peaks (945 objects). Shader entries: 19,129 to 19,142. The process commit and VRAM move up and down, and placed-buffer release count rises; this does **not** establish a monotonic resource retention leak. Modest unpooled memory and shared-memory growth deserve continued investigation, but neither is proof of a leak. Session has no actual ERROR log-level line, no device hung or no-frame stall string; GPU timings were not collected, so the reported 0 ms GPU time must not be interpreted as idle GPU.

## Next action

No broad memory purge, shader disable, or cache invalidation is justified from this trace. Existing source-level streaming and resource-lifetime fixes should be compared with this baseline under an identical reproducible route if needed. Continue monitoring unpooled local memory, GPU/CPU heap lifetimes, sustained workload-matched performance and retirement backlog; avoid attributing arbitrary scene changes to elapsed time.
