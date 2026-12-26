# GTX1070 Wine autofocus follow-up (#336)

The reporter separately isolated CS_AutofocusSceneDepthScanInitialReduction
(hash 4996d173208d83eb) as another crash during play on the same configuration:
https://github.com/cgz12345/vodka-legacy/issues/336#issuecomment-8105726398

Extend the previous two-pass compatibility omission to precisely this third
hash, with no changes to adapter/Wine/no-DXR/stage/culling guards or user
override. Update the exact policy matrix, including all three hashes, and
retain the unrelated hash and adapter negatives. Windows and V100 untouched.
The report is not evidence of a translation fix or verified autofocus
quality. No GPU test on the affected Linux hardware has yet been performed.
