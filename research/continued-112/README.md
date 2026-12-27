# Vodka Legacy migration to Continued 1.1.2

This separate development branch switches the planned upstream base to the
canonical Continued 1.1.2 tag (8d539d402e1c9d980677b20888ce91b287e6720b).
The existing vodka-dev research candidate and WorkBuddy queue remain
unchanged. No public release, native-renderer capability bypass, automatic
mods/telemetry, or new runtime download is authorized by this migration.

The exact fully Windows-CI-verified previous Legacy source
(395b1d2 wrapper, 1c68d25... source tree) and the Continued source both
share the original 0.9.2 tree as a synthetic common parent, rather than
assuming an upstream mirror has identical commit ancestry. The independent
three-way merge started with 80 conflicted files. It automatically retained
hundreds of clean changes and imported Continued's normal renderer and
separate native tree. Initial audited resolutions cover 22 conflicted files,
including resource-marker policy, module declarations, compatibility settings,
camera recording, diagnostic counters, vendor policy, validated blob-cache
loading, and 14 locale files. Exact source index and stage blobs are pinned.
58 files still need explicit conflict and semantic review; notably draw/host,
memory/pipeline, frame generation, launcher, and package rules. The source
is not buildable or ready for release until these are resolved and all new
CI/regressions pass. No claim of game support or FPS improvement is made.

Run:

    python3 research/continued-112/prepare_migration.py --out continued-source --ledger continued-ledger.json

The audit is intentionally successful only for the exact known partial
merge, not a successful game build. Once all conflicts are resolved, a
new ledger and actual code/Windows/WARP/package validation are required.
The ongoing validated 0.9.2 NoMesh, BVH, SSGI and legacy vendor paths must
not be replaced by a hardware mesh/RT check bypass. Review the native
renderer separately; it is not the old-GPU route.

## Stage 02: pipeline, streaming and build integration
Resolved nine additional conflict paths (31/80 total, 49 outstanding), with
one necessary semantic edit to prebind. Continued process-affinity-aware
worker counts and requested-pipeline publication are combined with Legacy
fault guards and reserved requested workers. Retain the newer shared
shader first-bind locking and Legacy distinct native PSO completion set,
carrying one immutable shader identity for deferred emulation. Draw
recorder and remaining root-binding integration are still unresolved.
Retain Continue paging/hole credit and release-outside-lock design while
preserving Legacy burst cap and receipts; title heap residency priority
uses the single existing split paging implementation. Both build icon/PGO
and DXC helpers remain. New first-person vehicle view selection retains
the exact current live camera restore guard. The stage is still a partial
source migration, not a successful compile or ready release.

## Stages 03–04: core NoMesh recording and host submission
Three more previously conflicted source files are now explicitly resolved
(34 of 80, 46 remain): draw, list, host. Preserve the new stock binding plan
fast path and derive exact alternate plans for lowered Mesh roots, using
separate native PSO first-bind guards including raw reflections. The Deferred
Mesh list retains the new scoped thin-list external borrow guard, and changes
of title heaps preserve per-resource buffer readiness rather than one global
list bit. Fed promoted buffers use the exact live upload block as the padded
copy bound. Native three-dimensional hardware mesh keeps its original
semantics; the existing emulation still refuses non-1 Y/Z with an explicit
diagnostic instead of claiming partial geometry as a valid draw. The host
retains real shader capability selection, actual legacy barriers, per-flight
retirement/destination proof, and Continued buffer re-use and line-wait lock
release. Strict native submission can reacquire the submission lock only
after a back-pressure wait, then settle before returning. No compiled
candidate yet: FSR, DLSS, geometry streaming and packaging conflicts remain.

