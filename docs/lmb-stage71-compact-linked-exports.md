# Stage71: extend exact scratch compaction to pixel-linked Mesh pipelines

Stage69 compacted only mesh-only graphics states. Stage71 addresses
ordinary paired mesh/pixel states: use the **actual sealed private
translated PS** DXIL signature and the very same unpack linker to locate
every vertex, primitive and synthetic barycentric corner input. Keep an
entire original physical export record if any channel is consumed, plus
all required system outputs. Preserve original signature IDs, packed
half validation, group IDs, triangle indices and complete dispatch
limits. Repack only unconsumed generic scratch outputs and resolve the
actual linker again; an omitted output cannot be read by another PS.
No inference from shader names, no guessed GPU argument count, no
clipping or changes to native mesh.

Both single and mapped private variants are attempted only for an exact
two-stage title mesh/pixel pair, with the full layout fallback on any
refusal. The linked compute and PSO cache is separate from full/depth,
keyed by actual sealed PS bytes (digest plus full byte equality) and
bary policy, bounded to eight consumer entries per title mesh. The final
pixel stage must match those exact bytes before creating the paired PSO.

Native fixture uses the actual decoded packed exports and synthesized
corner consumer: scratch vertex words 66 to 6, preserving both packed
words and actual index/position readback. A second WARP test checks the
same nonzero pixels for full and compact vertex/primitive generic
exports, and explicitly refuses a different PS that reads the omitted
primitive. Runtime metrics include linked_single_commands,
linked_full_reference_packets and linked_recorded_packets, a subset of
the compact aggregate. Count the same exact full envelope at the same
scratch budget, never use that reference to dispatch. CI and real V100
measurements are mandatory; no physical performance claim yet.
