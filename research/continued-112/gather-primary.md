# FinalGather primary lobe: exact V100 producer and two opt-in modes

The bounded d2d3e7 V100 recording collected 17 complete same-frame chains:
2dc364df5d3278b8 -> 940c2635dc1312f4 -> 34fb51b8a0312e82.
The two gather passes bind the same primary specular surface at t1+12.
On the stable silver bed, 2dc did not change the bed-region bytes; 940c
changed 6691/6864 cover and 5237/5264 edge pixels, followed by 17/17 exact
last-output to temporal t1+11 input bytes. The material roughness as
decoded at 940c t1+10 (specNR.w) is ~0.878 cover/0.873 edge; the
alternative G-buffer roughness is ~0.906/0.901. Specular stored-space
luminance cover/edge 10.832/8.139, pillow/wall 0.041/0.00043; after
GI High->Medium->High it was zero, then rose to 12.045/9.341. A stable
bed's noProbeFound bit was set in only 1/5264 edge samples; no evidence
a broad fallback-only fix would work. The earlier temporal rough guard
physically failed. The actual frame-level source of the bad atlas radiance
is still unknown; do not claim a complete lighting or hardware DXR fix.

940c is specifically the SSS/translucent tile FinalGather pass. The reviewed promoted
shader samples the primary specular lobe from a directional
octahedral probe atlas, using specNR.w squared and an AO scale. Without
ray visibility the broad lobe is unreliable on rough material. Offer two
independent, default-off, exact bundled NoRT candidate modes:

- LARP_NORT_GATHER_SPECULAR=translated: omit the optimized 940c replacement
  and use the normal guest shader translation path as an independent
  control. This is not a hardware capability override; normal translation
  errors remain visible. No other shader replacement is omitted.
- LARP_NORT_GATHER_SPECULAR=rough: in the verified exact 940c shader,
  after the existing specRGB * aoScale, smoothly roll off only the
  **primary** probe lobe from linear roughness 0.68 to 0.84. Preserve
  it at/below 0.68, and choose diffuse-only indirect GI rather than an
  unreliable specular atlas at/above 0.84. The smoothstep is on squared
  roughness (already present), not an exposure-dependent brightness
  threshold. No added resource loads, dispatches, or changes to 2dc,
  diffuse/SSS, second specular lobe, direct light, SSR, and hardware RT.
  This is an approximation requiring visual and FPS acceptance, not
  reconstruction of physically correct specular GI. Glossy surfaces
  are unchanged by this operation; broad rough highlights may diminish.
  At actual bed roughness the expected selected primary lobe is zero,
  consistent with the good dark GI-reset screenshot, but not proof the
  rest of the frame is correct.

Modes apply only to the exact bundled shader, actual NoRT miss, RT setting
off, known heap layout. Unknown/custom/RT paths and absent mode retain the
original behavior. Standard/wide and Wave32/Wave64 variants preserve the
base promoted CBV/SRV/table SRV/table UAV ABI and validated fixed wave size.
Identity marks the mode and includes optional variant bytes only when
rough is selected; default warm identity unchanged. No new old-GPU
capability claims. The WARP fixture compiles the exact helper extracted
from both layout sources, 16 cases × 4 channel reads (including physical
bed roughness, transition, smooth, RGB ratio, nonfinite roughness). A
compiled replacement-loader test requires all four ABI pairs.

Local ordinary source-key developer candidate: no diagnostics, no F8,
no other experimental options (prior confidence=1, ONCE=0, temporal
rough guard=0 for continuity). Same bed camera, GI High, RT/FG off,
same independent seed/cache, warm. Check translated as independent
control only if it actually compiles/runs; if unchanged or fails, test
rough with exact selection log. For each record at fixed 0/20/40/60s,
window/camera motion and building/black ground, normal pillow and floor.
If rough still silver/no physical improvement or loses proper light,
leave both off. If a mode passes visual, measure native FPS/1% low/P99
in controlled A/B versus 0.9.2-a. Re-run exact regular final package
after explicit default promotion (not this source-key test). No release
without actual physical acceptance.