## Stage 05: memory pressure, aliases and shader selection
Four more conflict paths explicitly merged (38 of 80, 42 outstanding).
The new upstream pool scan and placement fast path preserve Legacy
exact guest-overlap and shoreline format isolation, with diagnostic-only
bounded packing estimates and tests. Shader replacements keep the
Continued smoothing variant alongside the bundled Legacy no-RT policy.
Use the complete bounded upstream AVX2 snapshot visitor, not a mixture
of both scanners, and preserve Legacy snapshot memory limits and
actual retired-copy lifetime. Upload pressure preserves current-arena
idle grace, finished fences, and explicit GPU-pressure spare reclamation.
The independently replayed indices match exactly. Runtime typecheck
and gameplay remain pending complete integration.

## Stage 06: launcher contracts
Fourteen additional conflict paths resolved (52 of 80, 28 outstanding).
Keep bundled hash-verified VIrage, Legacy issue/release routing, exact
shader-pack identity, and machine-local DirectStorage, renderer, BAR and
environment settings. Preserve newer frame/crash diagnostics, optional
VRAM reporting, legacy percentile validation and both settings tests.
Native renderer capabilities remain separately checked, and the existing
foreign updater continues to be disabled. The release/package naming and
FG engine conflicts are still outstanding; no executable built.

## Stage 07: release identity and launcher verification
Nine further conflict paths resolved (61 of 80, 19 outstanding).
Keep the Legacy application identity, Continued executable layout and
manual update policy. Explicitly prevent the native renderer download
from the foreign upstream; only an independently built/bundled native
renderer can be used. Preserve exact BUILD-ID and shader-pack validation,
strict files/variant allowlists, Linux archive identity verification and
updated license names. TypeScript typecheck passed; targeted launcher
settings, benchmark and localization suites passed 135/135 after fixing
the exact merged description key in Vietnamese. Linux packaging unit
tests passed 17/17. These are frontend and package-fixture tests, not a
runtime build or V100 gameplay result.

## Stage 08: frame-generation and temporal history
Eleven further conflict paths resolved (72 of 80, 8 outstanding).
The new FSR 3.1 shader-mask and SDK patch protocol is taken as one
coherent unit. Its distortion marks are only supplied when both required
passes were actually swapped. Legacy DittoSR/MVFG, HUD-less data, strict
actual-submission epochs, native TAAU input receipts, deferred lifetimes,
and explicit resets are preserved. Camera cuts can add resets, never
discard a valid reset receipt. FSR keeps per-library contexts, validated
resources, history and failed-dispatch handling. The remaining build
scripts must compile and test this implementation before any claim of
working frame generation or gameplay.

## Stage 09: source merge complete, compile validation starts
All 80 textual conflict paths have reviewed resolutions, and both
independent source indices and the exact merged tree match
`22b0441b78b3d514a0902e0d1470a51567725d73`.
Retain old-CPU build flags, signed SDK source/patch identity, mesh/BVH
pipeline cache input coverage, exact launcher/ZIP checks, and a separate
opt-in native bundle. The package/stage evidence is independent of the
original upstream updater. A source-only Git bundle is generated by CI
for Windows typecheck and launcher checks. **A completed textual merge is
not a successful compile or a claim of playability.** No main branch,
stable tag or release is modified.

## Stage 10: real Windows-target compiler findings and lighting variants
Actual Rust 1.98.1 Windows GNU-target checks (GPU runtime + game,
all targets including tests, diagnostics feature) identified five
semantic issues following the text merge. After fixes that exact check
passed. This cross-typecheck did not run tests or include the optional SDK
frame-interpolation shaders. Keep explicit GPU-write ranges in the new
VecDeque, propagate unavailable promoted uploads, and maintain the new
sparse rank function and singular module/test declarations.
Independently propagate the upstream seven-writer local shadow atlas
encode/decode change into the existing wide and NoRT shaders via exact
matched hunks, including the matching shared helper; do not copy hardware
ray tracing into NoRT code. The embedded standard-layout smooth lamp shader
is never selected on the wider descriptor heap. The full source tree
now is `775d52917a3263b60ea802890d7f214db6400ce3`. Native Windows
MSVC compile and shader builds are still mandatory; no gameplay claim.

