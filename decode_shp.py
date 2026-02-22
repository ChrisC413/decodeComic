#!/usr/bin/env python3
"""
Captain Comic .SHP sprite file decoder.

Format (reverse-engineered from BALL.SHP and other sprite files):
- No header
- 16×16 pixel sprites stored in EGA planar format
- Each animation frame = 160 bytes:
    - 5 planes × 32 bytes per plane (16 rows × 2 bytes/row)
    - Plane 0: Blue
    - Plane 1: Green  
    - Plane 2: Red
    - Plane 3: Intensity
    - Plane 4: AND mask (1 = transparent/background, 0 = sprite pixel)
- Number of frames = file_size / 160
- Within each plane, data is stored row-by-row, 2 bytes per row (big-endian bit order)
- MSB = leftmost pixel within each byte

EGA 16-color default palette (IRGB):
  0: #000000  Black           8: #555555  Dark Gray
  1: #0000AA  Blue            9: #5555FF  Light Blue
  2: #00AA00  Green          10: #55FF55  Light Green
  3: #00AAAA  Cyan           11: #55FFFF  Light Cyan
  4: #AA0000  Red            12: #FF5555  Light Red
  5: #AA00AA  Magenta        13: #FF55FF  Light Magenta
  6: #AA5500  Brown          14: #FFFF55  Yellow
  7: #AAAAAA  Light Gray     15: #FFFFFF  White
"""

import os
import sys
import struct
from PIL import Image

# Standard EGA 16-color palette (RGBI)
EGA_PALETTE = [
    (0x00, 0x00, 0x00),  # 0: Black
    (0x00, 0x00, 0xAA),  # 1: Blue
    (0x00, 0xAA, 0x00),  # 2: Green
    (0x00, 0xAA, 0xAA),  # 3: Cyan
    (0xAA, 0x00, 0x00),  # 4: Red
    (0xAA, 0x00, 0xAA),  # 5: Magenta
    (0xAA, 0x55, 0x00),  # 6: Brown
    (0xAA, 0xAA, 0xAA),  # 7: Light Gray
    (0x55, 0x55, 0x55),  # 8: Dark Gray
    (0x55, 0x55, 0xFF),  # 9: Light Blue
    (0x55, 0xFF, 0x55),  # 10: Light Green
    (0x55, 0xFF, 0xFF),  # 11: Light Cyan
    (0xFF, 0x55, 0x55),  # 12: Light Red
    (0xFF, 0x55, 0xFF),  # 13: Light Magenta
    (0xFF, 0xFF, 0x55),  # 14: Yellow
    (0xFF, 0xFF, 0xFF),  # 15: White
]

SPRITE_WIDTH = 16
SPRITE_HEIGHT = 16
BYTES_PER_ROW = 2  # 16 pixels / 8 bits per byte
PLANE_SIZE = BYTES_PER_ROW * SPRITE_HEIGHT  # 32 bytes
NUM_PLANES = 4  # Color planes (BGRI)
FRAME_SIZE = (NUM_PLANES + 1) * PLANE_SIZE  # 160 bytes (4 color + 1 mask)


def decode_plane(data, plane_offset):
    """Decode a single bitplane into a 16x16 array of 0/1 values."""
    rows = []
    for y in range(SPRITE_HEIGHT):
        offset = plane_offset + y * BYTES_PER_ROW
        # Read 2 bytes per row (big-endian bit order: MSB = leftmost pixel)
        byte0 = data[offset]
        byte1 = data[offset + 1]
        word = (byte0 << 8) | byte1
        row = []
        for x in range(SPRITE_WIDTH):
            bit = (word >> (15 - x)) & 1
            row.append(bit)
        rows.append(row)
    return rows


def decode_frame(data, frame_offset):
    """Decode a single sprite frame into RGBA pixel data."""
    # Decode all 4 color planes and the mask plane
    planes = []
    for p in range(NUM_PLANES):
        plane_off = frame_offset + p * PLANE_SIZE
        planes.append(decode_plane(data, plane_off))

    mask_plane = decode_plane(data, frame_offset + NUM_PLANES * PLANE_SIZE)

    # Combine planes into color indices
    pixels = []
    for y in range(SPRITE_HEIGHT):
        row = []
        for x in range(SPRITE_WIDTH):
            if mask_plane[y][x] == 1:
                # Mask bit 1 = transparent (background shows through)
                row.append((0, 0, 0, 0))  # Fully transparent
            else:
                # Combine 4 planes into a 4-bit color index (IRGB)
                color_index = (
                    (planes[3][y][x] << 3) |  # Intensity (bit 3)
                    (planes[2][y][x] << 2) |  # Red (bit 2)
                    (planes[1][y][x] << 1) |  # Green (bit 1)
                    (planes[0][y][x] << 0)    # Blue (bit 0)
                )
                r, g, b = EGA_PALETTE[color_index]
                row.append((r, g, b, 255))  # Fully opaque
        pixels.append(row)

    return pixels


