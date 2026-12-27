# Stage73: relocate only synthetic corner columns in saturated signatures

Stage65 reported 342 repetitions of the exact no-input-row-left refusal.
Stage67 admits matching flat title columns, but its spare mask still must
match the original physical column. On a fully occupied signature with
free disjoint columns elsewhere this rejects a representable corner.

Only in the paired NoMesh full-width route, after existing allocation
strategies fail, use a legal contiguous vacant span in a same-type flat
row. The original title signature, IDs, columns and VGPR lookups do not
move. The relocated corner name embeds its original column; the paired
unpack linker requires a single matching full-width original semantic,
index, type, source column, width and actual flat interpolation from PSV,
then resolves the original mesh output and uses its exact corner offset.
The synthetic column is only its physical destination. Packed halves,
ordinary/native paths and ambiguous or incompatible rows remain refused.
The final shared-row check still rejects late interpolation/overlap changes.

Tests cover allocation/reuse without original changes, scope, packed and
interpolation rejection, source offset with mismatched/ambiguous column
refusal, and an actual paired saturated PS/VS fixture with a relocated
signature. Windows CI requires native DXIL validation and full existing
WARP regressions. A reduction in game refusals or measured FPS is not
claimed until WorkBuddy reports the cumulative candidate on V100.
