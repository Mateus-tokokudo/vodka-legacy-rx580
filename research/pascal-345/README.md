# Pascal performance audit (#345)

[Community report](https://github.com/cgz12345/vodka-legacy/issues/345), 2026-12-28. The author reports 19.15 median native FPS on GTX 1080 Ti at 1440p, 30.6 peak sampled FPS, and 33.7 median application presents with 2× MVFG. The 6–7 FPS sample was a **local regression** with DRED/carriers interaction, not a controlled comparison to our official release. No local commits or actual patch files are available from the report yet. No measured speedup is claimed here.

Audited source: exact Continued Legacy candidate tree `f26689d31c7463919f2fa70c9954c19f2b13033e`, built by run 52210093984.

| Community technique | Current code and status |
| --- | --- |
| Command-list carriers; DRED conflict | Already implemented in `host.rs` as explicit `LARP_CARRIERS=1`; default off, refused when DRED, diagnostics, per-list timing enabled. Keep the refusal contract. Compare only normal builds with DRED off (available for crash debugging). |
| Parallel PREP_FAST; root elision; scoped barriers | Already includes grouped and mixed prep, WARP exact byte regression, mesh private root reuse and scoped barriers; do not duplicate. |
| Arena size / ring | `LARP_MESH_ARENA_MB` allows up to 256 MiB, four arenas; ring maximum remains 64. 128/256 slots cannot be enabled simply by changing a constant because masks and slot lifetimes assume 64. Memory budget guard remains. Community exact dynamic GPU packing / guarded HWM is not present as described and should be reviewed from their actual code before porting. |
| Copy-queue uploads | Existing asynchronous copy queue and optional prelude controls. `LARP_HEAP_GAP=4096` already supported; default 2048, spans capped at 256 KiB. This isolated patch adds explicit bounded span sizes (see below); does not change copy queue ownership, gap budget, or default configuration. |
| Vertex recomputation, depth packing, pruning | Already has validated indexed recomputation and opt-in depth/attribute pruning; requires matching shader interface and DXIL validator. Existing eligibility is not proof of 45.6% executed coverage. |
| Guarded fast FP and raw load vectorization | Current translator has non-finite checks, strict float cone logic, contiguous raw SRV coalescing and shader-cache identity keyed on optimization masks. Do not reapply blanket fast FP. Need exact hot shader hashes, input/output fixtures and community code to compare the new optimization rather than assume equivalent. |
| Persistent shader/PSO cache and warm preparation | Already present; existing runtime-only environment exclusion protects cache identities. Need exact implementation to assess differences in internal FXC cache/precaching. |
| Ordered 3×/4× MVFG, RTX/NGX gating, scheduler and NPC dots | Need actual patch and trace receipts to compare semantics and validate; do not claim or switch technology merely from the report. |
| Windows commit headroom | Useful diagnosis, not GPU speedup. Do not modify a player's pagefile or publish a universal configuration from a single report. |

## Independent opt-in span experiment

This patch independently reuses the existing safe coalescer, inspired by the reported larger span. No community source is copied. `LARP_HEAP_SPAN_KB=256|512|1024|2048|4096` caps both spans and padded upload chunks; absent/invalid values retain exactly 256 KiB. Existing `LARP_HEAP_GAP=4096` can be separately tested. Existing 1 MiB cumulative gap budget, protected GPU-owned ranges, ordering, conflict epochs and retake on allocation refusal remain unchanged. The manifest treats the switch as runtime-only; no shader key change.

The new CPU/mock staging tests verify exact bytes, last-writer ordering across overlaps, capacity, cut count, retry tail, no bridged GPU-owned gap and the existing cache identity. Existing coalescing tests are re-run. A larger chunk can increase RAM/VRAM pressure or delay uploads; fewer cuts on a synthetic stream are not a game FPS result. Do not activate by default or mutate the bedroom candidate. Compare 256 KiB versus 1/4 MiB, gap held constant first, then 4 KiB gap, with identical warmed workload, frame gen off, copy queue GPU time, copies/bytes, gap reads, retained/retried bytes, commit, FPS and visual checks.

Continue to favor small bounded changes and real coverage. Wait for the reporter's authorized source patch / precise independent checkpoints before attempting full 128/256 ring or dynamic GPU arena port.
