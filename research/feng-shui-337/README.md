# Issue #337: Feng Shui / Tenebrae Lux third null handle release

Source: [issue #337](https://github.com/cgz12345/vodka-legacy/issues/337),
attached launcher.log, SHA-256 19c1aa135c0756390e1337371ae168d6911c9d9289fd18ff884ff33c9c111cc9.
Existing reports #210 (RX 580 and Old Wolf) and #221 (stock Vodka RTX
2060) identify the same interpreter instruction but earlier field 0x2c.
Do not conflate this access violation with #34's separate 0x80000003
Prestream assertion. The #337 GTX 1060 log identifies official 092a
build 65a06186a950 and records script guard first and second skips once,
then exact interpreter access violation reading 0x6c at 0x3de5030,
script 0x6c653e50 offset 0xb34f9. The logged 160 bytes before/at load
contain both original 50-byte release blocks in sequence, and the
third matching prefix (local 0x4d, field 0xf1). The report does NOT include
the entire third block. The log also declares mods loaded; storage
backlog and VRAM pressure are context, not established causes.

Extend upstream's verified release recovery only for this additional
field, script place, BOTH full preceding blocks and a matching complete
third release block in actual live title code. Retain title image hash,
interpreter bytes, register/stack/address/thread and branch verification,
repeat cap and opt-out. If the unknown remainder differs, refuse and let
normal diagnostics run. No general access violation suppression, no
invented handle value, no patch to the mission or save. Guard only takes
the existing zero-handle branch after the checked stack pop. The new
counter records whether the third recovery ever happened. Native unit
test verifies exact transition and refuses modifications of every byte
in all three blocks plus wrong place/field; original guard tests retained.
No claim that the mission works, or that the cause of missing script data
has been fixed, until real checkpoint evidence exists. No release.
