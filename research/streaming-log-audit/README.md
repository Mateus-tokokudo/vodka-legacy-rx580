# Streaming evidence audit: #329 / #332

This is read-only research, not a runtime change. The #332 public launcher
attachment ([comment](https://github.com/cgz12345/vodka-legacy/issues/332#issuecomment-8096245227))
contains eight separate v0.9.2 processes. We do not redistribute the raw log;
it includes local paths. Reproduce with Python 3:
`python audit.py /path/to/launcher.log`, then `python -m unittest -v`.
The attachment SHA-256 and aggregate counters are in result.json.

The final, substantially longer process is the useful observation:

* 250 card-memory summaries, 225,000 reported budget observations:
  220,471 above the target (97.99%), 4,296 at/above the effective budget (1.91%).
  Median sampled local use 6,622 MiB vs median target 6,385 MiB.
* 218 of 250 summary snapshots show 0–1 MiB of retained texture cache.
  Across 42 streaming reports, cumulative pager budget, space and paging
  refusals are zero. This does **not** imply there was enough card headroom.
* Terminal counters report 97,070 texture compaction moves, 23,905 MiB moved,
  and 54,543 failed relocation attempts. The latter are not 54,543 failed
  title asset requests; the existing counter cannot distinguish refusal causes
  or tell whether later retry succeeded. Moved MiB is cumulative, not a
  resident footprint or elapsed GPU time.
* In this final process no rounded summary snapshot is uniquely eligible for
  the old FG-inclusive burst trigger versus the ordinary base trigger.
  Two such snapshots occur in the seventh, much shorter process. This weakens
  the hypothesis that FG-only burst trimming explains sustained streaming
  pressure in this log. Sparse summary snapshots do not capture every burst.
* No route/symptom timestamps or matching 0.8.11 trace were provided, so these
  observations cannot establish causality or validate a regression fix.

Source confirmed at generated tree
`f26689d31c7463919f2fa70c9954c19f2b13033e` (Continued 1.1.3 + Legacy).
The current candidate already has worker compaction, bounded slices, revision
and refusal-specific retries; `LARP_STREAMING_RECEIPTS=1` separates relocation
reasons, publish events, cache retention and piece refusal, with bounded 120
title frame intervals. It also exposes `LARP_KEPT_BURST_MODE=base/off` and
`LARP_STREAM_EARLY_RELIEF=1` as opt-in experiments. Do not globally weaken
memory margins or turn off compaction based on this evidence.

After the bedroom acceptance, prioritize a matched RX5700XT city-driving
comparison with identical game executable/settings/FG, save and independent
warm caches: 0.8.11 vs the candidate default, then candidate default vs
one opt-in at a time only if necessary. Check actual road/car/LOD appearance
and clipping, frame-time tails, local budget and refusal/publish receipts.
Distinguish streamed mip/geometry issues from physical completion, and do not
ask the reporter to repeat diagnostics unnecessarily. V100 or WARP alone is
not an AMD hardware/streaming acceptance.
