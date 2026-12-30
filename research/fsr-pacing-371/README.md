# #371 RX 5700 XT 0.10.1 — FSR pacing, streaming and camera

[Active report #371](https://github.com/cgz12345/vodka-legacy/issues/371) is the same author/body/attachments as closed #369 and #370. Count one tester. User reports improvement from 0.9.2-a with FG disabled, FSR 2× unstable/flickering, XeSS more stable with trails, fast-driving low-detail geometry/texture streaming and phone preview black.

## Exact physical evidence

Public launcher.log SHA256 `8afa0e26444a1e6d9d73b2821f0bddb46f37746fabefd009e3189edf7deaa070` (spaces only for display; 4,627,386 B), 12 build banners all stock 0.10.1 `e8fc10ccf9fd-20261229215241`, driver 32.0.21045.29003, AMD 1002:731f, 8150 MiB dedicated. Ten world-start Mesh buffer receipts all default scalar, grouped=false, mixed=false, four 64 MiB arenas, 268 MiB pool; no ERROR in file. This corroborates the shipped targeted RDNA1 policy, not a universal GPU or all-geometry fix. FPS not comparable across scenes/settings. Eleven starts gameplay, one shader preparation. Selected observations from actual log:

| Run UTC start | SR / actual FG | world minute samples | median native FPS |
|---|---|---:|---:|
| 10:17:38 | FSR Balanced / XeFG 2× | 5 | 21.7 |
| 10:44:43 | FSR Balanced / FSR FG 2× | 2 | 26.75 |
| 11:01:42 | XeSS Balanced / FSR FG 2× | 1 | 27.2 |
| 11:03:45 | FSR Balanced / Off | 1 | 32.2 |
| 11:05:38 | FSR Native / FSR FG 2× | 2 | 16.25 |
| 11:08:46 | FSR Ultra Quality / XeFG 2× | 3 | 20.2 |
| 11:15:26 | FSR Performance / FSR FG 2× | 2 | 19.25 |
| 11:18:13 | XeSS Performance / MVFG requested 4×, capped 2× | 1 | 28.1 |
| 11:20:11 | FSR Balanced / MVFG requested 3×, capped 2× | 1 | 25.6 |
| 11:24:50 | FSR Balanced / FSR FG 2× | 4 | 23.5 |

22 world minute samples: native median 23.1 FPS, local usage median 6029.5 MiB vs dynamic budget median 5969 MiB, 12/22 over budget; max excess 1020 MiB. Last FSR run at 11:25:37 reported pool pressure level 4/4; last world report local 6048 vs budget 6005 MiB, alias shared pool1286, texture objects949, geometry810, streamed textures766, title copies319, outside pool1328. Settings texture detail already 2 levels down; texture streaming low, draw scale 50%, no RT, async disabled. Absolute physical 8 GB is not DXGI's fluctuating local budget. Compaction `no_room` counts cumulative **moves refused for room**, not missing textures; no direct causal proof for the road/vehicle loading. Existing `LARP_STREAMING_RECEIPTS=1` can disambiguate mip/piece/compaction events without changing policy; no forced test. The low-memory LITE direction mentioned by user is relevant but current release already has shared pressure hysteresis, streamed-target credit, aggressive mip relief and pool compaction. A further broad mip cap would worsen visible detail. Investigate live non-texture occupancy, actual geometry/stream receipt first.

Three inspected screenshots: 0D7540D4F2255528D5497C7225A664985C4650C11AB18BC94C141D972B8DC325 (3,405,471 B) XeFG 41 shown/21 native, 1472×832→1920×1080, coarse white truck geometry and ghosted car/road; budget warning 5.9/5.8GB. C94D618A953DEE5514E8FCE97AD7E8BAB4A852C45EAED3052DACD5D30A4516D5 (529,396 B) FSR 38/24, 1120×624, black camera preview filtered 1/17, visible focus/UI/gallery controls. 306E2BE53EBC000A8C95576B3AF8944565B63E3E6419A168727494B580F9B025 (4,273,654 B) FSR 34/23 (~1.5×), city character with normal body, visible surface noise, budget 5.9/5.9GB. Still images do not prove flicker or pipeline causality; no synchronized frame/log IDs.

## FSR frame-generation receipts

Filter each FSR run to interval reports with positive successful generation and zero missing inputs; these are selected intervals, not complete sessions. Both SR and actual FG are separate settings. In the last FSR Balanced + FSR 2× run, 39 intervals: 4794 real, 4659 generated, 3599 actually presented, 1060 dropped, 135 cadence warmups, 1853 resets, zero FSR SDK generation failure; approximate actual 1.75×. Earlier FSR native+FG 23 such intervals: 1832 real, 1373 generated, 914 presented, 459 dropped, 459 cadence warmups; ~1.50×. Other FSR settings ~1.75–1.86×, not controlled. XeFG continuous accepted windows medians 20.6/38.8 (57 windows) and 18.9/36.1 (35). SR history logs: 197 FSR emitted 120-dispatch blocks (23640 represented), 3906 frame gap resets (3898 exact +2); XeSS 22 blocks (2640 represented) 599 gaps (597 exact +2). Blocks are emitted only when relevant resets occurred, not whole-session rates. Do not treat one-forward gaps as safe to ignore without exact two-frame motion continuity or claim FSR temporal reset alone explains flicker. The existing XeSS SR experiment does not cover FSR.

Exact source `dlssfg.rs:2923–2930`: generated PC FG picture is discarded after successful generation if the cadence denies it (previous picture caught up or spacing) or if generated picture show/deadline is unavailable. Current (aggregate dropped) does not separate these. It is not SDK compute failure. The FSR pacing leaf `fsr-drop-reasons.patch` SHA256 `b8918e0d55e2069d149c047fee9802cd574371991385e780ab1b3c1a587c31d2` partitions ordinary-build existing total into catch_up, spacing, show_unavailable counters: one increment per actual old drop; total derived from drained classes; diagnostic builds keep original total. No deadline, history, picture, or FG behavior changes, no extra wait or lock. Add exact unit test for partition and existing pair deadline regression. Integrated-only CI pending. Never disable the deadline or past-frame safety checks just to report 2×. [Maintainer reply](https://github.com/cgz12345/vodka-legacy/issues/371#issuecomment-8220234663).
