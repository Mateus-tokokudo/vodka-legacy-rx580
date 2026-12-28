# 0.10.0 preparation — Continued 1.1.3 only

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
