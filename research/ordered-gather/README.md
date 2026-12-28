# Ordered FinalGather evidence

Run `python research/ordered-gather/ordered.py <record-toggle-directory>` locally on a dedicated probe-lineage capture. Only numeric metadata and counts are printed. Keep raw captures local. Run `python research/ordered-gather/test_ordered.py -v` for synthetic entry-point tests.

The original single-writer audit deliberately returns unverified for two gather bindings. This companion checks a different claim: the recorded lists have consecutive 2dc3, 940c and 34fb positions and the two intervening handoffs preserve every unpadded byte. The first and second change counts compare each gather's own input and output. They do not imply unique ownership, actual writes of unchanged bytes, absence of aliasing or correct lighting. A missing temporal execution cannot generate a comparison. Consult the original frame index separately.

Channels: primary specular +12 to +11 (26), raw diffuse +14 to +15 (42), metadata +11 to +6 (62). The indices are the title table offsets on the specific reviewed V100 path. Other layouts fail closed. Do not infer a diffuse packing scheme from format 42.

Local d2d3e7 capture replay: 2803–2810 yielded eight complete triplets, 3582 and 3584–3588 six, and 4098–4100 three. 3581 lacked the three executions. Frame 3583 and 4101–4105 are incomplete. In total 51 continuous channel comparisons and 18 unverified. This checks the evidence behind [the existing source review](../continued-112/gather-primary.md), not a new build's image quality.
