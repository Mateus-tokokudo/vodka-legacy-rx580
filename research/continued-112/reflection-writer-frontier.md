# Reflection writer frontier (diagnostic only)
The V100 GI High bed test on source ac487f3 found that the silver bed remained
at 20/40/60 s with one-bounce protection requested. Four exact same-list chains
63381c3250b287fa -> ff6fdf23ce0b9048 -> 71883e40620a567a matched byte-for-byte
(8/8 handoffs). Neither spatial filter changed the approximate bed crop; the
same full-resolution colour resource was already bright before the first
filter, whereas the half-resolution input was around 0.178. Three frame-to-frame
comparisons show 547/544/535 out of 560 bed crop pixels changed. This does not
prove which earlier writer or alias reuse was responsible. A bound output does
not prove a pixel write, and the previous experiment did not prove pixel-level
feedback-guard hits. Do not promote the one-bounce switch based on this result.

New opt-in diagnostic flag LARP_RECORD_REFLECTION_WRITERS=1, only during F8
continuous recording with a valid LARP_RECORD list:
* Retains weak identity of the exact R11G11B10_FLOAT spatial-filter t1+9
  colour UAV (63381... or ff6f...); requires live same title resource AND same
  host texture. The weak references don't pin GPU textures.
* Records candidate named compute UAVs, exact previously tracked raster targets,
  and validated CopyResource/CopyTextureRegion/Resolve destination identities
  with existing submission/list/position order as writer-bound receipts.
* Unwatched programs targeting a tracked live colour surface receive fresh
  before/after copies in the existing bounded readback path. Other candidates
  are metadata only. Existing selected pass copy budgets remain unchanged.
* Caps 512 compute, 128 raster, 128 copy receipts per recording frame;
  32 output bindings per receipt; 8 tracked surfaces. Every cap warns. The
  ordinary release build has no diagnostic implementation, and default
  diagnostic mode has no additional capture when the flag is absent.
* Static/constant-indexed named views only; arbitrary calculated heap indices,
  alias lifetime transitions and layer-internal writes are not exhaustive.
  Copy/resolve receipts identify a recorded destination; they have no extra
  GPU readback. A metadata match alone is not proof of the brightness source.

For V100: exact new CI diagnostic binary plus matched dev shader/launcher pack,
no new game assets or cache deletion; same GI High save copy, no RT/BVH, no
concurrent task. Use prior flags with LARP_AMBIENT_ONCE=0 (its change did not
resolve bed), LARP_RECORD_REFLECTION_AUDIT=1, LARP_RECORD_REFLECTION_WRITERS=1,
LARP_RECORD=63381c3250b287fa,ff6fdf23ce0b9048,71883e40620a567a (three passes,
not the earlier broad selection), FIRST=2, COPIES=64 or 96, narrow ROI and
existing conservative pool limits. Brief F8 at stable bed, inspect at least
three consecutive complete frames. Match exact full-res t1+9/t1+13 title+host
identity; look for earlier writer-bound receipts including title copy/resolve
and fresh per-pixel changes. Report all caps/refusals, output hashes and
changed-pixel values. Never represent a missing receipt or metadata binding as
a successful fix. No FPS or publication claim from this diagnostic.
