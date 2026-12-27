# Stage66: coalesced private NoMesh scratch export writes

Stage63 on V100 improved with larger scratch but still spent ~1.32 s GPU/frame.
The LMB NoMesh lowering emitted a separate raw buffer store and lane guard
per physical attribute word, unlike the scratch initialization path, which
already writes up to four words. Emit one lane/predicate guard per title
export, and use contiguous masked one-to-four-word fragments in original
physical word order after the native packed-half conversion.

Gaps, overlapping/repeated destination words, and all lane/record bounds
remain exact. No cross-export merging, no new title resource accesses or
attribute omission. Native mesh and ordinary rendering unchanged. Source
test covers split/gap/duplicate/wrap; the actual signed DXIL WARP scratch
writer fixture verifies the original expected words after gapped, overlapping
and disabled exports. The existing shader and GPU regression pipeline is
retained. This is a compute-store instruction and control-flow reduction,
not a packet-envelope or confirmed playability fix. V100 timing is pending.
