# Vodka Legacy migration to Continued 1.1.2

This separate development branch switches the planned upstream base to the
canonical Continued 1.1.2 tag (8d539d402e1c9d980677b20888ce91b287e6720b).
The existing vodka-dev research candidate and WorkBuddy queue remain
unchanged. No public release, native-renderer capability bypass, automatic
mods/telemetry, or new runtime download is authorized by this migration.

The exact fully Windows-CI-verified previous Legacy source
(395b1d2 wrapper, 1c68d25... source tree) and the Continued source both
share the original 0.9.2 tree as a synthetic common parent, rather than
assuming an upstream mirror has identical commit ancestry. The independent
three-way merge started with 80 conflicted files. It automatically retained
hundreds of clean changes and imported Continued's normal renderer and
separate native tree. Initial audited resolutions cover 22 conflicted files,
including resource-marker policy, module declarations, compatibility settings,
camera recording, diagnostic counters, vendor policy, validated blob-cache
loading, and 14 locale files. Exact source index and stage blobs are pinned.
58 files still need explicit conflict and semantic review; notably draw/host,
memory/pipeline, frame generation, launcher, and package rules. The source
is not buildable or ready for release until these are resolved and all new
CI/regressions pass. No claim of game support or FPS improvement is made.

Run:

    python3 research/continued-112/prepare_migration.py --out continued-source --ledger continued-ledger.json

The audit is intentionally successful only for the exact known partial
merge, not a successful game build. Once all conflicts are resolved, a
new ledger and actual code/Windows/WARP/package validation are required.
The ongoing validated 0.9.2 NoMesh, BVH, SSGI and legacy vendor paths must
not be replaced by a hardware mesh/RT check bypass. Review the native
renderer separately; it is not the old-GPU route.
