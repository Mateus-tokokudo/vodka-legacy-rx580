# RX 570 4 GB: original release VRAM estimate, not a measured benchmark (#344/#347)

The report has no runtime log or identified release version. The screenshot shows 4.6–5.2 GB used against a 3.0 GB target. This is reason to investigate residency and streaming pressure, not to increase the target beyond the physical card. The 0.10.0 release launcher estimate was reproduced using the exact released source tree `8cb7406e3b7bede9ca5f3fec88e995e6e52ce197`, Node.js 24, RX 570 vendor ID 0x1002, nominal capacity 4096 MiB, no recorded budget, Series S, FSR, FG off. `model.mjs` calls the existing actual launcher model; output in `results.jsonl`. The estimate is inherited/calibrated mainly on larger cards, not a measurement from this RX 570.

| Output and setting | Estimate, MiB | Estimated Windows budget, MiB | Verdict |
|---|---:|---:|---|
| 1080p Quality, default textures | 5910 | 3136 | over |
| 1080p Performance, two texture levels down | 5555 | 3136 | over |
| 1080p Ultra Performance, two levels down | 5480 | 3136 | over |
| 720p Performance, two levels down | 5360 | 3136 | over |
| 720p Ultra Performance, two levels down | 5360 | 3136 | over |

All twelve combinations remain over the estimated budget. Changing output and texture settings may help in real gameplay, but the existing model predicts at most 550 MiB relief from these changes, not enough to bridge the estimated 2774 MiB initial gap. The estimate floors out on the tested small-card tier; do not promise a 4 GB fit or infer FPS from the difference. The existing `Trim to fit` model suggests texture steps but does not suggest further scale/output changes when their model costs are folded into the base segment. That is a recommendation limitation, not a proven renderer bug. Do not add drastic quality changes or arbitrary budget increases as default fixes. The unused `settings/recommend.rs` in this reconstructed source is not a live module; editing its old upstream card allowlist would not affect the runtime.

A rendering fix needs allocation/eviction evidence split by required targets, streamed textures/geometry, copies, mesh scratch, driver memory and page traffic. The existing [low-VRAM guarded mesh work](../rdna-combined-audit/README.md) has only synthetic WARP coverage, and its optional 168 MiB allocation is not a saving versus the ordinary approximately 140 MiB path. Preserve geometry coverage and barriers. Compared with the existing cache, evaluate warmer same-scene FPS, VRAM use and DXGI budget, paging and stream receipts on actual Polaris 4 GB before claiming a speedup. No runtime code, stability defaults, or release artifact was changed by this audit.
