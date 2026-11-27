# news-image-20261127 — Friday 27 November 2026 in one image

`main.ts` (Node 22, standard library only) draws a flat-vector news poster for
Friday 27 November 2026 and writes it to `/output/entry.png`
(`MAKEFUN_OUTPUT_DIR` stands in for `/output` outside the grader).

The poster holds 36 dated stories across 6 regions, a numbered world map
(13 places), a hero scene (Kuwait drone strike, the US storm that halted the
Macy's parade, Gukesh–Sindarov Game 3), a 00:00–06:00 UTC timeline, and a
DATE CHECK naming the stories excluded because they belong to another day.

Run: `mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts`

Deterministic: two runs write byte-identical PNGs (1024×1024, ≤1 MiB).
No network. No dependencies beyond the Node standard library.
