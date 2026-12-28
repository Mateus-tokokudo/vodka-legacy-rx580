# Vodka Legacy — Continued 1.1.3 development migration

> [!WARNING]
> **Experimental source migration, not a stable release.** Do not install
> this candidate over a verified Legacy installation. No physical old-GPU
> gameplay or FPS improvement is established yet.

Based on the verified Continued 1.1.2 merge and cumulative [Continued 1.1.3 upstream](https://git.gtahub.st/ClemEsBot1/vodka-continued/commit/b2676aa62d760f406d9b7a07502d420ffcee4076)
(release `ebbfb0e986e832c42bafc0db436ea2b7dca7120e`) and the verified Legacy 0.9.2 source. Both histories and their contributor attribution are
retained. The project continues to target real Mesh emulation, legacy
resource barriers and screen-space indirect lighting on
older cards, not a bypass of hardware capability requirements.

- The experimental native renderer is a separate hardware route; it
  still requires the appropriate hardware. It is not a NoMesh fallback.
- No upstream automatic update or native renderer download is permitted.
- Use the correct complete shader pack and matching launcher/runtime
  BUILD-ID. Test in an independent directory with independent caches.
- Community reports and contributions: [Legacy issues](https://github.com/cgz12345/vodka-legacy/issues).
- [Existing verified Legacy releases](https://github.com/cgz12345/vodka-legacy/releases)
  and [upstream settings guide](https://git.gtahub.st/ClemEsBot1/vodka-continued/src/branch/main/docs/vodka-guide.md).
- See CHANGELOG.md for upstream history and prior Legacy changes.

GPL-3.0-or-later. Original VODKA by skuza and contributors; Continued by
ClemEsBot1 and contributors; Legacy compatibility by its community.
