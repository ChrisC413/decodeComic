# Reverse Engineering Sprite Files From a 1988 DOS Game

## How I decoded Captain Comic's proprietary .SHP format — and what I learned about EGA graphics along the way

---

In 1988, Michael Denio released *The Adventures of Captain Comic* — one of the first side-scrolling platformers for IBM PC compatibles. It was shareware, distributed on floppy disks and BBS boards, and it pushed the limits of what EGA graphics could do on affordable hardware.

Nearly four decades later, I set out to port the game. Step one: figure out how the sprites are stored. There's no documentation. There's no source code. Just a folder full of cryptic binary files.

This is the story of how I cracked the `.SHP` format.

---

## The Files

Captain Comic's game directory is refreshingly simple. No nested folders, no manifests. Just flat files with uppercase DOS names:

```
BALL.SHP    BEE.SHP     BIRD2.SHP   BUG.SHP
CUBE.SHP    FB.SHP      FROG.SHP    GLOBE.SHP
ROCK.SHP    SAUCER.SHP  STAR1.SHP   STAR2.SHP   STAR3.SHP
SYS000.EGA  SYS001.EGA  ...
FOREST.TT2  FOREST0.PT  FOREST1.PT  FOREST2.PT
```

The `.SHP` files are clearly sprites — the names match enemies and items from the game. `BALL.SHP` is the beachball that bounces around the first level. `BEE.SHP`, `FROG.SHP`, `BIRD2.SHP` — enemies the player has to dodge or shoot.

But these aren't BMPs. They're not PCX files. They're not any standard image format. Running `file` on them returns nothing useful. Opening them in an image editor shows garbage. This is a custom binary format, purpose-built for a game that needed to run on a 286 with 640K of RAM.

## Starting Point: The Beachball

I chose `BALL.SHP` to crack first because beachballs are geometrically simple. I had a screenshot from the game showing the beachball in action — a small circle with colorful vertical stripes. Maybe four colors. No gradients. No anti-aliasing. This is EGA, after all.

The file is exactly **640 bytes**. That's a very clean number. Let's see what divides into it:

- 640 / 4 = 160 (four animation frames?)
- 160 / 5 = 32 (five bitplanes per frame?)
- 32 / 16 = 2 (two bytes per row of a 16-pixel-wide sprite?)

That chain of division isn't a coincidence. It's a data structure.

## Understanding EGA Planar Graphics

To decode these files, you have to think like a DOS programmer in 1988.

EGA (Enhanced Graphics Adapter) hardware didn't store pixels as colors. It stored them as **bitplanes** — parallel layers of single-bit data. Where a modern image might store each pixel as an RGB triplet, EGA stored four separate monochrome images that overlapped to create color.

Each plane contributed one bit to the final color index:

```
Plane 0 → Blue
Plane 1 → Green
Plane 2 → Red
Plane 3 → Intensity (bright/dark modifier)
```

A pixel that was `1` in the Blue plane and `1` in the Intensity plane (and `0` everywhere else) would be color index `1001` binary = **9** = Light Blue. A pixel that was `1` in all four planes would be `1111` = **15** = White.

This planar layout might seem bizarre today, but it mapped directly to the EGA hardware's memory architecture. The video card had four memory planes that you could address independently. Storing sprites this way meant you could blast an entire plane to VRAM with a single `REP MOVSW` instruction. No bit-shifting, no masking, no pixel-by-pixel work. It was *fast*.

## The Fifth Plane: The AND Mask

But wait — 160 bytes per frame means *five* planes, not four. What's the fifth one?

The fifth plane is the **AND mask** — a transparency layer. In EGA games, sprites were composited onto backgrounds using a two-step process:

1. **AND** the background with the mask (this punches a "hole" where the sprite goes — mask bits of `0` clear those background pixels, mask bits of `1` preserve them)
2. **OR** the sprite color data into the hole

So the mask plane stores:
- `1` where the pixel is transparent (background shows through)
- `0` where the sprite is opaque

Looking at the hex dump of `BALL.SHP`, the fifth plane at offset +128 is immediately recognizable: it's the inverse of a filled circle. The bits spell out a ring of ones around the edges (transparent corners of the 16×16 bounding box) with zeros in the middle (the solid ball).

## Cracking the Bit Order

One subtle detail that can derail the whole decode: **bit order within each byte**.

Each row of 16 pixels is stored as 2 bytes. But which bit is the leftmost pixel? In EGA, it's the **most significant bit**. So byte `0xF0` (binary `11110000`) means the left four pixels are "on" and the right four are "off."