def decode_shp(filepath):
    """Decode a .SHP file and return list of RGBA frame images."""
    with open(filepath, 'rb') as f:
        data = f.read()

    file_size = len(data)
    if file_size % FRAME_SIZE != 0:
        print(f"Warning: File size {file_size} is not a multiple of frame size {FRAME_SIZE}")

    num_frames = file_size // FRAME_SIZE
    print(f"File: {os.path.basename(filepath)}")
    print(f"Size: {file_size} bytes")
    print(f"Frames: {num_frames}")

    frames = []
    for i in range(num_frames):
        frame_offset = i * FRAME_SIZE
        pixels = decode_frame(data, frame_offset)
        frames.append(pixels)

    return frames


def frames_to_images(frames):
    """Convert frame pixel data to PIL Images."""
    images = []
    for pixels in frames:
        img = Image.new('RGBA', (SPRITE_WIDTH, SPRITE_HEIGHT))
        for y in range(SPRITE_HEIGHT):
            for x in range(SPRITE_WIDTH):
                img.putpixel((x, y), pixels[y][x])
        images.append(img)
    return images


def save_sprite_sheet(images, output_path, scale=8):
    """Save all frames as a horizontal sprite sheet, scaled up for visibility."""
    num_frames = len(images)
    sheet_width = SPRITE_WIDTH * num_frames * scale
    sheet_height = SPRITE_HEIGHT * scale

    sheet = Image.new('RGBA', (sheet_width, sheet_height), (0, 0, 0, 0))
    for i, img in enumerate(images):
        scaled = img.resize((SPRITE_WIDTH * scale, SPRITE_HEIGHT * scale), Image.NEAREST)
        sheet.paste(scaled, (i * SPRITE_WIDTH * scale, 0))

    sheet.save(output_path)
    print(f"Sprite sheet saved: {output_path} ({num_frames} frames, {scale}x scale)")


def save_individual_frames(images, output_dir, basename, scale=8):
    """Save each frame as an individual PNG, scaled up for visibility."""
    os.makedirs(output_dir, exist_ok=True)
    for i, img in enumerate(images):
        scaled = img.resize((SPRITE_WIDTH * scale, SPRITE_HEIGHT * scale), Image.NEAREST)
        path = os.path.join(output_dir, f"{basename}_frame{i}.png")
        scaled.save(path)
        print(f"  Frame {i}: {path}")


def print_ascii_frame(pixels, frame_num):
    """Print an ASCII representation of a frame for quick debugging."""
    # Map color indices to single characters
    char_map = " .:-=+*#%@"
    print(f"\n--- Frame {frame_num} ---")
    for y in range(SPRITE_HEIGHT):
        line = ""
        for x in range(SPRITE_WIDTH):
            r, g, b, a = pixels[y][x]
            if a == 0:
                line += "  "  # transparent
            else:
                # Use brightness to pick a character
                brightness = (r + g + b) / (3 * 255.0)
                idx = min(int(brightness * (len(char_map) - 1)), len(char_map) - 1)
                ch = char_map[idx]
                line += ch + ch
        print(line)


def main():
    if len(sys.argv) < 2:
        print("Usage: python decode_shp.py <file.SHP> [output_dir]")
        print("       python decode_shp.py --all <comic_dir> [output_dir]")
        sys.exit(1)

    if sys.argv[1] == '--all':
        # Decode all SHP files in a directory
        comic_dir = sys.argv[2] if len(sys.argv) > 2 else 'comic'
        output_dir = sys.argv[3] if len(sys.argv) > 3 else 'decoded_sprites'
        os.makedirs(output_dir, exist_ok=True)

        shp_files = sorted([f for f in os.listdir(comic_dir) if f.upper().endswith('.SHP')])
        print(f"Found {len(shp_files)} SHP files in {comic_dir}/\n")

        for shp_file in shp_files:
            filepath = os.path.join(comic_dir, shp_file)
            basename = os.path.splitext(shp_file)[0]
            frames = decode_shp(filepath)
            images = frames_to_images(frames)

            # Save sprite sheet
            sheet_path = os.path.join(output_dir, f"{basename}_sheet.png")
            save_sprite_sheet(images, sheet_path)

            # Save individual frames
            save_individual_frames(images, os.path.join(output_dir, basename), basename)
            print()
    else:
        # Decode a single SHP file
        filepath = sys.argv[1]
        output_dir = sys.argv[2] if len(sys.argv) > 2 else 'decoded_sprites'
        os.makedirs(output_dir, exist_ok=True)

        basename = os.path.splitext(os.path.basename(filepath))[0]
        frames = decode_shp(filepath)

        # Print ASCII preview
        for i, pixels in enumerate(frames):
            print_ascii_frame(pixels, i)

        # Save images
        images = frames_to_images(frames)
        sheet_path = os.path.join(output_dir, f"{basename}_sheet.png")
        save_sprite_sheet(images, sheet_path)
        save_individual_frames(images, os.path.join(output_dir, basename), basename)


if __name__ == '__main__':
    main()
