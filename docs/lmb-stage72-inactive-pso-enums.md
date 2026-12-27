# Stage72: canonical inactive NoMesh raster state enums

Earlier local V100 reports showed about 1,260 native E_INVALIDARG
pipeline refusals; their exact causes are not all identified. A previous
native fixture alone failed with zeroed disabled enum fields (Stage60
fixed only the fixture). Static audit found that the real private
NoMesh raster PSO still forwarded console blend/depth-stencil subobject
fields directly, except for the existing integer blend handling.

Normalize just ignored fields for the private NoMesh raster PSO:
disabled blend factors/ops, disabled logic operations, unused render
target entries, disabled depth comparison/write mask and disabled
stencil ops/masks. Preserve all actual live target write masks, active
blend/logic operations, active depth/stencil state, independent blend,
alpha-to-coverage, rasterizer and bound formats. No enabled invalid
state is guessed or force-disabled. The depth-bounds stream uses the
same canonical depth/stencil fields and original depth-bounds flag.
Distinct PSO disk-cache identity. Native Mesh and ordinary graphics
paths remain unchanged.

The native alternating compute/raster WARP fixture now uses this exact
production function on deliberately zero-initialized disabled enum
fields, with the existing nonzero pixel/ordering assertions intact.
Additional CPU fixture asserts enabled blend/logic/depth/stencil
values and live write masks unchanged. A successful CI does not prove
the retail E_INVALIDARG cause or reduction; obtain exact V100 counts.
Do not enqueue another full test until the already queued Stage71
cumulative result calls for it.
