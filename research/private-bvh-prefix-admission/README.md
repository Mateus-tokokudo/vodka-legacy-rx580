# Exact indexed live-prefix admission before resident BVH planning

The previous candidate bounds indexed input at the copy/decoder stage.
Static audit found an earlier metadata selection gate still charging the
full declared vertex envelope against 384 KiB. A valid much smaller live
piece could therefore be refused *before* the earlier fix is reached.
For the explicit private GPU-input experiment only, when the original
metadata estimate exceeds the budget, consult the exact current indexed
live piece range. Admit a smaller extent only if it fits the same
remaining budget with index and transform bytes. Retain the title
descriptor's declared vertex count; reprove exact source identity and
bounds at planning, submission, and landing. Nonindexed and ordinary
paths unchanged. The CPU fallback under this opt-in uses the same
bounded indexed prefix, with its own strict source/digest proof and
existing out-of-range corner rejection.

Two sampled resident diagnostics distinguish an empty/stale geometry
plan from a proved plan whose actual GPU builder capture refuses.
Synthetic tests preserve the cap, reject absent/too-small/overbudget
proof and leave the nonindexed route unchanged. This is a static
admission-gate correction, NOT proof that the earlier real BLAS-zero
result was solely caused by it or that a real BVH now works. The exact
previous fdcc47a WorkBuddy test is still pending. Keep no-release guards;
only use this candidate for a further targeted game test if the previous
test requires it. No new hardware capability bypass or unproved reads.
