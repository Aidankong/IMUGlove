#!/usr/bin/env python3
"""Fix all track net assignments using pcbnew API, then save.

Strategy:
1. Regenerate S-expression file (clean nets + tracks)
2. Load in pcbnew
3. Match each track to correct net by coordinate lookup
4. Set net code on every track
5. Save (now all 12 nets are "in use" and will persist)
"""
import sys, os
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"

# Coordinate -> net name lookup table
# Format: ((x1, y1, x2, y2, width), net_name)
# Order must match fix_pcb_s_expr.py routing order
ROUTING_TABLE = [
    # FPC pass-through (10 buses)
    ((0.65, 7.25, 10.65, 7.25, 0.3), "3V3"),
    ((0.65, 6.75, 10.65, 6.75, 0.3), "GND"),
    ((0.65, 6.25, 10.65, 6.25, 0.15), "SPI_SCK"),
    ((0.65, 5.75, 10.65, 5.75, 0.15), "SPI_MOSI"),
    ((0.65, 5.25, 10.65, 5.25, 0.15), "SPI_MISO"),
    ((0.65, 4.75, 10.65, 4.75, 0.15), "RST"),
    ((0.65, 4.25, 10.65, 4.25, 0.15), "CS0"),
    ((0.65, 3.75, 10.65, 3.75, 0.15), "CS1"),
    ((0.65, 3.25, 10.65, 3.25, 0.15), "CS2"),
    ((0.65, 2.75, 10.65, 2.75, 0.15), "CS3"),

    # 3V3 branches (11 segments)
    ((0.65, 7.25, 5.52, 7.25, 0.15), "3V3"),
    ((5.52, 7.25, 5.52, 3.0, 0.15), "3V3"),
    ((5.52, 7.25, 7.02, 7.25, 0.15), "3V3"),
    ((7.02, 7.25, 7.02, 3.0, 0.15), "3V3"),
    ((7.02, 7.25, 6.49, 7.25, 0.15), "3V3"),
    ((6.49, 7.25, 6.49, 8.0, 0.15), "3V3"),
    ((6.49, 7.25, 8.49, 7.25, 0.15), "3V3"),
    ((8.49, 7.25, 8.49, 4.0, 0.15), "3V3"),
    ((8.49, 7.25, 7.49, 7.25, 0.15), "3V3"),
    ((7.49, 7.25, 7.49, 4.0, 0.15), "3V3"),
    ((6.75, 4.0, 6.75, 7.25, 0.15), "3V3"),

    # SPI (9 segments)
    ((0.65, 6.25, 4.0, 6.25, 0.15), "SPI_SCK"),
    ((4.0, 6.25, 4.0, 5.0, 0.15), "SPI_SCK"),
    ((4.0, 5.0, 7.75, 5.0, 0.15), "SPI_SCK"),
    ((0.65, 5.75, 4.5, 5.75, 0.15), "SPI_MOSI"),
    ((4.5, 5.75, 4.5, 5.0, 0.15), "SPI_MOSI"),
    ((4.5, 5.0, 7.25, 5.0, 0.15), "SPI_MOSI"),
    ((0.65, 5.25, 4.49, 5.25, 0.15), "SPI_MISO"),
    ((4.49, 5.25, 4.49, 5.0, 0.15), "SPI_MISO"),
    ((5.51, 5.0, 6.75, 5.0, 0.15), "SPI_MISO"),

    # RST (4 segments)
    ((7.51, 8.0, 7.51, 4.5, 0.15), "RST"),
    ((7.51, 4.5, 7.25, 4.5, 0.15), "RST"),
    ((0.65, 4.75, 7.25, 4.75, 0.15), "RST"),
    ((7.25, 4.75, 7.25, 4.5, 0.15), "RST"),

    # PS0/PS1 (2 segments)
    ((9.51, 4.0, 8.25, 4.0, 0.15), "3V3"),
    ((8.51, 4.0, 7.75, 4.0, 0.15), "3V3"),

    # CS selection (17 segments)
    ((0.65, 4.25, 5.49, 4.25, 0.15), "CS0"),
    ((5.49, 4.25, 5.49, 4.5, 0.15), "CS0"),
    ((0.65, 3.75, 5.49, 3.75, 0.15), "CS1"),
    ((5.49, 3.75, 5.49, 8.0, 0.15), "CS1"),
    ((0.65, 3.25, 8.49, 3.25, 0.15), "CS2"),
    ((8.49, 3.25, 8.49, 8.0, 0.15), "CS2"),
    ((0.65, 2.75, 7.49, 2.75, 0.15), "CS3"),
    ((7.49, 2.75, 7.49, 8.0, 0.15), "CS3"),
    ((6.51, 4.5, 6.51, 5.5, 0.15), "COMMON_CS"),
    ((6.51, 5.5, 7.75, 5.5, 0.15), "COMMON_CS"),
    ((6.51, 8.0, 6.51, 5.5, 0.15), "COMMON_CS"),
    ((8.51, 8.0, 8.51, 7.0, 0.15), "COMMON_CS"),
    ((8.51, 7.0, 6.51, 7.0, 0.15), "COMMON_CS"),
    ((6.51, 7.0, 6.51, 5.5, 0.15), "COMMON_CS"),
    ((9.51, 8.0, 9.51, 7.5, 0.15), "COMMON_CS"),
    ((9.51, 7.5, 8.51, 7.5, 0.15), "COMMON_CS"),
    ((8.51, 7.5, 8.51, 7.0, 0.15), "COMMON_CS"),

    # BOOT (2 segments)
    ((7.75, 4.5, 7.75, 3.5, 0.15), "GND"),
    ((7.75, 3.5, 8.25, 3.5, 0.15), "GND"),

    # CAP (2 segments)
    ((7.25, 3.5, 7.25, 3.0, 0.15), "CAP_LOCAL"),
    ((7.25, 3.0, 8.52, 3.0, 0.15), "CAP_LOCAL"),

    # GND connections (23 segments)
    ((0.65, 6.75, 6.75, 6.75, 0.15), "GND"),
    ((6.75, 6.75, 6.75, 3.5, 0.15), "GND"),
    ((6.75, 3.5, 8.25, 3.5, 0.15), "GND"),
    ((7.25, 4.0, 6.75, 4.0, 0.15), "GND"),
    ((6.75, 4.0, 6.75, 3.5, 0.15), "GND"),
    ((6.75, 4.5, 6.75, 4.0, 0.15), "GND"),
    ((8.25, 4.5, 8.25, 3.5, 0.15), "GND"),
    ((8.25, 5.0, 8.25, 4.5, 0.15), "GND"),
    ((7.25, 5.5, 8.25, 5.5, 0.15), "GND"),
    ((8.25, 5.5, 8.25, 6.5, 0.15), "GND"),
    ((8.25, 6.5, 6.75, 6.5, 0.15), "GND"),
    ((6.75, 6.5, 6.75, 6.0, 0.15), "GND"),
    ((7.25, 6.0, 6.75, 6.0, 0.15), "GND"),
    ((7.75, 6.0, 6.75, 6.0, 0.15), "GND"),
    ((6.48, 3.0, 6.75, 3.0, 0.15), "GND"),
    ((6.75, 3.0, 6.75, 3.5, 0.15), "GND"),
    ((7.98, 3.0, 8.25, 3.0, 0.15), "GND"),
    ((8.25, 3.0, 8.25, 3.5, 0.15), "GND"),
    ((9.48, 3.0, 8.25, 3.0, 0.15), "GND"),
    ((3.9, 0.85, 3.9, 1.0, 0.15), "GND"),
    ((3.9, 9.15, 3.9, 9.0, 0.15), "GND"),
    ((13.9, 0.85, 13.9, 1.0, 0.15), "GND"),
    ((13.9, 9.15, 13.9, 9.0, 0.15), "GND"),
]

