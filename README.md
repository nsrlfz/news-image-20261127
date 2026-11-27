# The World in One Day — 27 November 2026

A one-page world-news front page for Friday 27 November 2026, rendered as a
1024×1024 PNG. The page uses original flat vector-style illustrations and a
fixed editorial layout covering 30 stories across six regions.

## Render

```sh
python3 src/render_page.py
```

This requires Python 3 and Pillow, plus the DejaVu fonts installed at
`/usr/share/fonts/truetype/dejavu/`. The generator writes `entry.png` and exits
non-zero if any text overflows its assigned box or two text boxes come within
2px of each other. Output is deterministic.

`main.ts` is copy-only: it copies the already-rendered `entry.png` into
`MAKEFUN_OUTPUT_DIR` (default `/output`). It needs Node 22+ and no dependencies.
