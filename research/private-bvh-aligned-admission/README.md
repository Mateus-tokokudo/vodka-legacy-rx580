# Resident BVH aligned index admission and exact source byte budget

The V100 e4cf4fa report showed actual source pieces rejected with requested
spans outside live used ranges and no landed BLAS. Earlier fixed-width
triangle prefixes are bounded by logical piece length. The GPU raw-buffer
resident route also needs the last complete DWORD. For an indexed ready
piece, a 6-byte final index triangle may not fit that aligned footprint.
The new resident-only path retains as many complete triangles as fit the
exact aligned live extent. An exact CPU source can still upload its full
logical bytes with private zero padding, and the independent CPU/readback
path remains unchanged. Packed format 53 remains unchanged, as do all
source generation, submission, shader corner bounds and destination checks.
No neighboring piece bytes are read and omitted geometry proves no miss.

BuildInput now checks the byte limit before metadata lookup but debits it
only when a CPU source has a proof and an actual read will be attempted,
or an exact GPU span is accepted. Metadata-only refusals no longer exhaust
the resident candidate byte cap. Failed actual reads and admitted sources
remain charged even when later geometry inputs fail; bounded work is not
refunded. Existing frame attempt limits, recording and actual GPU credit
caps stay unchanged.

Unit fixtures cover u16/u32 aligned tails, offset and malformed counts.
The actual GPU/CPU WARP source fixture requires unregistered input to be
rejected before any byte debit, then exact accepted CPU and GPU charges
and real hierarchy readback. This is a targeted source-path correction,
not proof the actual game now has BVH hits or improved FPS. Full CI and
the next V100 report remain mandatory.
