# Exact fixed-width index triangle admission (private BVH only)

Earlier real V100 input footprints were rejected with live-piece used
bounds smaller than requested spans, e.g. 2562 bytes vs 2384. Their
source roles were not identified. In addition to the independently
bounded vertex prefix, fixed 16-bit or 32-bit index data can have the same
problem. In the opted-in private GPU-input experiment only, select at
most the complete index triples inside the current exact ready live
piece. Keep the original title descriptor and rendering untouched;
private candidates are known opaque subsets only, never evidence of a
miss. Packed index format 53, ordinary/native input, invalid counts and
missing proof remain subject to existing guard paths. All later exact
source, alignment, transform, index/vertex decode, generation and actual
submission checks remain required. Rate-limited receipt states exact
original/selected counts and bytes. Actual V100 proof is pending;
current queued fb70c43 has full CI success and is still the first test.

The targeted unit test verifies partial u16/u32 spans, no truncated
triangle, no packed/nonindexed admission, overflow and bad counts and
actual decoder result with an incomplete sentinel tail and bad vertex
bound. Full native WARP BLAS/TLAS/SSGI regressions remain mandatory.
