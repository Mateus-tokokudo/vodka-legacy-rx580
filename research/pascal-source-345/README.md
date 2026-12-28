# Pascal source review (#345), phase A

Credit: [blazn56ace's source-only series](https://github.com/cgz12345/vodka-legacy/issues/345#issuecomment-8153298989), authored locally as VODKA Opt Swarm. The community attachment (150,535 bytes, SHA256 `d4906a8fe38dbde0d2a787bac043875903115f061d448c28ffe911a4a77ffc4b`) is a filtered 12-patch series across 56 source files. Archive CRC, member types, paths and sizes were verified. We did not execute the author's files or redistribute their attachment. Their local base 180702878516e3b1aacf636a9bd2785ec583fd3e is not available as a public commit in this repository (GitHub 422); the first patch excludes 24 replacement shader changes pending provenance and two local scripts. The filtered export does not reproduce the author's full HEAD.

The current target is the complete Continued **1.1.3** combined source tree `b24365196b4d4b2b3121fea003a3fe5c97913a1d`. All ten preceding patch digests and tree identities were reproduced before checking the incoming series. Individual patches 07 and 12 apply cleanly to this tree in isolation; other patches have context conflicts or depend on earlier local changes. Clean applicability is not correctness. No wholesale cherry-pick.

| Incoming patch | Initial review disposition |
|---|---|
| 01 GP102 gating, HLSL optimization, cache/prewarm | Split and inspect per subsystem. Multiple overlaps with upstream runtime, launcher, lighting, cache identity and barrier changes. Omitted shaders remain excluded. |
| 02 & 03 default fused/indexed and rollback | Indexed default was explicitly rejected by contributor for visual/perf regression; do not turn on or replace guarded modes. |
| 04 128-slot ring | Our independently ported 128 mode has exact adapter, budget, and WARP validation; retain that instead of global change. |
| 05 & 06 256 slots, heap scatter, batched prep and copy queue | Preserve explicit rollback of scatter/prune defaults; audit ring ABI and exact cache/copy ownership, not blindly set defaults. |
| 07 3x/4x MVFG | Applies cleanly but changes local presentation order and frame generation behavior. Not evidence of native FPS. Deferred until isolated pacing and temporal tests. |
| 08 exact-HWM dynamic arenas | High-value potential; needs independent host/shader ABI, overflow/capacity, lifetime and readback tests. No geometry truncation accepted. |
| 09 pixel-only UAV batching | Requires precise resource dependency/ordering proof, not default. |
| 10 scheduler/carriers | Potential gains, major queue/fence/barrier retirement changes. Current opt-in carriers and diagnostics restrictions stay intact. |
| 11 batched indexed backend | High-value potential; requires complete fast CS/VS pairing, root map/cache, render equivalent and error fallback proofs; no unsupported wave bypass. |
| 12 strict geometry arithmetic | Ported first in isolation. Original patch SHA256 `1241e4fc4c9e7347eb415446642f9425d47047f9c161b8f4dab351c033c74425`, local commit `744386183f18afe343a1c63581ebaabf36ef5fcc`. |

## First narrow port: strict geometry outputs

Native vertex and mesh output dataflows already mark semantic kinds 3,4,5,17,18,19 as strict. Emulated mesh vertex/primitive data is exported through rawBufferStore.i32 instead, so that path lacked the equivalent backward-cone seed. With enabled non-strict FMad contraction, a depth-equal prepass and G-buffer path could disagree. This is a plausible cause of reported distant NPC speckles, not evidence for #18's whole-scene disappearance. Keep the optimization for unmarked shading lanes.

Adapt the contributor's isolated patch: carry semantic strictness during slot sort/dedup/conversion and note the exact written payload lanes of each raw store; include those lanes in the same strict backward cone. Validate the call name and emitted write mask, use opcode-inclusive payload positions 4–7. Unknown masks remain conservative. No default optimization flags, raster bindings, DXIL validator acceptance, native output semantics or FPS settings changed. NonRT/mesh shader cache keys follow the translator source digest; the manifest shortcut is disabled for global mesh emulation and noRT already. Actual image behavior remains unverified.

Tests: contributor's two-lane fixture (strict position fmul/add remains unfused; non-position shading contracts), plus four-lane and written-mask fixture. CI requires each exact test result, previous actual WARP tests, launcher rebuild, and sealed package. Local replay and diff checks passed; compiler is unavailable on this cloud host, so Windows CI is authoritative. New patch SHA256 `f270d6fd0db60e0c151d1b69c292eabe1c2a53c057b049770f72af1b7ee91b7d`, result tree `4212726aaea4ec7542d58ad39ba7897d9e739aa2`.

The author's reported 27.86→18.42 ms mesh time, 76.71→63.63 ms graphics queue, indexed backend +19.1% native FPS, and 19.15 FPS measured median are historical contributor summaries, not verified results of this source-only export or our port. No external test invitation, release, or replacement of the current V100 internal candidate.

## Supplement 00: bounded cache-key port

[blazn56ace's engineering handoff](https://github.com/cgz12345/vodka-legacy/issues/345#issuecomment-8155009809) (archive SHA256 57b313490cc0789a083f1e8cfe473c0106adcc2aad5378850758b2acd94bc999) identifies the imported local root as 5b8b91e3998734acde885c89648f3939f6c7e6f2, tree 28b59a98609394d8e9d263c0adea6b3fae94688c. The optimized local 1807028 has tree 8abca1a98dcbda0530ab3a181bddcaa4512c6f71. These are contributor identifiers, not verified public baselines. The recovered LF patch 00 hashes to 179ba1f3fd57a27f43b1ad32c52275bd34183eaf422f4a277fcb111b3338db1d. The handoff references a separate 15-capture archive, which was not in the 44 supplied files. No third-party scripts were run.

Adapt only the segmented hash input from the 17-file patch. The two shader key constructors now stream the original versioned byte sequence without allocating and copying a container-sized concatenation. No changes to cache trust, writer queues, ambient policy, GPU ownership or non-AMD barrier/root defaults. The new test compares source and output keys with independently concatenated inputs across both flags and 11 lengths. This is an allocation reduction, not a measured FPS improvement.

The export applies on 4212726aaea4ec7542d58ad39ba7897d9e739aa2. Its SHA256 is a00d0b203339fddfc61f432a4838b19842869fcbd2042fef7afb497619869868 and its tree is bd92c294c5cd082a9435f7ef9127a6c89c74a486.
