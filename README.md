# comicDecode

An experimental project reverse-engineering *The Adventures of Captain Comic* (1988) — a classic DOS shareware platformer by Michael Denio. The goal is to decode the game's proprietary binary formats (sprites, audio, tilesets) and document how they work.

> **This project is mostly vibe-coded.** The decoder scripts, analysis tools, and blog-style write-ups were produced collaboratively with AI. The blog posts in `articles/` explain the reverse-engineering process and are part of the project's documentation. The blog posts are AI generates and are a mechanism for following along with the AI coding agent.

> **Source game files are not included.** The `comic/` directory contents (`.SHP`, `.EGA`, `.TT2`, `.PT`, `COMIC.EXE`) are original copyrighted game data and must be supplied from your own copy of Captain Comic. The game can be found on archive.org as well as many shareware sites.

---

## What's been decoded

### Sprites (`.SHP` files)

The game's 13 sprite files use a headerless EGA planar format — five bitplanes per 16×16 frame (blue, green, red, intensity, and a transparency mask). No standard image format, no metadata, just raw bit-packed pixel data.

**Decoder:** `decode_shp.py` — extracts every animation frame to scaled PNGs and sprite sheets.

| File | Frames | Description |
|------|--------|-------------|
| BALL.SHP | 4 | Beachball (rotating stripes) |
| BEE.SHP | 6 | Bee enemy |
| BIRD2.SHP | 6 | Bird enemy |
| BUG.SHP | 3 | Bug enemy |
| CUBE.SHP | 4 | Cube collectible |
| FB.SHP | 3 | Fireball |
| FROG.SHP | 3 | Frog enemy |
| GLOBE.SHP | 4 | Globe collectible |
| ROCK.SHP | 4 | Rock hazard |
| SAUCER.SHP | 4 | Flying saucer |
| STAR1.SHP | 4 | Star (type 1) |
| STAR2.SHP | 4 | Star (type 2) |
| STAR3.SHP | 3 | Star (type 3) |

### Audio (`COMIC.EXE`)

All music and sound effects are embedded inside the 34KB game executable. There are no external audio files. The sound engine uses the PC Speaker via the Programmable Interval Timer (PIT), driven by a custom INT 08h timer handler and an INT 03h sound API.

The executable is compressed with Turbo C EXEPACK (backward RLE). The 34KB file decompresses to ~100KB in memory — the sound data tables live in the decompressed image at addresses that don't exist in the raw file.

**Decoder:** `decode_sound.py` — decompresses the EXE, extracts all sound sequences, and generates WAV files + an interactive HTML player.

| Sound | Type | Notes | Duration | Description |
|-------|------|-------|----------|-------------|
| Main Theme | Music | 67 | 21.5s | Level theme with 6 entry points (not working) |
| Fanfare | Jingle | 9 | 2.6s | Stage transition |
| Item Jingle | Jingle | 7 | 1.8s | Item pickup |
| Achievement | Jingle | 5 | 1.3s | Victory phrase |
| Damage Sweep | SFX | 8 | 0.4s | Chromatic glissando |
| Death Sound | SFX | 3 | 0.3s | Descending bass tones |
| Powerup | SFX | 4 | 0.4s | D major arpeggio |
| Bass Phrase | SFX | 4 | 1.4s | Transition motif |
| Alert Beep | SFX | 1 | 1.2s | Sustained warning tone |
| Blip Low | SFX | 2 | 0.1s | Quick low chirp |
| Blip High | SFX | 2 | 0.1s | Quick high chirp |

### Not yet decoded

- `.EGA` — compressed tileset/UI graphics (likely RLE encoded)
- `.TT2` — tile map data
- `.PT` — palette and level data

---

## Requirements

- Python 3.6+
- [Pillow](https://pillow.readthedocs.io/) (for sprite decoding only)

```bash
pip install Pillow
```

The sound decoder has no external dependencies — just the Python standard library.

## Usage

### Sprites

```bash
# Single sprite
python decode_shp.py comic/BALL.SHP

# All sprites
python decode_shp.py --all comic decoded_sprites
```

Open `sprite_viewer.html` in a browser to see the decoded sprites.

### Audio

```bash
python decode_sound.py
```

Outputs 11 WAV files, a `manifest.json`, and an interactive `player.html` to `decoded_sounds/`.

---

## Project structure

```
comicDecode/
├── comic/                # Game files (not included — supply your own)
│   ├── COMIC.EXE         # Main executable (contains all audio)
│   ├── *.SHP             # Sprite files
│   ├── *.EGA             # Tileset/UI graphics
│   ├── *.TT2             # Tile map data
│   └── *.PT              # Palette/level data
├── decoded_sprites/      # Decoded sprite PNGs
├── decoded_sounds/       # Decoded audio WAVs + HTML player
├── articles/             # Blog-style write-ups (vibe-coded)
│   ├── decoding-captain-comic-sprites.md
│   └── extracting-captain-comic-audio.html
├── decode_shp.py         # Sprite decoder
├── decode_sound.py       # Sound decoder (incl. EXEPACK decompressor)
├── sprite_viewer.html    # Sprite gallery
└── README.md
```

## Articles

The `articles/` directory contains detailed write-ups documenting the reverse-engineering process:

- **Decoding Captain Comic Sprites** — Cracking the headerless EGA planar `.SHP` format, understanding bitplane graphics, and reconstructing pixel data from five interleaved monochrome layers.
- **Extracting Captain Comic Audio** — Finding the sound engine in raw x86 machine code, reverse-engineering the EXEPACK compression, and pulling 11 sounds out of a 34KB executable.

These are blog-style posts meant to explain the project's progress and findings. Like the rest of this project, they were produced experimentally with AI assistance.

## macOS Apple Silicon note

If Pillow fails with an architecture mismatch on Apple Silicon, force the native architecture:

```bash
arch -arm64 python3 decode_shp.py comic/BALL.SHP
```

---

*The Adventures of Captain Comic was created by Michael Denio and released as shareware in 1988. This project is an independent reverse-engineering effort for educational purposes.*
