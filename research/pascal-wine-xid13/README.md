# Narrow GTX 1070 Wine Xid 13 workaround (#336)

Community report #336 by martinchooxp describes reproducible GPU device loss
on GTX 1070 PCI 10de:1b81, NVIDIA 580.196.11, Proton/vkd3d-proton. Their
local skip of compute container hashes dd411d22d78b3625 (GenerateRayBins)
and 488b12f581b37bfc (Disocclusion) survived 56 minutes in-world. Skipping
only the first was insufficient. A third autofocus shader appeared in a
breadcrumb but was not individually implicated; it is not omitted here.

This candidate implements the observed narrow workaround through the existing
single-compute pipeline skip route (not a driver or translation fix), selected
centrally in the vendor policy. Exact desktop GTX 1070, Wine and actual DXR
Tier 1.1 absence must all hold; native Windows, RTX, Volta, other Pascal PCI
IDs, multi-stage and culling pipelines are untouched. User override
LARP_WINE_GTX1070_XID13_FIX=0 disables the automatic omission, without
changing any explicit LARP_SKIP_PIPELINES override. No shader assets or
untrusted binary from the report are used.

The matrix test covers enabled/disabled, exact/other devices, vendors,
Wine/native, DXR/no-DXR, compute/pixel, cull, the two known hashes and the
unproven autofocus hash. Real Linux Pascal testing is still required; the
reporter's 56 minutes applies to the original local workaround, not this
candidate. Image quality effects from skipping these passes are unknown.
