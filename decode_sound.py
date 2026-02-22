#!/usr/bin/env python3
"""
Captain Comic I - Complete Sound Decoder
=========================================
Extracts ALL sound effects and music from COMIC.EXE.

The executable uses Turbo C EXEPACK compression. We decompress the image,
then locate all sound data tables referenced by the game's INT 3 sound API.

Sound format: (PIT_divisor:u16_LE, duration_ticks:u16_LE) pairs, terminated by 0x0000.
PIT base frequency: 1,193,182 Hz. Timer tick rate: ~18.2 Hz (54.9ms per tick).
Hardware: PC Speaker via Programmable Interval Timer (PIT) channel 2.

Author: Reverse engineered from COMIC.EXE (Captain Comic I - Planet of Death,
        Version SH1.0, Copyright 1990 by Michael A. Denio)
"""

import struct
import wave
import math
import os
import json

# ============ Configuration ============

EXE_PATH = "comic/COMIC.EXE"
OUTPUT_DIR = "decoded_sounds"
PIT_BASE = 1193182
SAMPLE_RATE = 44100
TICK_RATE = 18.2065  # Standard DOS timer: 1193182 / 65536
TICK_DURATION = 1.0 / TICK_RATE  # ~54.9 ms
AMPLITUDE = 0.5

# ============ EXEPACK Decompressor ============

def decompress_exe(data):
    """
    Decompress Turbo C EXEPACK compressed executable image.
    Reads backward from end of code image; writes backward into destination buffer.
    Format per block: flag_byte, count_word(LE), then:
      if (flag & 0xFE) == 0xB0: RLE fill (1 fill byte, repeat count times)
      else: literal copy (count raw bytes)
    """
    header_size = struct.unpack_from('<H', data, 8)[0] * 16
    e_cs = struct.unpack_from('<H', data, 0x16)[0]
    startup_file = header_size + e_cs * 16
    val_0C = struct.unpack_from('<H', data, startup_file + 0x0C)[0]
    
    dest_size = val_0C * 16
    dest = bytearray(dest_size)
    
    si = startup_file - 1
    di = dest_size - 1
    
    while si >= header_size + 2 and di >= 0:
        flag = data[si]; si -= 1
        si -= 1
        if si < header_size: break
        count = data[si] | (data[si + 1] << 8)
        si -= 2; si += 1
        
        if (flag & 0xFE) == 0xB0:
            if si < header_size: break
            fill = data[si]; si -= 1
            for _ in range(count):
                if di < 0: break
                dest[di] = fill; di -= 1
        else:
            for _ in range(count):
                if si < header_size or di < 0: break
                dest[di] = data[si]; si -= 1; di -= 1
    
    return bytes(dest)


# ============ Sound Data Extraction ============

def note_name(div):
    """Convert PIT divisor to musical note name."""
    if div == 0: return "REST"
    freq = PIT_BASE / div
    if freq < 20: return f"{freq:.1f}Hz"
    midi = 69 + 12 * math.log2(freq / 440.0)
    names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    r = round(midi)
    return f"{names[r%12]}{r//12-1}"


def extract_sequence(buf, offset):
    """Extract a sound sequence from buffer. Returns list of (divisor, duration) or None."""
    notes = []
    pos = offset
    while pos + 3 < len(buf):
        div = struct.unpack_from('<H', buf, pos)[0]
        dur = struct.unpack_from('<H', buf, pos + 2)[0]
        if div == 0:
            return notes if notes else None
        freq = PIT_BASE / div
        if not (30 <= freq <= 10000 and 1 <= dur <= 300):
            return None
        notes.append((div, dur))
        pos += 4
        if len(notes) > 300: return None
    return None


# ============ WAV Generation ============

