# Independent community experiments (not production replay)

## #339
[Reporter follow-up](https://github.com/cgz12345/vodka-legacy/issues/339#issuecomment-8140624974)
corrects the earlier LUT358-only hypothesis. Normal-camera 497f LUT differs
from phone-camera identity; reported CBV row97 is 0.5 vs 1.0. The native
be9c grading chain removes color from an already colored scene. The reporter's
diagnostic composite bypass recovered ~5.5x center ROI chroma on an actual
RX5700XT, albeit different boots/poses; neither a root-cause correction nor
complete visual acceptance. White text and speckles remain.

The exact posted 13,516-byte patch SHA-256 is
3ca844cf34fb1de8dbc530ef7f7f10155a56ffa9ec527b35c08ef3831bff1bde.
It applies cleanly to the pinned Continued source. Our isolated version
fixes a current-source test struct drift and narrows a policy hole: the
postfx-strip exemption now requires the **bundled active** diagnostic, never
an arbitrary custom be9c shader. Disabled selection and warm cache identity
are preserved, with explicit tests. The two HLSL shaders are otherwise
identical to the reporter contribution. The 64 luminance samples per pixel
are expensive (roughly 59M taps at 1280x720, before cache/driver optimizations),
and the workaround skips artistic LUTs and effects. Do not promote to the
default or combine the two experimental color flags without testing. A
future true fix needs 497f/be9c encoding/parameter provenance. If exposure
estimation is retained, compute it once at frame/pass scope with correct
resource dependencies rather than at every pixel.

## #344
[Report](https://github.com/cgz12345/vodka-legacy/issues/344) describes 3–6
FPS on RX570 4GB / i5-4570 vs 10–18 on other projects; no logs or comparable
settings. Current 4GB automatic fast mesh policy is intentionally disabled.
Explicit ordinary fast-wide could request 648 MiB scratch in the typical
64-slot / 4x32MiB arena arrangement (before other resource costs). It also
permits a nonminimal corner pair. Do not globally turn it on.

The independently pinned second patch introduces developer-only
`LARP_MESH_FAST=low-vram` for 3–5 GiB AMD Wave64 native-Windows GPUs, excluding
clear mode. It allows only the existing validated indexed pair, disables
wide-fast even if requested, uses 512KiB slots when not also enabling other
compact/indexed modes, preserves original batch range and refuses extra
direct dispatches. The equivalent scratch estimate is 168 MiB (normal
no-fast 140 MiB) with 64 slots, not a physical memory measurement. Real
validator, interfaces, layout checks, native PSO and fallback remain in force.
No global caching/streaming changes. The explicit fast path may still cost
more CPU or offer little coverage; no performance gain claimed. This is an
experimental route to compare with default only on real low-VRAM hardware;
it is not part of the current bed acceptance candidate.

Both patches are independent against the same exact source tree
f26689d31c7463919f2fa70c9954c19f2b13033e. They are deliberately not applied
to the current pending physical build. CI compiles/checks them separately.
