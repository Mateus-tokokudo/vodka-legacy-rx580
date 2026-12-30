# V100 device-loss isolation – December 30, 2026

These are private development hardware runs reported as aggregate results; no game data, save files or user paths are included. Adapter PCI 10de:1db1 Tesla V100-SXM2-16GB, NVIDIA driver 582.99, 1920×1080 output with XeSS Balanced, FG and DRED off, no screenshot capture. Isolated copied test state and same scripted input sequence where possible. Low background GPU activity was checked. World duration below is measured from the first positive world receipt until device loss, not wall-clock time from launcher startup. FPS is host periodic-statistic median where available, not a frame-time benchmark.

| Package / change | Time from first world receipt | Outcome |
|---|---:|---|
| Released 0.10.0, default launcher, BUILD-ID 09c7c932ddef-20261228184115 | 237.3 s | DEVICE_REMOVED 0x887A0005 |
| Integrated 0.10.1, default launcher, 3516b9ef6da6-20261229173817 | 261.9 s | Same error |
| Integrated 0.10.1, only LARP_MESH_GROUPED_PREP=0 | 325.3 s | Same error, no mixed PREP_FAST calls |
| Minimal 0.10.1, default launcher, 9320528cf576-20261229201029 | 289.6 s | Same error, 21.4 FPS periodic median |
| Minimal 0.10.1, only LARP_COMPUTE_RUN=64 | 261.6 s | Same error, 21.5 FPS periodic median |