def match_track(track):
    """Match a pcbnew track to a net name by coordinates."""
    s = track.GetStart()
    e = track.GetEnd()
    w = track.GetWidth()
    sx, sy = round(s.x / 1e6, 2), round(s.y / 1e6, 2)
    ex, ey = round(e.x / 1e6, 2), round(e.y / 1e6, 2)
    ww = round(w / 1e6, 2)

    # Try exact match both directions
    for (x1, y1, x2, y2, tw), net_name in ROUTING_TABLE:
        if (abs(sx - x1) < 0.01 and abs(sy - y1) < 0.01 and
            abs(ex - x2) < 0.01 and abs(ey - y2) < 0.01 and
            abs(ww - tw) < 0.01):
            return net_name
        # Also try reversed
        if (abs(sx - x2) < 0.01 and abs(sy - y2) < 0.01 and
            abs(ex - x1) < 0.01 and abs(ey - y1) < 0.01 and
            abs(ww - tw) < 0.01):
            return net_name
    return None

print("Loading board...")
board = pcbnew.LoadBoard(BOARD_PATH)
ni = board.GetNetInfo()

# Build net name -> code map
net_codes = {}
for i in range(ni.GetNetCount()):
    name = ni.GetNetItem(i).GetNetname()
    if name:
        net_codes[name] = i

