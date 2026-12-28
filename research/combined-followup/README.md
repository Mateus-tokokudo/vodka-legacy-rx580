# Unpublished combined follow-up developer candidate

The current manual V100 acceptance package (e942f477, run 52286518488) remains unchanged. This separate coexistence/build exercise is not the 0.10.0 release or a replacement for the pending bedroom task. The Pascal contributor supplied a filtered source-review series on 2026-12-28.

Reconstruct `f26689d31c7463919f2fa70c9954c19f2b13033e` from the verified source artifact and apply the existing independently tested patches in the following order. Every input and resulting tree is pinned, no hunks were changed or dropped. Local replay and git diff --check passed.

| Stage | Exact patch SHA256 | Result tree |
|---|---|---|
| `research/rdna-followup/low-vram.patch` | `7a25b4faf8d3df00c3724fa6e39c1b501330f5ce3f1e986f931c09ad7fef7f2f` | `288f7a29c6e8f73aaf7858905d131cd4fc4fb613` |
| `research/dxil-validator/optional-validator.patch` | `277353046529510a23bf097947914c6cc36f5854a3cb02acef398b36b5ffa9a6` | `b47a7d92e17f8a0683ef6ae72e83002caa327a66` |
| `research/rdna-followup/composite.patch` | `e4f504d8fd9756573885465fea823a61eb943790e96c90b80a652baa83f87ea9` | `5891fa62bfb8007150c5a19652a6e825c5ada68c` |
| `research/pascal-345/upload-span.patch` | `39d36e7d4b00ee6963c8d87407ed384162a46d77f6e9196432e1be5adeb8ad23` | `862ee4d539d88ed6ff467a5600556896634a061c` |
| `research/carrier-plan-audit/carrier-launch-plan.patch` | `879522cf977304f898f86154f00774f492f2833fdeb693dc48cce863f167edd9` | `977b805cef851941ca7427a519da202e85b95a4d` |
| `research/alias-346-audit/alias-carrier.patch` | `1eb5ed3b677c0d0cc2a0f466a5876a44fa22045dc1fe36e3c768fd51744c94a4` | `ae7469a6b0a1541c14fb86999ea0e83b7acc4fae` |
| `research/rdna-combined-audit/low-vram-prep-warp.patch` | `a923b2a4e4c5c7ca210e99c82e0894a9c0466da42083178d4198f9637a3b3f96` | `601770dc59ce16265d0b1fe9fd196dad777431a6` |

| `research/probe-limit-18/preserve-probe.patch` | `7fa8f05121b1b99e719bc9ee8cfdec55099c824f1e4a6cea9cfbd46aa32e79cd` | `eed105e3d446052e90bd4158f6fd798b134b7ef9` |

| `research/pascal-345-followup/guarded-arena-wave.patch` | `b14ee054472429d9eabfcd8bc98c69345037e56858926f38d56d35c9c836c66d` | `f78aab734cdb57947ab4f6f2c4aae023efeeb32a` |

| `research/pascal-ring-345/wide-ring.patch` | `415d1db3ff4cc49dd0ace6fc94b5b98f5597c2bda08edb2be1fd32acd6e1f056` | `b24365196b4d4b2b3121fea003a3fe5c97913a1d` |

| `research/pascal-source-345/strict-mesh-output.patch` | `f270d6fd0db60e0c151d1b69c292eabe1c2a53c057b049770f72af1b7ee91b7d` | `4212726aaea4ec7542d58ad39ba7897d9e739aa2` |
| `research/pascal-source-345/segmented-cache-key.patch` | `a00d0b203339fddfc61f432a4838b19842869fcbd2042fef7afb497619869868` | `bd92c294c5cd082a9435f7ef9127a6c89c74a486` |

| research/combined-followup/manifest-native-default.patch | ff8a8d9e5e46de97dd6986155e11152832ebe4bfe980950cf80d0be3724a8dc3 | 42c662fd1be1906af30dde9b1fce36be1d3bffe0 |

The workflow reruns the runtime policy, cache identity, DXIL validation, WARP mesh/alias tests, signed optional runtime installer and launcher attempt history tests on the combined tree. It builds only an unpublished developer source-key Windows package from a clean local commit, with the normal build/pack coherence guard and pinned third-party Virage artifact. No release API is used; no main/default or stable tag is changed. The optional signed DXIL dependency remains process-local and is not bundled. Experimental color recovery, low-memory recompute and larger upload-span options remain off by default. There is no title imagery, FPS or hardware evidence, and the #339 workaround remains opt-in, not a proven color fix.

The previously pinned physical test takes precedence. Do not queue this new build or activate any optional feature just because the combined package compiles. Once the actual bedroom and FPS acceptance are established and community source patches audited, integrate verified choices into the final replay and repeat the exact default build validation.

The #18 follow-up integrates tenaviel's no-RT probe-cap experiment, explicitly opt-in and separate from the bedroom FinalGather specular experiment. The ordinary cap remains the default. See [probe-limit audit](../probe-limit-18/README.md).

The second #345 report motivated a guarded **opt-in** GTX 1080 Ti arena tier at 128 MiB and precise wave refusal diagnostics. See [follow-up](../pascal-345-followup/README.md); original defaults and wave safety gates are retained.

The third #345 report shows slot collisions after arena pressure is reduced. See [guarded 128-slot experiment](../pascal-ring-345/README.md). The ordinary 64-slot allocation and batch limits remain unchanged.

The first community-source port isolates strict mesh output arithmetic from the scheduler and dynamic arena work. See [source review](../pascal-source-345/README.md). No claim of title image or FPS improvement before internal hardware validation.

Manifest generation on c409127 failed after both AMD passes with unexpected translation override: the native AMD built-in selective live-quad list was treated as a user override and the Wine fixture used physical-process Wine detection. The patch keeps the exact list in the settings signature, uses the published host Wine fact, retains all explicit override rejection and checks the settings before and after measurement. The five fixture regression checks default policies and explicitly overridden signatures. No manifest inventory is reused or fabricated; regenerate all five profiles with the corrected binary.