Getting this wrong produces garbage that looks *almost* right — mirror-imaged sprites, shifted patterns — which is worse than total garbage because it makes you doubt your frame structure instead of your bit unpacking.

## Putting It All Together

The final decode algorithm for each frame:

```python
for each of 16 rows:
    read 2 bytes from each of 5 planes (Blue, Green, Red, Intensity, Mask)
    for each of 16 pixel columns:
        extract bit from MSB side
        if mask_bit == 1: pixel is transparent
        else:
            color = (intensity << 3) | (red << 2) | (green << 1) | blue
            look up RGB values from the EGA 16-color palette
```

The resulting beachball has four vertical color stripes — Light Green, Light Blue, Light Red, and Light Magenta — that rotate across the four animation frames. It's immediately recognizable as the sprite from the game.

## The Pillow Architecture Headache

With the format cracked, I wrote a Python decoder using Pillow (the PIL fork) for PNG output. It worked perfectly — until I tried to run it.

```
ImportError: dlopen(...PIL/_imaging.cpython-39-darwin.so...):
tried: '..._imaging.cpython-39-darwin.so'
(mach-o file, but is an incompatible architecture (have 'arm64', need 'x86_64'))
```

Welcome to the world of macOS on Apple Silicon.

Here's what's happening: macOS ships a universal Python binary that supports *both* x86_64 (Intel) and arm64 (Apple Silicon). When you create a virtual environment or install packages, the architecture that gets used depends on how the shell was launched. VS Code's integrated terminal, certain shell configurations, and Rosetta 2 translation can all conspire to create a situation where:

1. Your Python venv was created (or is being invoked) under x86_64 emulation
2. But Pillow's compiled C extensions were built for arm64 (or vice versa)

The binary thinks it's running on Intel. Pillow was compiled for ARM. They can't link.

The fix is blunt but effective:

```bash
arch -arm64 python3 decode_shp.py comic/BALL.SHP
```

The `arch` command forces the process to run as the specified architecture. On an M1/M2/M3 Mac, forcing `arm64` ensures Python runs natively and matches the Pillow binary.

This is one of those problems that doesn't exist on Linux, doesn't exist on native terminal sessions that are configured correctly, and absolutely *will* burn an hour of your life if you're working in an IDE with a Rosetta-translated shell.

## Decoding All 13 Sprites

With the architecture sorted, the decoder ran through all 13 `.SHP` files in under a second:

| Sprite | Frames | What it is |
|--------|--------|------------|
| BALL | 4 | Bouncing beachball with rotating stripes |
| BEE | 6 | Bee enemy with flapping wings |
| BIRD2 | 6 | Bird with flight animation |
| BUG | 3 | Creeping bug |
| CUBE | 4 | Spinning collectible cube |
| FB | 3 | Fireball projectile |
| FROG | 3 | Jumping frog |
| GLOBE | 4 | Rotating globe collectible |
| ROCK | 4 | Tumbling rock hazard |
| SAUCER | 4 | Flying saucer with lights |
| STAR1 | 4 | Twinkling star (variant 1) |
| STAR2 | 4 | Twinkling star (variant 2) |
| STAR3 | 3 | Twinkling star (variant 3) |

The file sizes are all clean multiples of 160 — no headers, no padding, no metadata. The format is pure data. A DOS programmer's format.

## What the Screenshot Artifact Was

In the original game screenshot I was working from, there was a visible blue glitch near the beachball. After decoding the sprite, it was clear this wasn't a problem with the sprite data itself — the AND mask and color planes are internally consistent.

The artifact was likely a rendering glitch in whatever emulator or capture tool produced the screenshot, or a quirk of the original game's compositing when the sprite overlapped certain background tiles. The decoded sprites render cleanly once you properly separate the mask from the color data.

## What's Next

The `.SHP` files are just the enemies and items — the smaller animated objects. The bigger challenge is the `.EGA` files (compressed tilesets and UI screens), the `.TT2` tile maps, and the `.PT` palette/level data. The EGA files appear to use some form of run-length encoding, which will need its own reverse engineering pass.

But that's for the next article. For now, 13 sprites are decoded, the format is documented, and a beachball from 1988 is bouncing again — this time as a transparent PNG.

---

*The decoder script and full format documentation are available in the project repository. The game itself, The Adventures of Captain Comic, was created by Michael Denio and released as shareware in 1988.*