print(f"Nets: {net_codes}")
tracks = list(board.GetTracks())
print(f"Tracks: {len(tracks)}")

# Match and fix each track
fixed = 0
unmatched = 0
for i, track in enumerate(tracks):
    net_name = match_track(track)
    if net_name:
        if net_name in net_codes:
            track.SetNetCode(net_codes[net_name])
            fixed += 1
        else:
            print(f"WARNING: Track {i} matched net '{net_name}' but not in board nets")
            unmatched += 1
    else:
        s = track.GetStart()
        e = track.GetEnd()
        print(f"WARNING: Track {i} UNMATCHED: ({s.x/1e6:.2f},{s.y/1e6:.2f}) -> ({e.x/1e6:.2f},{e.y/1e6:.2f}) w={track.GetWidth()/1e6:.2f}")
        unmatched += 1

print(f"Fixed: {fixed}, Unmatched: {unmatched}")

if unmatched > 0:
    print("ERROR: Some tracks couldn't be matched!")
    sys.exit(1)

# Verify all nets have tracks now
net_counts = {}
for t in tracks:
    nc = t.GetNetCode()
    net_counts[nc] = net_counts.get(nc, 0) + 1

print(f"\nNet distribution after fix:")
for code in sorted(net_counts.keys()):
    name = ni.GetNetItem(code).GetNetname() if code < ni.GetNetCount() else "?"
    print(f"  Net {code} '{name}': {net_counts[code]} tracks")

# Save
print(f"\nSaving...")
board.Save(BOARD_PATH)

# Verify after reload
board2 = pcbnew.LoadBoard(BOARD_PATH)
ni2 = board2.GetNetInfo()
tracks2 = list(board2.GetTracks())
net_counts2 = {}
for t in tracks2:
    nc = t.GetNetCode()
    net_counts2[nc] = net_counts2.get(nc, 0) + 1

print(f"\nAfter reload: {ni2.GetNetCount()} nets, {len(tracks2)} tracks")
all_ok = True
for code in sorted(net_counts2.keys()):
    name = ni2.GetNetItem(code).GetNetname() if code < ni2.GetNetCount() else "?"
    count = net_counts2[code]
    print(f"  Net {code} '{name}': {count} tracks")
    if count == 0:
        all_ok = False

if ni2.GetNetCount() >= 13 and all_ok:
    print("\nSUCCESS! All nets preserved correctly.")
else:
    print(f"\nWARNING: Only {ni2.GetNetCount()} nets survived (expected 13)")

print("Done!")
