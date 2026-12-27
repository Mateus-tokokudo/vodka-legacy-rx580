LMB Legacy 0.8.1 - DEVELOPMENT TEST ONLY
Extract into a new directory. Open larp-launcher.exe, select your own title
directory, and start with native/TAAU rendering, frame generation off.
Use a separate cache and do not mix executables or shaders with Vodka or older LMB.
Actual game and physical GPU compatibility have NOT been certified.
Uses Windows' own D3D12 runtime; optional vendor DLLs, SDL3 and Agility SDK
are not included. Keyboard/XInput fallback remains available; optional
upscaling/FG requiring vendor DLLs is outside this baseline test.
The pinned LMB source uses built-in shader translation and ships no external
HLSL replacements. A zero override count is expected; do not copy other
versions' shader replacements into this test.
No game content is packaged. Corresponding exact GPL source is provided
in the companion source ZIP. See BUILD.json and SHA256SUMS.txt.
