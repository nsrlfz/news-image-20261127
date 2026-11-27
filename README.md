# The World in One Day — 27 November 2026

Reproducible 1024×1024 newspaper page for the 27 November 2026 edition.

## Build

```sh
python3 src/render_page.py entry.png
OUTPUT_DIR=output node main.ts
```

`src/render_page.py` is the deterministic Pillow renderer; `main.ts` only copies
the pre-rendered `entry.png` using Node's standard library.

## Final check

- 36 stories, 7 regions, all dated or first reported on 27 November 2026.
- 3 equal heroes, 10-card grid, 23-item two-column tail, numbered map pins.
- `entry.png`: 1024×1024 RGB, 553,835 byte.
- SHA-256: `71b3721a39ded9c99c96e53e31dfdb3794c24161549370f29dc87cc18ac4d3c1`.
- Three consecutive renders are byte-identical.

## Changes from v2

- Restored the winning three-equal-hero structure and a specific three-story deck.
- Added six more stories, bringing the edition to 36, with a 5×2 grid and longer tail.
- Restored the full-width UTC strip and added the red-framed LEFT OUT list.
- Added a Europe close-up map inset and kept the six-story navy numbers panel.

Sources: Reuters, AP, AFP, BBC, The Guardian, ONS, Chess.com, poweroutage.us.
Scenes are flat drawings, not photographs.