## Stage 11: latest Legacy BVH, actual shader and launcher gates
On the Stage 10 source the verified Linux DXC compiled all 258 replacement
shader variants (including retired build inputs) and the four SDK car/edge
interpolation passes; each replacement container had DXIL and PSV0 chunks.
All 556 launcher frontend tests and the production UI build passed.
Native MSVC launcher testing found exactly one failing test out of 716
executed: the stale `vodka.exe` discovery fixture, corrected to exercise
the actual Continued runtime name and reject old-name auto-discovery.
Carry the exact pinned 71b95e0 Legacy aligned BVH input/byte-budget patch,
including its actual WARP admission fixture. Reuse the relay scratch
buffer; stamp the package's build and shader identity even with disabled
foreign updates. Source tree is now
`d159935860debf0e3e180ee51047ea3112096473`.
CI fetches the checked SDK dependency once and transports its exact
archive to Windows, then runs real WARP source-admission tests. Only
after all native gates pass, create a **source-only developer test ZIP**
with the pinned bundled VIrage fixture, no installer and no publication.
That developer cache mode is not a stable release or FPS comparison.

Stage 11 local Windows GNU-target `cargo check --locked -p larp-gpu -p
larp-game -p larp --all-targets --features larp-gpu/diagnostics --target
x86_64-pc-windows-gnu` completed successfully with the pinned SDK and
all replacement shaders present. A local cross-compiler wrapper needed
compiler-specific date-macro/EVEX settings for mimalloc/libdeflate;
no such flags are applied to the native Windows MSVC release. This is
actual typecheck and HLSL compilation, not physical gameplay.

## Stage 12: independent branding, privacy, portable regression and DXIL gate
The independent Legacy launcher explicitly disables the foreign report
relay even if its build environment specifies a URL; local issue and
diagnostic workflow remains available. The visible title and executable
description identify Legacy. Fix the actual Linux compile failure in the
portable game prompt diagnostics by declaring tracing on all targets.
The portable test suite passed **665 tests** (33 core, 108 formats, 95
game, 7 pipeline, 422 shader; 10 ignored, no failures). Launcher frontend
tests 556/556 and the production UI build passed again. Keep the single
finite paper-white value parser. The new repeatable binary verifier
passed for 258 actual DXIL containers, 129 layout pairs, and 54 NoRT
shader disassemblies with no RT instructions. Final source tree
`08127b7de674c3c0c5d15289f75b720b865045ec`. Native WARP and the
unpublished developer package remain actual CI gates.

### Stage 13 — lighting regression isolation and actual BVH admission
V100 manual play of stage 12 BUILD-ID `95ee82408308-20261227071540` reported initially black scene/HUD visible during cold compilation, subsequently worse lighting and no visible BVH effect. Live logs showed PSO world waits/drop, 18.3 FPS in a world minute, private resident TLAS/BLAS landings, and no verified actual hit. Cold cache and enabled experimental options confound FPS.
The new upstream shadow-atlas helper explicitly documents the mixed encoding in the two translated screen-only writers. Restore ALL 24 affected exact Legacy 0.9.2 shader sources across standard/wide/no-ray layouts and disable the incompatible embedded Continued smooth filter rather than mix packed and lit bytes. This isolates one concrete discrepancy; it is not proof of visual repair. Ambient/SSGI source was byte-identical to the verified old source before this stage.
BVH captures can consume both TLAS budget slots before the bound near-view destination appears. A consistent raw near-view descriptor from a recent frame now reserves one of the two EXISTING attempts, even if that previous destination had no scene receipt. Older transforms, address-only proof, and arbitrary scene selection remain forbidden. The separate resident GPU admission meter reports exact rejection categories and packet availability, not hits. Physical V100 screen and warm-cache FPS validation remain required. No release.

