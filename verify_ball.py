#!/usr/bin/env python3
"""Quick verification of BALL.SHP decode - check colors and layout."""
from PIL import Image

img = Image.open('decoded_sprites/BALL/BALL_frame0.png')
colors = set()
for y in range(0, img.height, 8):
    for x in range(0, img.width, 8):
        c = img.getpixel((x+4, y+4))
        if c[3] > 0:
            colors.add(c[:3])

ega_names = {
    (0x00,0x00,0x00):'Black', (0x00,0x00,0xAA):'Blue', (0x00,0xAA,0x00):'Green',
    (0x00,0xAA,0xAA):'Cyan', (0xAA,0x00,0x00):'Red', (0xAA,0x00,0xAA):'Magenta',
    (0xAA,0x55,0x00):'Brown', (0xAA,0xAA,0xAA):'LtGray', (0x55,0x55,0x55):'DkGray',
    (0x55,0x55,0xFF):'LtBlue', (0x55,0xFF,0x55):'LtGreen', (0x55,0xFF,0xFF):'LtCyan',
    (0xFF,0x55,0x55):'LtRed', (0xFF,0x55,0xFF):'LtMagenta', (0xFF,0xFF,0x55):'Yellow',
    (0xFF,0xFF,0xFF):'White'
}

print("BALL.SHP Frame 0 - Unique colors:")
for c in sorted(colors):
    name = ega_names.get(c, '???')
    print(f"  RGB{c} = {name}")

# Print color letter map for frame 0 (unscaled)
print("\nFrame 0 color layout (16x16):")
color_chars = {
    (0x55,0xFF,0x55): 'G',   # Light Green
    (0x55,0x55,0xFF): 'B',   # Light Blue
    (0xFF,0x55,0x55): 'R',   # Light Red
    (0xFF,0x55,0xFF): 'M',   # Light Magenta
    (0xFF,0xFF,0x55): 'Y',   # Yellow
    (0xFF,0xFF,0xFF): 'W',   # White
    (0x55,0xFF,0xFF): 'C',   # Light Cyan
}
for y in range(0, img.height, 8):
    row = ""
    for x in range(0, img.width, 8):
        c = img.getpixel((x+4, y+4))
        if c[3] == 0:
            row += "."
        else:
            row += color_chars.get(c[:3], "?")
    print(row)
