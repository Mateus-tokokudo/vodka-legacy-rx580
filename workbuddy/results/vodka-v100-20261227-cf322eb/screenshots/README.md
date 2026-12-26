# Screenshots

Per group (A / B / C), captured with the same scripted route after entering the world:

- `scene/<stage>.jpg` — the game's internal scene-plane capture (`LARP_CAPTURE`, 4 consecutive frames per trigger, first frame kept), 960x540, exact engine output.
- `desktop/<stage>-N.jpg` — desktop window grabs (PIL ImageGrab of the game window, 1707x960 -> resized 1280 wide).
- `compare/<stage>.jpg` — A | B | C side-by-side for quick visual judgement.

Stages: base (porch bench), up (look up), down (look down, stands up), turn1..turn4 (turning view in steps),
w1 (walk 1.6 s), w2 (walk 5 s toward the ICE PACK window / crates), back (turn back to the lot).

Coverage notes: the route reaches the porch bench, the exterior window sill (ICE PACK poster), doors,
the lot / boats / cars and turning-view bright areas. It does **not** reach an indoor bed view or rain-wet
ground; no "black ground" hole artifact was seen in any group's frames. See REPORT.md section 6.
