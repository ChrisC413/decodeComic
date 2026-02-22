# Captain Comic .SHP Sprite Decoder

A Python tool for decoding the proprietary `.SHP` sprite files from the 1988 DOS game *The Adventures of Captain Comic* by Michael Denio.

## Requirements

- Python 3.6+
- [Pillow](https://pillow.readthedocs.io/) (PIL fork)

```bash
pip install Pillow
```

## Usage

### Decode a single sprite

```bash
python decode_shp.py comic/BALL.SHP
```

This will:
- Print an ASCII preview of each animation frame to the terminal
- Save 8× scaled PNGs to `decoded_sprites/`

### Decode all sprites

```bash
python decode_shp.py --all comic decoded_sprites
```

Decodes every `.SHP` file in the `comic/` directory and writes output to `decoded_sprites/`.

### View results

Open `sprite_viewer.html` in a browser (or serve it locally) to see all decoded sprites in a visual gallery:

```bash
python -m http.server 8765
# then open http://localhost:8765/sprite_viewer.html
```

## Output

For each `.SHP` file the decoder produces:

| Output | Description |
|--------|-------------|
| `BALL_sheet.png` | Horizontal sprite sheet with all frames side-by-side |
| `BALL/BALL_frame0.png` | Individual frame PNGs |

All images are exported at 8× scale (128×128 px) using nearest-neighbor interpolation to preserve sharp pixel art.

## .SHP File Format

The format has **no header**. The entire file is raw sprite data.

### Frame layout (160 bytes per frame)

Each 16×16 sprite frame is stored as **5 sequential bitplanes**, 32 bytes each:

| Offset | Plane | Purpose |
|--------|-------|---------|
| +0 | Plane 0 | Blue channel |
| +32 | Plane 1 | Green channel |
| +64 | Plane 2 | Red channel |
| +96 | Plane 3 | Intensity channel |
| +128 | Plane 4 | AND mask (transparency) |

**Number of frames** = `file_size / 160`

### Bitplane encoding

Each plane stores 16 rows of 2 bytes (big-endian bit order):

```
Byte 0: pixels 0–7    (MSB = pixel 0, LSB = pixel 7)
Byte 1: pixels 8–15   (MSB = pixel 8, LSB = pixel 15)
```

### Color reconstruction

For each pixel, the 4 color planes combine into a 4-bit EGA color index:

```
color_index = (Intensity << 3) | (Red << 2) | (Green << 1) | Blue
```

This indexes into the standard EGA 16-color palette:

| Index | Color | Hex |
|-------|-------|-----|
| 0 | Black | `#000000` |
| 1 | Blue | `#0000AA` |
| 2 | Green | `#00AA00` |
| 3 | Cyan | `#00AAAA` |
| 4 | Red | `#AA0000` |
| 5 | Magenta | `#AA00AA` |
| 6 | Brown | `#AA5500` |
| 7 | Light Gray | `#AAAAAA` |
| 8 | Dark Gray | `#555555` |
| 9 | Light Blue | `#5555FF` |
| 10 | Light Green | `#55FF55` |
| 11 | Light Cyan | `#55FFFF` |
| 12 | Light Red | `#FF5555` |
| 13 | Light Magenta | `#FF55FF` |
| 14 | Yellow | `#FFFF55` |
| 15 | White | `#FFFFFF` |

### AND mask (transparency)

The 5th plane is a bitmask for compositing:

- `1` = transparent (background shows through)
- `0` = opaque sprite pixel

## Sprite inventory

| File | Frames | Size | Description |
|------|--------|------|-------------|
| BALL.SHP | 4 | 640 B | Beachball (rotating stripes) |
| BEE.SHP | 6 | 960 B | Bee enemy |
| BIRD2.SHP | 6 | 960 B | Bird enemy |
| BUG.SHP | 3 | 480 B | Bug enemy |
| CUBE.SHP | 4 | 640 B | Cube collectible |
| FB.SHP | 3 | 480 B | Fireball |
| FROG.SHP | 3 | 480 B | Frog enemy |
| GLOBE.SHP | 4 | 640 B | Globe collectible |
| ROCK.SHP | 4 | 640 B | Rock hazard |
| SAUCER.SHP | 4 | 640 B | Flying saucer |
| STAR1.SHP | 4 | 640 B | Star (type 1) |
| STAR2.SHP | 4 | 640 B | Star (type 2) |
| STAR3.SHP | 3 | 480 B | Star (type 3) |

## Project structure

```
comicDecode/
├── comic/              # Original game files
│   ├── *.SHP           # Sprite files (decoded by this tool)
│   ├── *.EGA           # EGA graphics (tileset/UI — not yet decoded)
│   ├── *.TT2           # Tile map data
│   └── *.PT            # Level/palette data
├── decoded_sprites/    # Output directory
├── decode_shp.py       # The decoder script
├── sprite_viewer.html  # HTML gallery viewer
└── README.md           # This file
```

## macOS Apple Silicon note

If you're running macOS on Apple Silicon with a system Python that defaults to x86_64 emulation, Pillow's compiled C extensions may fail with an architecture mismatch error. Force the correct architecture:

```bash
arch -arm64 python3 decode_shp.py comic/BALL.SHP
```

Or create a native ARM virtual environment to avoid the issue entirely.