def generate_square_wave(notes, filepath):
    """Generate PC Speaker square wave WAV from (divisor, duration) pairs."""
    samples = []
    for div, dur in notes:
        freq = PIT_BASE / div
        num_samples = max(int(dur * TICK_DURATION * SAMPLE_RATE), int(0.02 * SAMPLE_RATE))
        for i in range(num_samples):
            t = i / SAMPLE_RATE
            val = math.sin(2 * math.pi * freq * t)
            sample = int(AMPLITUDE * 32767) if val >= 0 else int(-AMPLITUDE * 32767)
            samples.append(sample)
    
    with wave.open(filepath, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(struct.pack(f'<{len(samples)}h', *samples))
    return len(samples) / SAMPLE_RATE


# ============ Known Sound Catalog ============

# Confirmed sound data locations in the decompressed image,
# identified by cross-referencing INT 3 call sites with decompressed data.
# The game code calls INT 3 (AL=1, BX=offset, DS=data_segment) to play sounds.
# DS base: decompressed_offset + 0xAB25 = DS:offset

SOUND_TABLE = [
    # (decomp_offset, label, category, description)
    (0x027C4, "main_theme",    "music",  "Main theme melody (67 notes, loops in-game)"),
    (0x0FAE1, "damage_sweep",  "sfx",    "Descending chromatic sweep (8-note glissando)"),
    (0x0FB05, "fanfare",       "jingle", "Musical fanfare phrase (B3-G4 range)"),
    (0x0FB3F, "item_jingle",   "jingle", "Item pickup jingle (C4-A4 ascending)"),
    (0x0FB5F, "bass_phrase",   "sfx",    "Bass transition phrase (C3-D#3)"),
    (0x0FB7F, "alert_beep",    "sfx",    "Single alert tone (A#3)"),
    (0x0FBAE, "blip_low",      "sfx",    "Quick low blip (D3-D#3)"),
    (0x0FBBA, "blip_high",     "sfx",    "Quick high blip (D5-D6)"),
    (0x0FBD1, "death_sound",   "sfx",    "Death/hit descending tones (G2-E2-D2)"),
    (0x0FBE1, "powerup",       "sfx",    "D major arpeggio (D4-F#4-A4-D5)"),
    (0x0FBF5, "achievement",   "jingle", "Achievement/victory jingle (B4-D5 range)"),
]

# Theme subsections - the game starts playback from different points:
THEME_SUBSECTIONS = {
    0x027C4: "Full theme (note 1/67)",
    0x027EC: "From section 2 (note 11/67)",
    0x02814: "From section 3 (note 21/67)",
    0x02834: "From section 4 (note 29/67)",
    0x02840: "From section 5 (note 32/67)",
    0x028A0: "Ending phrase (note 56/67, last 12 notes)",
}


# ============ HTML Player ============

def generate_html_player(manifest, output_dir):
    rows = ""
    for entry in manifest:
        notes_display = ', '.join(f"{note_name(n[0])}:{n[1]}" for n in entry['notes'][:15])
        if len(entry['notes']) > 15: notes_display += '...'
        
        rows += f"""
        <tr>
            <td><button class="play-btn" onclick="playSound('{entry['file']}', this)">&#9654;</button></td>
            <td class="label">{entry['label'].replace('_', ' ').title()}</td>
            <td><span class="badge {entry['category']}">{entry['category']}</span></td>
            <td class="desc">{entry.get('description', '')}</td>
            <td class="mono">{entry['num_notes']}</td>
            <td class="mono">{entry['duration_sec']}s</td>
            <td class="mono notes">{notes_display}</td>
        </tr>"""
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Captain Comic I - Decoded Sound Data</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ 
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            background: #0d1117; color: #c9d1d9; 
            padding: 24px; max-width: 1200px; margin: 0 auto;
        }}
        h1 {{ color: #58a6ff; font-size: 1.8em; margin-bottom: 4px; }}
        .subtitle {{ color: #8b949e; margin-bottom: 24px; font-size: 0.9em; }}
        .info-box {{
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 16px 20px; margin-bottom: 24px; font-size: 0.85em;
            display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
        }}
        .info-box b {{ color: #58a6ff; }}
        table {{ 
            width: 100%; border-collapse: collapse; 
            background: #161b22; border-radius: 8px; overflow: hidden;
            border: 1px solid #30363d;
        }}
        thead th {{ 
            background: #21262d; color: #58a6ff; padding: 10px 12px; 
            text-align: left; font-size: 0.8em; text-transform: uppercase;
            letter-spacing: 0.5px; border-bottom: 1px solid #30363d;
        }}
        tbody td {{ 
            padding: 8px 12px; border-bottom: 1px solid #21262d;
            font-size: 0.85em; vertical-align: middle;
        }}
        tbody tr:hover {{ background: #1c2128; }}
        .play-btn {{
            background: #238636; color: white; border: none; 
            width: 32px; height: 32px; border-radius: 50%;
            cursor: pointer; font-size: 14px; transition: background 0.15s;
        }}
        .play-btn:hover {{ background: #2ea043; }}
        .play-btn.playing {{ background: #da3633; }}
        .label {{ font-weight: 600; color: #f0f6fc; white-space: nowrap; }}
        .desc {{ color: #8b949e; font-size: 0.82em; }}
        .badge {{
            display: inline-block; padding: 2px 8px; border-radius: 12px;
            font-size: 0.75em; font-weight: 600; text-transform: uppercase;
        }}
        .badge.music {{ background: #388bfd22; color: #58a6ff; border: 1px solid #388bfd44; }}
        .badge.jingle {{ background: #d2992222; color: #d29922; border: 1px solid #d2992244; }}
        .badge.sfx {{ background: #3fb95022; color: #3fb950; border: 1px solid #3fb95044; }}
        .mono {{ font-family: 'SF Mono', 'Cascadia Code', monospace; font-size: 0.82em; }}
        .notes {{ color: #8b949e; max-width: 350px; }}
        audio {{ display: none; }}
        .footer {{ margin-top: 24px; color: #484f58; font-size: 0.8em; text-align: center; }}
    </style>
</head>
<body>
    <h1>&#127918; Captain Comic I &mdash; Decoded Sounds</h1>
    <p class="subtitle">All music and sound effects extracted from COMIC.EXE (1990, Michael A. Denio)</p>
    <div class="info-box">
        <div><b>Sound Hardware:</b> PC Speaker via PIT Channel 2</div>
        <div><b>Data Format:</b> (PIT_divisor:u16, duration_ticks:u16) pairs</div>
        <div><b>PIT Base Frequency:</b> 1,193,182 Hz</div>
        <div><b>Timer Tick Rate:</b> ~18.2 Hz (54.9ms per tick)</div>
    </div>
    <audio id="player"></audio>
    <table>
        <thead><tr>
            <th></th><th>Name</th><th>Type</th><th>Description</th>
            <th>Notes</th><th>Length</th><th>Sequence</th>
        </tr></thead>
        <tbody>{rows}</tbody>
    </table>
    <p class="footer">
        Reverse engineered from COMIC.EXE &bull; PC Speaker square wave at {SAMPLE_RATE}Hz
    </p>
    <script>
        const player = document.getElementById('player');
        let activeBtn = null;
        function playSound(file, btn) {{
            if (activeBtn) {{ activeBtn.classList.remove('playing'); activeBtn.innerHTML = '&#9654;'; }}
            if (activeBtn === btn && !player.paused) {{ player.pause(); activeBtn = null; return; }}
            player.src = file;
            player.play();
            btn.classList.add('playing'); btn.innerHTML = '&#9632;'; activeBtn = btn;
            player.onended = () => {{ btn.classList.remove('playing'); btn.innerHTML = '&#9654;'; activeBtn = null; }};
        }}
    </script>
</body>
</html>"""
    
    path = os.path.join(output_dir, "player.html")
    with open(path, 'w') as f:
        f.write(html)
    return path


# ============ Main ============

def main():
    print("Captain Comic I - Sound Decoder")
    print("=" * 50)
    
    # Load and decompress
    with open(EXE_PATH, 'rb') as f:
        exe_data = f.read()
    print(f"Loaded {len(exe_data)} bytes from {EXE_PATH}")
    
    decomp = decompress_exe(exe_data)
    print(f"Decompressed to {len(decomp)} bytes")
    
    # Extract and generate
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"\nExtracting {len(SOUND_TABLE)} sound entries...\n")
    
    manifest = []
    
    for off, label, category, description in SOUND_TABLE:
        notes = extract_sequence(decomp, off)
        if not notes:
            print(f"  WARNING: No valid data at 0x{off:05X} ({label})")
            continue
        
        total_ticks = sum(d for _, d in notes)
        
        wav_name = f"{label}.wav"
        wav_path = os.path.join(OUTPUT_DIR, wav_name)
        wav_duration = generate_square_wave(notes, wav_path)
        
        freqs = [PIT_BASE / d for d, _ in notes]
        note_str = ', '.join(f"{note_name(d)}:{t}" for d, t in notes[:10])
        if len(notes) > 10: note_str += '...'
        
        print(f"  [{category:>6s}] {label:<20s} {len(notes):3d} notes  {wav_duration:6.2f}s  {note_str}")
        
        manifest.append({
            'label': label,
            'category': category,
            'description': description,
            'file': wav_name,
            'decomp_offset': f"0x{off:05X}",
            'ds_address': f"0x{off + 0xAB25:04X}",
            'num_notes': len(notes),
            'total_ticks': total_ticks,
            'duration_sec': round(wav_duration, 2),
            'freq_range_hz': [round(min(freqs)), round(max(freqs))],
            'notes': [(d, t, note_name(d), round(PIT_BASE/d, 1)) for d, t in notes],
        })
    
    # Add theme subsections info
    manifest.append({
        'label': '_theme_info',
        'category': 'metadata',
        'description': 'The main theme has 6 entry points for different game contexts',
        'subsections': {f"DS:0x{off+0xAB25:04X}": desc for off, desc in THEME_SUBSECTIONS.items()},
    })
    
    # Write manifest
    manifest_path = os.path.join(OUTPUT_DIR, "manifest.json")
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    # Generate HTML player (only entries with files)
    player_entries = [m for m in manifest if m.get('file')]
    html_path = generate_html_player(player_entries, OUTPUT_DIR)
    
    # Summary
    music_count = sum(1 for _, _, c, _ in SOUND_TABLE if c == 'music')
    jingle_count = sum(1 for _, _, c, _ in SOUND_TABLE if c == 'jingle')
    sfx_count = sum(1 for _, _, c, _ in SOUND_TABLE if c == 'sfx')
    
    print(f"\n{'='*50}")
    print(f"Generated {len(player_entries)} WAV files in {OUTPUT_DIR}/")
    print(f"  Music:   {music_count}")
    print(f"  Jingles: {jingle_count}")
    print(f"  SFX:     {sfx_count}")
    print(f"\n  Manifest:    {manifest_path}")
    print(f"  HTML Player: {html_path}")
    print(f"{'='*50}")


if __name__ == '__main__':
    main()
