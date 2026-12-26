# Opt-in resident BLAS tile-local spatial order

Source candidate adds one separately compiled GPU compare/sort dispatch before
the existing four-way bounds reduction when both `LARP_PRIVATE_BVH_GPU_BLAS=1`
and `LARP_PRIVATE_BVH_GPU_LOCALITY=1` are selected (at least 64 padded leaf
slots). Default behaviour and old builder fallback remain unchanged. Every
64-slot tile sorts a deterministic 18-bit Morton centroid key plus 6-bit
original slot index, including unknown/invalid slots at the end. Only leaf
reference and first-level bounds order change: original vertex/triangle/node
storage, exact generation/authorization, invalid exclusions, capacity and
query ABI remain unchanged. Scratch storage does not grow: the final unused
dword in each leaf bound stores its sorted rank's original slot. No CPU
readback/fence wait is introduced. The sort has a separate shader entry point
so the unsorted builder does not carry the sort's groupshared allocation. If
the optional PSO is unavailable, the original input ordering is used.

Local CPU model passed four checks: all 65 valid counts across random
permutations, duplicates, Morton bit expansion, finite extremes and spatial
adversarial tile. For a 64-slot interleaved four-cluster example (one invalid
triangle), worst leaf-parent extent shrinks from 385 to 7 units, without
changing leaf population. Actual DXC SM6.0 compilation and DXV validation
passed separately for main and sort_main. Both stage replay tests and exact
index patch replay passed.

The Windows CI retains all prior gates and adds the actual production FXC
CS5.1 shader, GPU original/reordered construction, native GPU freeze/join,
native SSGI positive/negative ray comparisons and invalid geometry/stale token
rejection. GPU node readback is only in this fixture, not runtime. The fixture
requires measured AABB extent shrink on WARP. Actual WARP execution and V100
cost/coverage remain unverified until CI and game tests. This is *tile-local*,
not global Morton/SAH; it cannot establish universal performance gains.

Cumulative integration: exact raw locality patch bytes unchanged from isolated proof; now applied after alias freshness and native Vega J1 profile. Base source 690cf3956c024fb85856064d746d9cead22ffc9c, result source 483d3835bb38df45cb95ccb5ca9fa71b813af547. Windows workflow also retains both actual alias WARP receipts and early J1 policy gates.

FXC cs_5_1 gate: a UAV authorization read is potentially varying even when immutable. Rejected lanes now participate in every group synchronization with hole keys, while global buffer reads and writes remain authorization-gated. The native WARP equality and spatial-extent gate remains mandatory.
