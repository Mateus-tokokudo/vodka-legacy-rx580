# Stage69: compact mesh-only scratch to reduce the worst-case packet envelope

Stage65's physical GPU readbacks showed that about 95.4% of recorded
indirect packets admitted no work. It is not safe to predict the GPU's
current indirect argument count using a stale CPU readback. Instead reduce
the exact worst-case scratch requirement for the subclass that cannot
consume generic vertex/primitive exports: a graphics PSO containing exactly
one title mesh stage and no pixel stage. The compiler preserves every
original signature ID and executes the original lowerer and half-pack
checks, but drops only generic scratch stores and packs retained system
outputs at new exact offsets. Every position, clip/cull output, triangle
index, group ID and original dispatch bound is retained.

Separate full/compact private translation and weak compute PSO cache
banks prevent cross-binding. Compact states explicitly reject any pixel
stage, including a pixel shader with no declared inputs; if compact
translation/build fails, retry the original full layout. Native Mesh and
ordinary pixel-linked NoMesh paths remain unchanged.

Synthetic fixture with 128 vertices/primitives, 62 vertex dwords and one
generic primitive dword: system-only data is 6 vertex dwords, including
clip distance. With a 256 MiB buffer the full exact 65,535-group envelope
takes 8 packets, the compact layout takes 1. No truncation or guessed
command count. The actual retail proportion of mesh-only shaders and FPS
improvement are not yet measured. Native WARP verifies exact compact
primitive and packed generic export fixtures, ordinary output remains
unchanged, and compact/PS link is explicitly rejected. CI required.
