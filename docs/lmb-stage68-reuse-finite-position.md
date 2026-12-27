# Stage68: reuse exact finite-guard position bits in the unpack VS

Stage65 V100 counters found 147,102 admitted geometry packets out of
3,171,894 recorded (4.64 percent), with only about four groups per title
command. This stage does not narrow the indirect dispatch envelope or
pretend that those inactive packets can already be removed. A separate
GPU-driven batching/recompute design still needs exact producer and
resource-order proofs.

For the live packets, the unpack vertex shader previously read all three
positions (raw four-component load for each), checked every component for
NaN/Inf, then loaded the selected position a fourth time. Reuse the
already-validated raw position bits for the selected vertex, selecting
when each guard load is available and bitcasting back to f32. No change
to cull policy, primitive order, scratch format, other attributes, or
native Mesh path. Removes one 16-byte raw load for each valid unpack
vertex; register/ALU tradeoff and V100 FPS remain unmeasured.

The existing grouped, direct, barycentric and indirect native raster
fixtures exercise distinct positions. New native fixture poisons each
corner independently with NaN, +Inf, -Inf and requires every pixel clear
after both scratch reuses. Native DXIL validation and WARP are mandatory.
