# Native TAAU XeSS FG interruptions (#18)

[Astinix 11:02 UTC follow-up](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8218749466) supplies two archives with a report and actual logs. Public archives SHA256: logs.zip `ba1276ab83c2461fd659e6566e3c98825965f081981be99e3b1054908297803b`; Vodka-0101-report.zip `99a64b92cc7e9551b885d1a63ae43070a886d1b32d036ddf8d5ef3febaf4d56b`. Neither contains a synchronized capture timestamp. Read only report and text logs; no raw logs or private paths included here. Both exact stock 0.10.1 GTX1070 / 582.78 / 2× XeFG; TAAU 1280×720→1920×1080. TAAU ran 10:39:52–10:57:43 UTC.

Independent receipt re-count of filtered log, no duplicate counting from raw archive:

| Measurement | XeSS Balanced | TAAU |
|---|---:|---:|
| 5-second reports | 1281 | 210 |
| Accepted | 56767 | 7567 |
| Explicit missing | 0 | 61 |
| History resets | 5000 | 556 |
| Continuous-input reports | 954 | 84 |
| History resets/accepted in continuous reports | 4827/55081 | 224/4674 |
| Arithmetic mean native/shown FPS (continuous reports only) | 11.45/21.89 | 11.05/21.56 |

TAAU's 61 explicit missing receipts occur across 43 intervals, 1–3 each, with exactly 61 pauses and 47–76 accepted frames per interval. Both runs have zero camera/flag/extent/invalid guide/stale-epoch and SDK enable/tag/present failures in present receipts. TAAU also includes 20,001 no-submission events including many 50–60 Hz plain menu/cutscene-like intervals; cannot label them all gameplay faults. The 10:42:19 UTC once-per-reason producer warning is `native recording crossed a frame or upscaler reset`; only one warning of that type is logged, not a count of misses. Source `list/thin.rs:4952–4964` captures title inputs before ordered handoff; `draw.rs:14121–14124` and `dlssfg.rs:1056–1060` reject stale recording stamps; `xefg.rs:852–861` disables generation for an unavailable receipt and subsequently warms history. This explains a *possible* temporary dropout mechanism. The 61 explicit misses, source warning and screenshot are not one-to-one correlated. No controlled speed comparison or causal visual claim.

## Candidate (diagnostic only)
`native-stamp-receipts.patch` SHA256 `1bf1f21dda50fc357e5e05cf380a55c4aba2e4d0bf5fb08d285b138b87f69903`, applies to exact 0.10.1 release source SHA256 `66c1d8c1f9934eb0043c05d81e93bf8be7c6b5f165018e3c79580d7aa624a1ba`. Adds four producer rejection counters (no stamp, frame crossed, epoch crossed, both) to existing five-second XeFG meter; they are not exact per-present receipts and should never be summed as such. Preserves exact previous guard, no stale inputs accepted, no timeout change, no suppression of cuts/epoch resets, no frame-generation or image behavior change. Extended existing pure test for all four classes and existing present receipt/input tests in targeted CI. No hardware re-test or release claim. Only if evidence shows exact safe correspondence can the handoff be repaired rather than eliding the guard. [Maintainer reply](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8219489700).