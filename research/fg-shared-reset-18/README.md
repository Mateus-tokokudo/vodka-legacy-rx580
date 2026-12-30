# Shared FG / warp reset receipts — #18

[Astinix's expanded report 8222730660](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8222730660) includes the same two sessions as earlier, not a new experiment. ZIP SHA256 `79a0f75757fc1ccf15845c114a1f11f2a49dbe2fc451aa2d254bd8443416d213`; three entries CRC PASS. TAAU log SHA `1829c4114013feeb1d70498955491d10580f687fd6ac1e99c82d2883e335148f`; XeSS-Balanced SHA `17a43cb97303d5df720648232f4705ee88b08cf886302d2e508626261b10fd75`. No raw logs republished. Report's grouping independently reproduced:

| mode/window | reports | accepted | resets | explicit missing | pauses |
|---|---:|---:|---:|---:|---:|
| TAAU missing | 43 | 2565 | 304 | 61 | 61 |
| TAAU continuous | 84 | 4674 | 224 | 0 | 0 |
| TAAU remaining | 83 | 328 | 28 | 0 | 7 |
| XeSS continuous | 954 | 55081 | 4827 | 0 | 0 |
| XeSS remaining | 327 | 1686 | 173 | 0 | 33 |

Continuous means accepted>0 and no without-input or pause events in same report. Same exact 0.10.1 package and GTX1070 logs, XeFG generator in both; not evidence about FSR/DLSS/MVFG SDKs. Resets in continuous windows show missing inputs cannot explain all resets; neither reset nor pause counts identify visible glitch frames. No matched scene comparison or synchronized slow-motion screenshot. Keep all reset safety/ordered handoff. [Reply](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8223308441) acknowledges results and no additional run needed.

## Internal diagnostic leaf
`shared-reset-receipts.patch`, SHA256 `9f7563e16bcb7a7ff49834f25ddca7e14ff12561001c0f0178a2b1f5a6b73a9f`; exact cumulative predecessor tree `54cabcb631bf9bd2d2cfaa0e74290560ef9a7634`, final tree `167d2dd7d2363ac4876fd25ca4900c48af213ac4`. Source tree reconstruction, five prior leaf hashes, diff check, reverse apply check, remote byte identity verified. Windows CI pending, no new release.

Opt-in runtime-only `LARP_FG_RESET_RECEIPTS=1` carries diagnostic bits alongside shared Inputs. Existing kept_reset/carry_reset and input signature logic remain the decision sources. Counts once per successfully consumed shared FG/warp input, before backend acceptance; overlapping producer request, valid-pose frame gap, position, rotation, FOV, pending/submitted carry, no prior signature or changed signature; an actual reset with no reason is counted separately. Counts coherent under a diagnostic-only mutex. Carried bits mark replacement boundaries, not the provenance/serial of the abandoned input; signature-without-prior includes first input or a missed previous one. No frame event trace, no raw camera contents, no claim describing visible glitch frame. Standard host meter reports aggregate; flags never affect decisions. Equivalence/overlap unit test, existing explicit-cut and carry tests, runtime cache identity regression in cumulative CI. No shader changes, no new GPU work, no relaxed safety resets.