## Stage 14: latest upstream, non-RT cleanup, and community fix integration

The canonical upstream HEAD and latest stable tag remain Continued 1.1.2
(`8d539d402e1c9d980677b20888ce91b287e6720b`). All previously reviewed
community and stock-compatibility changes remain in the reconstructed source.
The isolated #339 LUT358 correction (credit: contributor 1196933394 in
[#339](https://github.com/cgz12345/vodka-legacy/issues/339#issuecomment-8119182384))
is added with its native package fixture. This is explicitly optional,
native Windows AMD Navi10 PCI 1002:731f, noRT + clean miss, verified
non-compact layout; external packs and ordinary default cache identity are
unaffected. The paired shaders were compiled and validated with pinned
DXC; matching layouts, same b0/s0/t252 space1 and no RayQuery.

Remove the experimental software/private/title-BVH SSGI path from runtime
source, not merely the enable flag. The original native hardware builder
file is identical to pinned Continued; original NoMesh/NoRT miss behavior,
native hardware safeguards, ordinary SSGI/reflection fill, descriptor,
streaming, queue ordering, and all 24 coherent Legacy shadow variants from
stage 13 remain. Stage14 replay verifies both patches and the exact source
tree, and rejects surviving experimental source switches or private input
and query shader files. Replace the experimental-specific CI tests with
real non-RT lighting shader compilation, depth/view contract, unchanged
NoMesh budget and barrier policies, native RT miss guards, and package
loader checks. This is a developer candidate, not a release.

**0.10.0 release gate:** all exact source/runtime/launcher/shader/ZIP checks
must succeed, followed by actual V100 gameplay in an independent directory,
cache and save copy, comparing with official 0.9.2-a at the same settings.
Jason's bed is the hard gate: enter its room in daylight, compare the same
bed surface from fixed positions and while turning the camera. Capture
still and moving samples; no white/silver glow, new brightness jumps,
window-sill bright speckles, missing shadows, black ground, or frames
that are merely UI over black scenery. Confirm native FPS/frame times are
not degraded after warm cache with no unrelated GPU load; use exact BUILD-ID,
native-present counts and screenshots. A porch-only route does not satisfy
the bed criterion. No claim of fixing the bed until actual visual evidence.

If the artifact remains, the narrow non-RT reflected-light investigation is
[#164](https://github.com/cgz12345/vodka-legacy/issues/164),
[#187](https://github.com/cgz12345/vodka-legacy/issues/187), and
[#128](https://github.com/cgz12345/vodka-legacy/issues/128). Keep diagnostic
recording off for performance. Compare the existing opt-in
`LARP_AMBIENT_REFLECTION_CONFIDENCE=1` on the same scene against default.
When necessary record only the exact opaque SSR/miss/spatial/temporal
passes, distinguish water/alpha and indirect zero-execution guards, and
inspect first bad input/output. Do not indiscriminately clear reflection
textures or lower all lighting; the historical first RayMiss invocation
was water, not proved to be opaque.

### 0.10.0 candidate identity (not yet a release)

Align the Legacy CLI and launcher identity, both lockfiles, Tauri metadata
and new-feature labels to 0.10.0 while retaining Continued 1.1.2 upstream
attribution and the blocked foreign updater. The isolated frontend suite
passed 556/556. The developer ZIP still deliberately uses source-only shader
keys and cannot be published: regenerate the checked translation manifest
from the owner's authorized local corpus, then build and verify the ordinary
release ZIP and finally repeat the physical bed and native FPS acceptance
checks on that exact package. Do not publish or download foreign updates.

The package preflight initially caught the retained upstream 1.1.2
changelog as a version mismatch. Preserve the historical entries below a
clearly marked, unpublished 0.10.0 candidate section. The source replay
now checks both runtime/launcher package and lock versions, Tauri and
package.json metadata, and the first numeric changelog heading **before**
any expensive CI build; it does not weaken the original PowerShell gate.
