# Screenshots — vodka 1.1.3 Continued dev (B, BUILD-ID 12d7104e45eb-20261228114439) vs official v0.9.2-a (A, 65a06186a950-20261225110622)

All game frames are **1920x1080 raw PNG captures** taken by `LARP_CAPTURE` (`LARP_CAPTURE_FULLRES=1`, 4 frames per stage trigger, frame pacing paused per capture).
Each run produced 92 raw PNG per group (23 stages x 4 frames). To keep the repository small, only the first frame of each stage is published:
- `orig/*.png` = **unmodified raw PNG originals** (bit-exact copies) for the fixed-view stages t0, t20, t40, t60 and for `sill`/`street`.
- `jpg/*.jpg` = 1920x1080 JPG q92 transcodes of the first frame of the remaining stages (pre1, up, down, stand, turn1..turn8, door, w1..w3, phone_scene).
- `phone.jpg`, `phone_after.jpg` = game-window grabs (1707x960) of the in-game phone UI after DpadUp: `phone.jpg` = home screen (2:51 pm, 73 F, 提醒事项 7条通知 + app grid); `phone_after.jpg` = notification list after BACKSPACE (乔伊/唐尼/布莱恩/突发新闻/@THE_DONDIDDLER).
- `sheet1.jpg`, `sheet2.jpg` = contact sheets (all 4 frames of every stage, 560x315 thumbnails).
- `../compare/AB-t20.jpg`, `AB-t40.jpg`, `AB-t60.jpg` = A (left) | B (right) same-stage side-by-side (rendered from the raw PNG at 960x540 per side).

Route (identical for A and B, `cap113.py`; 23 stages):
`pre1` (spawn establishing shot) -> `t0`, `t20`, `t40`, `t60` (0/20/40/60 s after the fixed start, **no input, GI never reset**, saved via capture trigger) -> `up` (I look up) -> `down` (K look down) -> `stand` (W) -> `turn1..turn8` (8 x 45 deg right = 360 deg) -> `door` (W 1.2 s toward the door/window bay) -> `sill` (left 45 deg toward the storefront window sill) -> `street` (180 deg back to the parking lot) -> `w1`, `w2`, `w3` (walk into the lot, turn around) -> `phone_scene` (DpadUp phone UI) -> `phone_after`.

**Coverage caveat (read before judging):** the authorized save copy spawns the player **on the porch bench outside Jason's house / storefront on the Key Lenta street**. The interior (bedroom / bed / interior window sill / night or interior wet reflections) was **NOT reached** — see `REPORT.md` section 8 (Uncovered). The fixed view here is the **porch bench looking at the street**, not the bedroom. These frames must not be presented as bedroom evidence.

### A (official v0.9.2-a) — `screenshots/A/`

| stage | source file (caps) | published path | format |
|---|---|---|---|
| pre1 | 01-pre1-1.png | jpg/01-pre1-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| t0 | 05-t0-1.png | orig/05-t0-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| t20 | 09-t20-1.png | orig/09-t20-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| t40 | 13-t40-1.png | orig/13-t40-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| t60 | 17-t60-1.png | orig/17-t60-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| up | 21-up-1.png | jpg/21-up-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| down | 25-down-1.png | jpg/25-down-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| stand | 29-stand-1.png | jpg/29-stand-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn1 | 33-turn1-1.png | jpg/33-turn1-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn2 | 37-turn2-1.png | jpg/37-turn2-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn3 | 41-turn3-1.png | jpg/41-turn3-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn4 | 45-turn4-1.png | jpg/45-turn4-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn5 | 49-turn5-1.png | jpg/49-turn5-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn6 | 53-turn6-1.png | jpg/53-turn6-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn7 | 57-turn7-1.png | jpg/57-turn7-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn8 | 61-turn8-1.png | jpg/61-turn8-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| door | 65-door-1.png | jpg/65-door-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| sill | 69-sill-1.png | orig/69-sill-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| street | 73-street-1.png | orig/73-street-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| w1 | 77-w1-1.png | jpg/77-w1-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| w2 | 81-w2-1.png | jpg/81-w2-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| w3 | 85-w3-1.png | jpg/85-w3-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| phone_scene | 89-phone_scene-1.png | jpg/89-phone_scene-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |

### B (Continued 1.1.3 dev default lighting) — `screenshots/B/`

| stage | source file (caps) | published path | format |
|---|---|---|---|
| pre1 | 01-pre1-1.png | jpg/01-pre1-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| t0 | 05-t0-1.png | orig/05-t0-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| t20 | 09-t20-1.png | orig/09-t20-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| t40 | 13-t40-1.png | orig/13-t40-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| t60 | 17-t60-1.png | orig/17-t60-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| up | 21-up-1.png | jpg/21-up-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| down | 25-down-1.png | jpg/25-down-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| stand | 29-stand-1.png | jpg/29-stand-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn1 | 33-turn1-1.png | jpg/33-turn1-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn2 | 37-turn2-1.png | jpg/37-turn2-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn3 | 41-turn3-1.png | jpg/41-turn3-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn4 | 45-turn4-1.png | jpg/45-turn4-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn5 | 49-turn5-1.png | jpg/49-turn5-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn6 | 53-turn6-1.png | jpg/53-turn6-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn7 | 57-turn7-1.png | jpg/57-turn7-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| turn8 | 61-turn8-1.png | jpg/61-turn8-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| door | 65-door-1.png | jpg/65-door-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| sill | 69-sill-1.png | orig/69-sill-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| street | 73-street-1.png | orig/73-street-1.png | PNG 1920x1080 raw capture (LARP_CAPTURE_FULLRES=1), bit-exact copy |
| w1 | 77-w1-1.png | jpg/77-w1-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| w2 | 81-w2-1.png | jpg/81-w2-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| w3 | 85-w3-1.png | jpg/85-w3-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |
| phone_scene | 89-phone_scene-1.png | jpg/89-phone_scene-1.jpg | JPG q92 (4:2:0) 1920x1080 transcode of first frame |

### #18 probe-limit arms (B + LARP_AMBIENT=0.25; LARP_AMBIENT_FLOOR=0.01) — `screenshots/B/s18a/`, `screenshots/B/s18b/`

- `s18a/` = `LARP_AMBIENT_PROBE_LIMIT` unset; `s18b/` = `LARP_AMBIENT_PROBE_LIMIT=preserve` (all other env identical).
- Each: `orig/*.png` = raw PNG originals for `w3` and `street` (near-identical framing across the two arms, best same-view pairs), `jpg/*.jpg` = q92 first frames of all other stages, `sheet1.jpg`/`sheet2.jpg`, `phone.jpg`.
- `../compare/s18-w3.jpg`, `s18-street.jpg`, `s18-w2.jpg` = s18a (left) | s18b (right).
