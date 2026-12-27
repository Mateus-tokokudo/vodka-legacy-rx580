# Stage67: exact spare columns in flat generic title rows

Stage64 hardware result had 342 identical corner-row refusals, zero resolved.
Sharing only synthetic/private rows was insufficient. The paired NoMesh PS
and unpack VS may now use disjoint unused columns in an existing generic
flat full-width row of the same component type, only after vacant rows and
private-only rows are exhausted. No title semantic/column/row relocation.
Ordinary GS/native translation, packed and half-width inputs, system values,
smooth/mixed interpolation and overlaps remain excluded. Because input
interpolation can be finalized lazily, the final PS signature rechecks
every title/private shared row before DXIL construction; paired VS still
requires an exact source and matching interpolation.

The negative scope/overlap/type/half tests and saturated real DXIL producer
fixture now require a title/private shared row plus the old two private
rows. Full validator and WARP regression is required. This is a measured
failure follow-up, not evidence that the actual 342 refusals are gone; do
not release until verified on V100.
