# Stage74: actually saturate exact corner placements in the native fixture

Stage73 runtime typecheck passed, and the two new direct allocation and
source-column proof tests passed. The native paired saturated PS/VS
fixture assertion failed: original row 4 still had columns 0..1 free, so
its second source-5 corner could correctly use an exact placement rather
than requiring relocation. Fill both exact spare spans at rows 2 and 4
with independently used two-component corners; require their exact
physical locations and then require row 3, column 1 relocation for
source 5's second corner, with the original semantic/source column.
Both PS and VS must still pass native DXIL validation. No production
code or test gate changed. Re-run full CI to prove the intended branch.
