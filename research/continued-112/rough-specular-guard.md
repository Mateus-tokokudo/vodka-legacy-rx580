# Non-RT rough probe specular guard (opt-in candidate)
The exact E805DB V100 diagnostic identified 34fb51b8a0312e82
(temporal GI reprojection & accumulation) as the writer of the full-size
opaque colour at table 1 entry 24. Seven observed frames demonstrated actual
bed-region writes, not just bound UAVs. The two downstream spatial filters
did not modify those bed pixels. A later capture at a single GI reset
establishes that the current specular input rises first:

| Capture frame | t1+11 current spec | t1+5 history spec | t1+24 output |
|---|---:|---:|---:|
| 3137–3140 mean | 7.656 | 3.739 | 3.710 |
| 3382–3399 (fresh frames) | 0 | 0 | 0 |
| 3400 | 0.457 | 0 | 0.008 |
| 3401 | 0.864 | 0.008 | 0.020 |
| 3447 | 8.548 | 1.799 | 1.872 |

The history was decoded as RGB9E5 according to the actual shader packing;
that interpretation is inferred, whereas t1+11 and t1+24 have verified
R11G11B10_FLOAT format. The GPU values are stored-space luminance averages,
not exposure-normalized absolute radiance. 68 adjacent verified packed
history outputs and subsequent reads were byte-identical in the bed ROI.

The root analysis additionally measured fully rough material values
(4-bit roughness = 1.0, 3-bit roughness = 1.0 on the tested bed ROI).
Raw current diffuse t1+15 (RGB9E5 interpretation) was 7.89–9.54 vs
previous diffuse t1+9 0.090–0.093. At frame 3447 those values were 9.550
vs 0.0786; the cover was 9.328 vs 0.392. These are not merely stale
specular-history artefacts: the fresh probe input becomes much brighter
than the corrected diffuse history. Source inspection of the two
FinalGather shaders (2dc364df5d3278b8 and 940c2635dc1312f4) finds probe-atlas
specular sampling, but their exact write-to-read identity is not yet
physically captured. The exact root cause of the probe radiance excess
remains open.

The upstream Continued 1.1.3 (b2676aa62d760f406d9b7a07502d420ffcee4076)
34fb promoted shader has the same specular accumulation formula. Keep
Legacy's unpromoted ABI. The new variant is an **experimental NoRT
approximation to missing visibility**, not a claim to reconstruct DXR:
- Opt in via LARP_NORT_ROUGH_SPECULAR_GUARD=1, bundled exact 34fb only,
  host NoRT with miss mode, known ordinary/wide heap layouts only.
  Explicit hardware RT, other programs, custom packs and default behavior
  retain existing paths. Existing native and wide shader sources unchanged.
- The bilaterally reprojected previous diffuse sample is already fetched
  and exposure-normalized by the original shader. Use it as a conservative
  visibility reference only with nonzero, valid reprojection confidence.
  Require high roughness and **also** excessively bright raw diffuse relative
  to that reference. This avoids damping strong specular samples solely
  because their diffuse term is low.
- Smooth weight: saturate((roughness-.65)/.35) ×
  saturate((rawDiffuseY/referenceY-4)/8) × reprojection confidence.
  At full weight cap the normalized specular luma to 2 times the previous
  corrected diffuse luma, preserving RGB ratio, and never brighten a valid
  input. The numerical thresholds are conservative candidate values rather
  than proven material parameters. No new texture loads, no BVH, no new
  full-screen dispatch, no alteration to direct light or secondary
  translucent specular. Apply before packing so both the history and
  opaque output get the same corrected signal.
- If the reference is absent, invalid, zero, disoccluded, or the roughness
  or raw-diffuse discrepancy is insufficient the original result is retained.
  On a confirmed bad input with nonfinite/negative resulting specular value,
  recover from the existing finite current sample prior to the bound.
- Separate ordinary and wide NoRT shader plus Wave64 wrappers; require
  matching existing binding ABI and compatible fixed wave size before use.
  Guard marker and variant bytes affect warm identity only when enabled
  in a proven compatible layout.

Validation gates: WARP compiles the exact pure helper (narrow and wide
must match) and measures 16 cases × 4 channels including rough cloth,
low roughness, no history, real highlights, chromaticity, NaN and mixed
confidence. Windows real compiled replacement loader must validate all four
wave/layout pair contracts. None of these checks prove actual gameplay.
After CI completes, do an exact physical A/B at Jason's bed, wait >60 s,
move the camera and verify windows, indoor direct light, black ground,
and identical warm-cache FPS. The candidate is deliberately default-off
until that evidence is obtained. Do not publish a source-key dev artifact.
