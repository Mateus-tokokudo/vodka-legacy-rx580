# #339: experimental Navi 10 LUT recovery (developer-only, off by default)

Credit: [1196933394, issue #339 and follow-up contribution](https://github.com/cgz12345/vodka-legacy/issues/339#issuecomment-8119182384).
The contributor demonstrated on an RX 5700 XT (AMD 1002:731f, native Windows, clean-miss non-DXR) that the ordinary gameplay composite reads a spatially flat 33³ color LUT; raising the phone or using Photo Workshop selects a different LUT and restores color. Their private replacement of 358af4aa959a170b on the official 0.9.2-a binary increased mean scene saturation from about 0.063 to 0.207 and luma from 64 to 145 in the reported outdoor view. The evidence concerns a post-process lookup table, not BVH or GI. The root cause of the title's zero weight and the source LUT contents remain unverified; the weight of an identity term can legitimately be zero in a healthy blend.

## Independent review and safeguards

Reconstructed the source against wrapper `71b95e0c6920f2ee1960905b0d13419c998719f5`, verified exact prepared tree `f5e7036d9f7408aa820262cb3779b3109368f17c`. The posted original patch SHA-256 `36806f8f097ce62623336613858efa7438a5fc98f40e3d5681925180291a2b74` applied cleanly and reproduced the contributor's source tree `b499d1c69b365db0a89f68fbba17475c9b2c056c`. The contribution was inspected, then adapted, not blindly merged:

- Bundled replacement selection is opt-in, via `LARP_NORT_LUT358_RECOVERY=1`, only on selected AMD PCI device 731f, on native Windows with clean misses and no RT, and one of the two known noncompact descriptor layouts.
- Shared replacement selection and warm-manifest identity use the same policy. When disabled, the bundled replacement is excluded from the digest and the title translation is used. Explicit custom shader packs are not silently rewritten.
- Only the observed weight tuple (1,0,0,0; identity ramp weight 0) is changed. All other weight tuples, including other zero-ramp mixes and all nonzero ramp weights, are preserved. This is still a diagnostic recovery; it does not prove the source LUT was invalid or establish that all such tuples are defective.
- Packaged standard and wide sources differ solely in the two descriptor slot constants. No broad AMD/Non-RT default, no new root resources, no ray query, no hardware capability changes.
- Official Linux DXC v1.10.2611 (verified archive SHA-256 71ee050836a94a9086dd8dfae37c7aa82e7bec55743f4601c3c38d6fb648f005) compiled both actual shaders using the package flags. Standard 5000 B, wide 5004 B; equal compiled resource binding tables (b0, s0, t252 space1), 8×8×1 groups, no ray-query operations. The Windows workflow explicitly runs the native policy, default cache identity and runtime loader contract on the built pack.

## Acceptability

The adapted shader is not yet hardware-validated. Keep the default and existing stable release unchanged. On owner-controlled RX 5700 XT only, compare the matching full candidate with flag off/on in ordinary gameplay, photo/free-camera, repeated phone raise/lower, indoors and night. Require recovery of chroma without destroying intentional color grading, unchanged UI, and ordinary frame pacing. White text/speckles and visual issues unrelated to this LUT are not solved by this patch. No need for ordinary users to repeat experiments. Do not claim this guard is a root cause fix or that it improves the V100's BVH.

First Windows run 52102566732 compiled the paired package, passed both exact LUT policy tests, the actual packaged loader contract and V100 crash regression tests. Full runtime regression failed solely at the existing centralized vendor-selector lint because the LUT gate called the vendor enum directly. The follow-up switches it to the existing central `vendor::amd()` predicate without changing selection outcomes, and enforces this lint early in the next CI run. No new RX 5700 XT hardware test has been performed.
