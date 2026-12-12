# Inside a GlyphLoop film

`assets/contact.gly` is the rendered artwork, not a video container. The player reads it from Windows resource 101. Nothing is downloaded or decoded by a media player.

## GLY1 byte layout

All numbers are unsigned and little-endian. There is no padding. Dimensions and playback rate are fixed in the player: 320 columns × 120 rows of 6 × 9 pixels, at 30 frames per second.

| Offset | Type | Meaning |
| ---: | --- | --- |
| 0 | 4 bytes | ASCII `GLY1` |
| 4 | `u32` | Number of tiles, from 1 to 65,535 |
| 8 | `u32` | Frame count, 300 in this version |
| 12 | `tile_count × 216` bytes | Tile atlas: 54 top-down BGRA pixels per tile, alpha 255 |
| after atlas | `frame_count` records | One keyframe, then changes relative to the preceding frame |

A frame begins with a `u32` count followed by that many `(u16 cell, u16 tile)` pairs. Cell numbers increase strictly within the frame. Both indices start at zero. A cell maps to pixel coordinates `x = (cell % 320) × 6`, `y = (cell // 320) × 9`.

The first record paints all 38,400 cells. Subsequent records leave unlisted cells untouched. A change back to an empty cell is an explicit reference to the black tile. At the end, restart from frame zero rather than carrying the final state forward. Reject out-of-range indices, incomplete records, repeated cells and trailing bytes.

## Why it works for this shot

The center turns while most of the canvas stays black. *Contact* uses 1,208 distinct tiles. After the keyframe the average frame changes about 732 cells, or 1.9% of the grid. The complete film occupies 1,291,448 bytes. The player updates those cells in memory, then presents the full image with GDI. At native resolution it also shifts the composition vertically by a few scanlines over time; that motion is not stored in the file.

## Authoring

The checked-in film is sufficient to build the saver. [`tools/render.py`](../tools/render.py) documents the separate, shot-specific process that made it. The original source and audio are not in this repository. For an equivalent local shot, use Windows with Consolas Bold, FFmpeg on `PATH`, Python 3.13, NumPy and Pillow:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy pillow
.\.venv\Scripts\python.exe tools\render.py .\shot.mp4 .\experiment.gly
```

Use a 300-frame MP4 at 30 fps. This is not a general video converter: it averages the stationary sides, finds the closing rotation in the middle and assigns different color ramps to the hands and the center. A new scene needs new masks and loop timing. The tool refuses to overwrite an existing output. Keep experiments separate from `assets/contact.gly`; the tests pin the exact artwork that ships.