The [integrated](https://github.com/cgz12345/vodka-legacy/actions/runs/52575807565) and [minimal](https://github.com/cgz12345/vodka-legacy/actions/runs/52602838066) candidates passed build and package validation, but neither passed a 600-second actual-world stability gate. Released 0.10.0 also reproduces the error. This is not proof that the newer AMD fixes caused the problem; nor is it proof that all packages share the same mechanism. Disabling mixed mesh preparation and enabling compute-run synchronization did not prevent the observed failures. Do not adopt either workaround globally.

In three runs with in-flight pipeline lists, 262, 170 and 106 distinct shader hashes were reported; intersection contained only 9146291b38ea9ce1 (BatchCullInitArgs), a normal repeated culling program, not a fault attribution. Two other runs had no in-flight list receipts. Several first allocation failure observations varied by pool, size and call site (read-back 256 bytes, upload staging 12,042,624 and 33,554,432 bytes); an allocation reporting device loss or a required eight-byte copy failure is not proof that it initiated the fault. No active in-flight list by itself identifies the failing command without hardware breadcrumbs. Last send-as-prepared receipts in all five runs had zero split calls, weakening the hypothesis that splitting itself is necessary. Prior DRED-on run had no device loss, but used a different candidate and is not a matched causal test.

Next: run an exact official 0.9.2-a version control with the same driver and closest matching test state/route. If old version does not reproduce, prioritize source diffs in resource ownership, fence/retirement, and newer host scheduling; if it also fails, investigate an environmental or common path without assigning blame. The new opt-in LARP_HOLD_FREED protects objects named by not-yet-submitted command lists but upstream explicitly reports high memory retention under some conditions. Do not enable globally or as a replacement for targeted validation. DRED comparison should record whether it changes timing/path and must not claim a reproducible cause without a fault receipt. No release decision is made from this audit.

User-facing release remains v0.10.0. New verified RDNA1 fixes and other community leaves remain staged separately until adequate real package validation.
## Official 0.9.2-a control

Official ZIP SHA256 5a38f4dae3e701000c687716b3de4021cbfe59ef7f9f655bb1a3d7700d619213, BUILD-ID 65a06186a950-20261225110622, its own launcher/runtime. On driver 582.99, entered world after slower initial loading and reproduced 0x887A0005 at 363.76 s after first positive world receipt, actual runtime exit -2005270523, launcher exit 0. 21.3 FPS periodic median, 46.9 ms, GPU median 97%, peak 7205 MiB. Actual movement route is not proven identical because loading took longer. This disproves the claim that the issue occurs only on the Continued migration, but does not identify a common mechanism or exclude another regression.

A consequential environment difference: the December 25 [0.9.2-a baseline report](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/tests/reports/vodka-092-v100-1225-48781ba-matrix/REPORT.md) records driver 582.78 with the same package BUILD-ID; current device reports 582.99. Local driver installation history confirms a change on December 27. This is a strong lead, not proof of a driver defect. No driver change or reboot was performed. Current ECC counters report zero and no thermal slowdown counter, no associated display/WHEA event found; these observations do not rule out hardware or driver problems. Avoid changing code or recommending global compatibility toggles solely on this evidence. A matched driver A/B requires the user's approval and a safe rollback plan.

## Matched hardware DRED diagnostic

The exact minimal 0.10.1 ordinary package (BUILD-ID 9320528cf576-20261229201029) was run again with only LARP_D3D12_DRED=hw added. Hardware auto-breadcrumbs and page-fault reporting were confirmed active, FG off, default grouped/mixed mesh preparation active (116 actual PREP_FAST receipts). No screenshots; idle GPU preflight, copied test state and same scripted input. It completed 600.85 seconds in the world and exited normally (runtime and launcher both 0); no device-removal or error entry, hence no GPU-fault breadcrumbs or page-fault allocation receipt. Median periodic host FPS 6.4 (156.4 ms), median GPU 100%, peak 7088 MiB. This represents a major timing/performance perturbation, not a production workaround and not a normal-path stability PASS. Paired ordinary mode failed at 289.6 s. The next discriminating experiment is a verified older-driver A/B, not repeated random toggles. No driver change has been made; no 0.10.1 release.

## Work-count comparison (same existing logs)

The hardware DRED run did not just change frame timing; it also submitted substantially less work during the observed world interval. Sum the periodic send-as-prepared receipt counters only for windows wholly contained between the positive world receipt and the first logged 0x887A0005 (or normal exit). These are the reported send-prep frame counters, not independent presented-frame counts, and the incomplete beginning/end windows are excluded.

| Run | Fully contained seconds | Frame receipts | Calls |
|---|---:|---:|---:|
| Minimal ordinary | 285 | 6023 | 53472 |
| Minimal compute-run 64 | 255 | 5449 | 48882 |
| Integrated scalar prep | 315 | 6483 | 57161 |
| Official 0.9.2-a ordinary | 360 | 7482 | 66990 |
| Minimal hardware DRED (normal exit) | 595 | 3976 | 34311 |

DRED exceeded the wall-clock failure times but did not exceed even the earliest observed failure's measured work count. This is an additional reason not to treat its ten-minute survival as a correctness or stability result. These five observations do not establish a shared frame-count threshold; they further limit the interpretation of the diagnostic. No extra game runs were needed for this comparison.

An external [RTX 2070 Super report #363](https://github.com/cgz12345/vodka-legacy/issues/363) describes sudden degradation and 0x887A0005 on reportedly Continued 1.1.3 and 1.1.4 with hardware RT/RAW reflections. The reporter subsequently [confirmed](https://github.com/cgz12345/vodka-legacy/issues/363#issuecomment-8203978337) these were original Continued builds (not Legacy), and that disabling RT/RAW restores normal launch/performance. The exact beta/build, active driver and failure log remain unverified. Referred to the [upstream tracker](https://git.gtahub.st/ClemEsBot1/vodka-continued/issues). Same HRESULT is not evidence of the same initiating cause. Do not disable hardware RT or alter broad driver policy based on this report.

## RDNA1 cross-check (#362)

[RX 5700 XT 1002:731f report](https://github.com/cgz12345/vodka-legacy/issues/362), exact official 0.10.0 BUILD-ID 09c7c932ddef-20261228184115, reports a 29-minute first run ending in DEVICE_HUNG 0x887A0006. Its attached crash report has the same first failed read-back allocation observation (CreatePlacedResource(buffer), read-backs, heap kind 2, size 256, HRESULT 0x887A0005) as the V100 minimal ordinary run. This is a common failure-observation site, not the initiating command: the generic heap allocation path invokes note_allocation_device_loss inside an error-handling closure after CreatePlacedResource fails. The prior GPU work and precise reason differ. No DRED was collected in that failure.

The separately attached FG-off/grouped-prep-off session log confirms grouped_prep=false, mixed_prep=false, no ERROR/device removal, eight in-world minute summaries (23.7–31.6 FPS), and orderly shutdown. Local memory 5863–6146 MB against roughly 6466–6556 MB budget, kept streamed mip textures declined from 257 to 109; this observation alone is not causation. The later untextured cyan-building session is not included in that log. Existing later-session log requested, if saved. Preserve the narrow scalar geometry mitigation, but do not claim texture-streaming or DEVICE_HUNG solved, and do not identify the memory allocator as the cause solely from the first observed failed API call. No repeat player tests requested.
