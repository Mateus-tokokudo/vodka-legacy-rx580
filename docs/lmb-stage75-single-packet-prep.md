# Stage75: skip shared-memory synchronization for one complete packet

Stages69–74 introduced exact compact mesh layouts; when they fit all
65,535 native groups in one packet, the packet prep only needs lane zero.
Emit that packet directly after the existing budget admission, with no
shared-memory store/barrier. All lanes exit uniformly on the dispatch's
one-packet root constant. The multi-packet route still uses the original
barrier and all packet writes, including zero-work packets. Zero requested
groups now avoid no-op atomic max/add, while record/refusal metrics and
actual budget accounting are unchanged. No clipping, new waits, or
relaxed GPU count validation. This targets prep overhead, not a claimed
measured FPS increase.

Expand actual device-local WARP prep plus ExecuteIndirect readback to
cap=65,535 (one packet), max group and zero-group records, all old caps,
zero counters, oversized and invalid Y and saturated budget cases. Check
every packet, actual executed groups, budget, admitted metrics on/off,
and original requested/max/logical/refusal counters. Full normal CI and
native FXC/WARP required before considering any candidate test.
