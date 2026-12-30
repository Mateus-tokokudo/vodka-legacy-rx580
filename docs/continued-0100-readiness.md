# 0.10.0 preparation — Continued 1.1.3 only

## Final release outcome (2026-12-28 UTC)

**Published** [v0.10.0](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.0) at 19:07:51 UTC. The earlier preparation notes below are historical and do not override the actual released state. The tag points to wrapper `f57d9a1ca2b18c9f54c60494d72982f62190ae87`; the exact reconstructed source is commit `09c7c932ddef7603ba8956f68cd78b46e6715dab`, tree `8cb7406e3b7bede9ca5f3fec88e995e6e52ce197`. [Final CI](https://github.com/cgz12345/vodka-legacy/actions/runs/52358806282) completed successfully. Runtime and launcher BUILD-ID `09c7c932ddef-20261228184115` matched. Normal runtime `shader-key --diff --require-equal` verified all five independently generated profiles (25,904 programs each); the source-only command rejected the runtime as expected.

The final Windows package SHA-256 is `be3d48e4abcce12264c3e5f0ce2f6cda4040bbe28297ec7a212e8e98223fe9ef`; the exact source ZIP SHA-256 is `85980b76eaf0a8901b0aa83725276da9251238f88b5f91be6d66d514a7317ed6`. All five release assets were checked against GitHub's uploaded digests before publication.

Final actual Tesla V100 16 GB smoke: 300 seconds, Series S, 1080p XeSS Balanced, FG off, non-RT and the previously tested custom SSGI profile. Cold shader preparation completed; exterior rendered normally in reviewed samples. Exit code 0, no logged ERROR/panic/device removal or stall. Fifteen settled porch windows averaged 21.58 FPS (21.2–22.1); 37 ready world windows including transitions averaged 20.38 FPS (14.5–22.1). This is a limited smoke test; the bedroom was not reached, and the previous silver-bed and local illumination issues are explicitly unresolved. No further release is implied by this document.

## Historical preparation notes

Internal review. No release approval. Runtime wrapper 6671d169bb28fbf1e61997a568740ef81183f5a7, [combined CI](https://github.com/cgz12345/vodka-legacy/actions/runs/52321123577). The source artifact 18014928555 has SHA256 15d609fe88e4397791e0ff47e2506921b577ffa2ab046edadb019b50134994c9. Local replay verified the f26689d31c7463919f2fa70c9954c19f2b13033e base and [all 11 patch digests and trees](../research/combined-followup/README.md) through 4212726aaea4ec7542d58ad39ba7897d9e739aa2. No new runtime diff in this audit.

## Open PRs as of December 28

No current PR targets vodka-continued-dev. Do not merge an old manifest or publication workflow to claim credit for already adapted work.

| PR and head | Disposition on the combined tree |
|---|---|
| [144](https://github.com/cgz12345/vodka-legacy/pull/144) 1e1b41baa66f | lucabae's Polaris state corrections were adapted earlier. pipeline/host.rs retains forced-sample, blend/cache and sampler regression tests. Keep legal PSOs intact. |
| [163](https://github.com/cgz12345/vodka-legacy/pull/163) 83bc33a73a09 | rafabots' first-unconfirmed retirement evidence is already in host.rs, including retirement_check_identifies_the_first_unconfirmed_flight. Do not replace newer multi-queue logic. |
| [169](https://github.com/cgz12345/vodka-legacy/pull/169) c11695913934 | lucabae's fence recheck and slab policy are present in dlssfg.rs and ownedslab.rs (7500 MiB). Defer legacy multiply/signed-zero semantics pending translation identity and numerical regression tests. |
| [202](https://github.com/cgz12345/vodka-legacy/pull/202) e9bcc44eda40 | wienernoob's narrow TAAU path is present in draw.rs, xefg.rs and dlssfg.rs. Keep typed-view and epoch checks. Native FG hardware acceptance is separate. |
| [212](https://github.com/cgz12345/vodka-legacy/pull/212) b2cea75a248a | Defer the 0.7.7 external NGX overlay. Loading a user DLL requires explicit path, trust and ABI review, lifecycle and no-mods tests. No third-party runtime was executed. |
| [315](https://github.com/cgz12345/vodka-legacy/pull/315) 44e0e0f90086 | meoxjdn's patch at the new head still hashes to 9f377044251b01c7b7e71cbd55a6332c391dafc7ca7bdee116f5120a12ef0fe5, identical to [CI30](../tools/vodka092_candidate/ci30-pr315-review.md). Retain narrowed CPU/query and shader work, bounded UAV runs and opt-in AMD refresh. Do not reapply the manifest or broaden barriers. |
| [342](https://github.com/cgz12345/vodka-legacy/pull/342) 6d2df598a9f5 | Reject wholesale 0.9.0 overlay against vodka-patch. 908 changed files including unrelated workflow changes. Scope review only. Isolate memory policy separately against existing low-VRAM checks before considering a port. |

## Draft notes and gates

- Continued 1.1.3 migration with retained hardware RT and no-RT fallback. No experimental game BVH. Strict mesh position arithmetic is isolated from scheduling. The #345 contributor series is an issue attachment. Retain ordinary ring and arena defaults. Historical HWM does not prove future capacity, and a truncated dispatch cannot count as a successful optimization.
- Keep #18 probe preservation, #339 color recovery and 940c rough/translated modes experimental. The prior temporal guard failed the bedroom comparison. [Ordered gather audit](../research/ordered-gather/README.md) distinguishes recorded changes from ambiguous dual bindings.
- [Intermittent hair only](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8152622909) and [billboard leakage](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8154432062) were reported on 0.9.2-a. No common cause established. Retain model, streaming, hang and selfie issues as open hardware checks. Alias copy tests cannot establish camera presentation.
- The e942f477 exterior data used a customized environment and missed the bedroom. Require real bedroom and window C/D, moving and stationary daylight views, unbroken geometry, floor and selfie checks, normal shutdown and repeated warm native FPS against 0.9.2-a. Repeat through the launcher on the exact regular package before release. A developer source-key ZIP cannot serve as that package.

## Ivy Bridge launch report (#364, December 30)

The [GTX 1070 report](https://github.com/cgz12345/vodka-legacy/issues/364) concerns a Xeon E3-1230 v2 and the exact published 0.10.0. The attached log records three distinct starts, each initializing the GTX 1070 (582.78) and D3D12 and stopping output after title-thread denormal placement, without any recorded GPU-removal or explicit illegal-instruction exception. Windows reported 16,312 MB RAM, commit limit 17,112 MB, and only 6,332–7,968 MB free commit at the sampled startups despite the stated 27 GB pagefile. Neither insufficient commit nor unsupported title CPU instructions is proved causal. Existing Application Error/crash code and actual Task Manager committed values requested; do not ask the player to repeat shader preparation or run unsupported emulators.

The exact 0.10.0 runtime and current combined 0.10.1 runtime do not contain the VODKA-CPU:x86-64-v3 marker. The launcher intentionally blocks only a marked runtime on insufficient CPU features; its local Copy diagnostics reports missing v3 features, which are not a title compatibility guarantee. The AVX-only title support experiment [#261](https://github.com/cgz12345/vodka-legacy/issues/261) is not a validated Ivy Bridge implementation. Do not hard-reject all unmarked host builds, or promise non-AVX2 title support. The frozen 0.10.1 candidate remains unchanged.

## Lighting acceptance evidence update (#357, December 30)

The RX 5500 XT reporter confirmed the daytime overexposure existed in 0.9.2-a and all their previously tested versions. An RX 5600 XT report corroborated it in 0.9.2 and 0.10.0. The [new enclosed-object example](https://github.com/cgz12345/vodka-legacy/issues/357#issuecomment-8207334677) adds the mutant-crab location as a distinct acceptance scene, beyond window/door/stair transitions and Jason's bed. The input is a player report with two attached screenshots, not a controlled pass capture or proof of a common shader cause. Future lighting comparisons should preserve the same scene, exposure history, camera and normal materials while comparing enclosed-region output, exterior transition, and bedroom temporal GI; no global brightness changes or blanket RayMiss clearing based on the report alone. No new runtime change or verification claim.

Separately, [#276](https://github.com/cgz12345/vodka-legacy/issues/276#issuecomment-8206228387) confirms the original desktop GTX 1660 Ti 6 GB reporter no longer reproduces the 0.8.10/0.8.11 crash on their unchanged 621.47 setup with v0.9 and later, including 0.10.0. This is positive physical evidence for that setup, not validation of the V100 candidate or all GTX 1660 variants.

## Pascal contributor camera observation (December 30)

[The GTX 1080 Ti contributor](https://github.com/cgz12345/vodka-legacy/issues/345#issuecomment-8208961646) reported unrelated images displayed in the phone camera on their locally modified 0.9.2-a-derived build, rather than simply a black output. This extends #346/#326/#327/#330 acceptance to verifying *correct current scene content*, not merely non-black pixels. Hold the same camera mode, move the view, and verify distinctive current geometry across successive frames; distinguish stale/aliased content, absent writes and valid filter outputs. This report does not prove the failing pass or a fix in 0.10.1. The contributor also reported one crash after an all-day 2x MVFG session and hitching when new shaders compiled, with later peaks up to 80 ms; fallback mesh involvement is speculation. Existing logs only requested, no further prolonged test required. No change to runtime.

## First 0.10.1 Polaris report (#365)

[RX 590 GME 8GB](https://github.com/cgz12345/vodka-legacy/issues/365), Windows 11 26H2, reported driver 23.10.01.14, reports rainbow colors and flashing in 0.10.1 with 0.9.2-a working. No log, PCI receipt, upscaler, FG setting, or 0.10.0 result yet. [#340](https://github.com/cgz12345/vodka-legacy/issues/340) separately reported FSR yellow/color corruption on Polaris RX 570 8GB in 0.9.2-a, absent with TAAU; this is a discriminating clue, not the same confirmed cause. Existing logs/settings/previous 0.10.0 recall requested; do not ask a player to reproduce uncomfortable flashing.

Reviewed exact tag v0.10.1 reconstruction leaves: `rdna1-731f-physical.patch` covers only native 1002:731f/7340 and explicitly excludes 67df; not a Polaris policy change. FSR motion extents guard and source lifetime changes concern FG, so establish if FG was active; XeSS one-gap history relaxation is opt-in and backend-specific, not a default FSR path. The 0.10.1 cross-vendor split-barrier, heap/fence and bounded disjoint-copy changes remain candidates if the issue is confirmed as a 0.10.1-only regression with identical settings. They are not established causes. A comparison with 0.10.0 is needed to separate the Continued migration from new leaves; no blanket Polaris fallback or shader/diagnostic change is justified by this report alone. Preserve previous working releases.

### #345 long-session log readback (December 30)

The contributor's split ZIP files in [comment 8208961646](https://github.com/cgz12345/vodka-legacy/issues/345#issuecomment-8208961646) reconstruct as one nested ZIP with two text members, parsed without executing/extracting external binaries. Both identify local modified 0.9.2 dev, GTX 1080 Ti 581.80. No exact 0.10.1 evidence.

| Log | Start–termination UTC | MVFG actual | Application present windows | Median native / application FPS | Median carrier recordings per host list |
|---|---|---|---:|---|---:|
| launcher.log.1 | Dec 29 16:45:53–Dec 30 03:33:00 (~10h47m) | 2x | 7553 | 17.4 / 34.7 | 3.91 |
| launcher.log | Dec 30 03:48:26–05:49:10 (~2h01m) | 3x | 1404 | 17.4 / 51.6 | 3.84 |

Both terminal reports say device hung (0x887A0006) while waiting for relay, DRED not requested. First snapshot: between submissions, 14 started not finished, no pipeline creation, 3385.8 ms. Second: preparing a submission, 11 started not finished, no pipeline creation, 2269.9 ms. Closest recorded pipeline-blob event in each snapshot ~47.25s and ~133.59s earlier. Near final failure carrier grouping remains active ~3.9 records/list; in second final hitch samples FG presentation cost is ~34–43 ms, distinct from immediate PSO compilation. Two sessions are different workloads/modes, so this is not controlled FG A/B. Both audio endpoint setup messages occur just before failure, which could be a coincident title transition; no causal evidence. No DRED page fault or unambiguous faulting list/shader. Capture long-session evidence only if already available, no repeat lengthy tests. Raw logs not republished. Maintainer [reply](https://github.com/cgz12345/vodka-legacy/issues/345#issuecomment-8211789726).

### #365 updated isolation result

[Reporter follow-up](https://github.com/cgz12345/vodka-legacy/issues/365#issuecomment-8211882648): identical corruption/flashing in 0.10.0 and 0.10.1; FSR Performance; native in-game FG off, external Lossless Scaling used. Existing log and optional safe TAAU comparison expected later. This excludes a *new-only* 0.10.1 patch as the origin and in-game FG changes as a direct explanation. External capture/presentation remains a distinct variable; no repeat unsafe flashing requested.

Compared exact published source archives (0.9.2-a SHA `e89ff4acd5aa9f2ef1ec01fa97a94baba40411dbb10c20211395bb3898006fc4`; 0.10.0 SHA `85980b76eaf0a8901b0aa83725276da9251238f88b5f91be6d66d514a7317ed6`). `fsr.rs` changed 46 inserted/5 deleted lines: latched title reset until successful recording, title record frame stamp instead of worker-current frame, and reset telemetry. No color input/output format, exposure, or SDK dispatch resource construction change in that file. `fsr/history.rs` keeps baseline gap/size/reset predicates, adds reason counters; record clock now differs. `ffx.rs` and `color_filter.rs` byte-identical. Runtime fetching changed optional DXIL and MFG-unlocker, not FSR SDK 2.4.0 pins (loader `e2191d3c...`, upscaler `aad4fccc...`). Actual loaded provider, runtime files, FSR reset receipts, render/output dimensions and barrier/presentation evidence are still needed from logs. Do not revert record-frame/pending-reset policy or force global Polaris shader changes solely on this report. If the native window is corrupt with external scaling off and TAAU resolves it, prioritize the FSR input/history and presentation contract; otherwise isolate common raster/translation and external capture paths. Current release unchanged.
