#!/usr/bin/env python3
"""Build complete BNO085 carrier board - combines S-expression generation with post-processing.

Workflow:
1. gen_board_clean.py - generate clean S-expression with correct nets + tracks + zones
2. pcbnew Load + Save - normalizes file format but corrupts net codes (KiCAD 9.0 bug)
3. Post-process saved file - fix net codes and net definitions by coordinate matching
4. kicad-cli DRC - verify final result

The post-processing step corrects the KiCAD 9.0 save bug where unused nets
are dropped and track net codes are corrupted.
"""
import sys, os, re, subprocess
from collections import Counter

sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"
F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu

def mm2nm(mm_val):
    return int(mm_val * 1e6)

# ===========================================================================
# STEP 1: Generate clean S-expression board
# ===========================================================================
print("=" * 60)
print("STEP 1: Generate clean S-expression board")
print("=" * 60)
result = subprocess.run([sys.executable, "gen_board_clean.py"], capture_output=True, text=True)
print(result.stdout.strip())
if result.returncode != 0:
    print("ERROR:", result.stderr)
    sys.exit(1)

# ===========================================================================
# STEP 2: Load in pcbnew, rebuild tracks and zones via API, save
# ===========================================================================
print("\n" + "=" * 60)
print("STEP 2: Rebuild tracks and zones via pcbnew API")
print("=" * 60)

board = pcbnew.LoadBoard(BOARD_PATH)
ni = board.GetNetInfo()
net_codes = {}
for i in range(ni.GetNetCount()):
    name = ni.GetNetItem(i).GetNetname()
    if name:
        net_codes[name] = i
N = net_codes
print(f"Loaded: {ni.GetNetCount()} nets: {list(N.keys())}")

# Remove old tracks and zones
for t in list(board.GetTracks()):
    board.Remove(t)
for z in list(board.Zones()):
    board.Remove(z)
print(f"Removed old tracks and zones")

def add_track(board, x1, y1, x2, y2, net_code, width=0.15):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pcbnew.VECTOR2I(mm2nm(x1), mm2nm(y1)))
    track.SetEnd(pcbnew.VECTOR2I(mm2nm(x2), mm2nm(y2)))
    track.SetLayer(F_Cu)
    track.SetWidth(mm2nm(width))
    track.SetNetCode(net_code)
    board.Add(track)

J1_X, J2_X = 0.65, 10.65

# FPC pass-through
add_track(board, J1_X, 7.25, J2_X, 7.25, N["3V3"], 0.3)
add_track(board, J1_X, 6.75, J2_X, 6.75, N["GND"], 0.3)
add_track(board, J1_X, 6.25, J2_X, 6.25, N["SPI_SCK"])
add_track(board, J1_X, 5.75, J2_X, 5.75, N["SPI_MOSI"])
add_track(board, J1_X, 5.25, J2_X, 5.25, N["SPI_MISO"])
add_track(board, J1_X, 4.75, J2_X, 4.75, N["RST"])
add_track(board, J1_X, 4.25, J2_X, 4.25, N["CS0"])
add_track(board, J1_X, 3.75, J2_X, 3.75, N["CS1"])
add_track(board, J1_X, 3.25, J2_X, 3.25, N["CS2"])
add_track(board, J1_X, 2.75, J2_X, 2.75, N["CS3"])

# 3V3 branches
add_track(board, J1_X, 7.25, 5.52, 7.25, N["3V3"])
add_track(board, 5.52, 7.25, 5.52, 3.0, N["3V3"])
add_track(board, 5.52, 7.25, 7.02, 7.25, N["3V3"])
add_track(board, 7.02, 7.25, 7.02, 3.0, N["3V3"])
add_track(board, 7.02, 7.25, 6.49, 7.25, N["3V3"])
add_track(board, 6.49, 7.25, 6.49, 8.0, N["3V3"])
add_track(board, 6.49, 7.25, 8.49, 7.25, N["3V3"])
add_track(board, 8.49, 7.25, 8.49, 4.0, N["3V3"])
add_track(board, 8.49, 7.25, 7.49, 7.25, N["3V3"])
add_track(board, 7.49, 7.25, 7.49, 4.0, N["3V3"])
add_track(board, 6.75, 4.0, 6.75, 7.25, N["3V3"])

# SPI
add_track(board, J1_X, 6.25, 4.0, 6.25, N["SPI_SCK"])
add_track(board, 4.0, 6.25, 4.0, 5.0, N["SPI_SCK"])
add_track(board, 4.0, 5.0, 7.75, 5.0, N["SPI_SCK"])
add_track(board, J1_X, 5.75, 4.5, 5.75, N["SPI_MOSI"])
add_track(board, 4.5, 5.75, 4.5, 5.0, N["SPI_MOSI"])
add_track(board, 4.5, 5.0, 7.25, 5.0, N["SPI_MOSI"])
add_track(board, J1_X, 5.25, 4.49, 5.25, N["SPI_MISO"])
add_track(board, 4.49, 5.25, 4.49, 5.0, N["SPI_MISO"])
add_track(board, 5.51, 5.0, 6.75, 5.0, N["SPI_MISO"])

# RST
add_track(board, 7.51, 8.0, 7.51, 4.5, N["RST"])
add_track(board, 7.51, 4.5, 7.25, 4.5, N["RST"])
add_track(board, J1_X, 4.75, 7.25, 4.75, N["RST"])
add_track(board, 7.25, 4.75, 7.25, 4.5, N["RST"])

# PS0/PS1 pullups
add_track(board, 9.51, 4.0, 8.25, 4.0, N["3V3"])
add_track(board, 8.51, 4.0, 7.75, 4.0, N["3V3"])

# CS selection
add_track(board, J1_X, 4.25, 5.49, 4.25, N["CS0"])
add_track(board, 5.49, 4.25, 5.49, 4.5, N["CS0"])
add_track(board, J1_X, 3.75, 5.49, 3.75, N["CS1"])
add_track(board, 5.49, 3.75, 5.49, 8.0, N["CS1"])
add_track(board, J1_X, 3.25, 8.49, 3.25, N["CS2"])
add_track(board, 8.49, 3.25, 8.49, 8.0, N["CS2"])
add_track(board, J1_X, 2.75, 7.49, 2.75, N["CS3"])
add_track(board, 7.49, 2.75, 7.49, 8.0, N["CS3"])
# Common CS node
add_track(board, 6.51, 4.5, 6.51, 5.5, N["COMMON_CS"])
add_track(board, 6.51, 5.5, 7.75, 5.5, N["COMMON_CS"])
add_track(board, 6.51, 8.0, 6.51, 5.5, N["COMMON_CS"])
add_track(board, 8.51, 8.0, 8.51, 7.0, N["COMMON_CS"])
add_track(board, 8.51, 7.0, 6.51, 7.0, N["COMMON_CS"])
add_track(board, 6.51, 7.0, 6.51, 5.5, N["COMMON_CS"])
add_track(board, 9.51, 8.0, 9.51, 7.5, N["COMMON_CS"])
add_track(board, 9.51, 7.5, 8.51, 7.5, N["COMMON_CS"])
add_track(board, 8.51, 7.5, 8.51, 7.0, N["COMMON_CS"])

# BOOT to GND
add_track(board, 7.75, 4.5, 7.75, 3.5, N["GND"])
add_track(board, 7.75, 3.5, 8.25, 3.5, N["GND"])

# CAP
add_track(board, 7.25, 3.5, 7.25, 3.0, N["CAP_LOCAL"])
add_track(board, 7.25, 3.0, 8.52, 3.0, N["CAP_LOCAL"])

# GND connections
add_track(board, J1_X, 6.75, 6.75, 6.75, N["GND"])
add_track(board, 6.75, 6.75, 6.75, 3.5, N["GND"])
add_track(board, 6.75, 3.5, 8.25, 3.5, N["GND"])
add_track(board, 7.25, 4.0, 6.75, 4.0, N["GND"])
add_track(board, 6.75, 4.0, 6.75, 3.5, N["GND"])
add_track(board, 6.75, 4.5, 6.75, 4.0, N["GND"])
add_track(board, 8.25, 4.5, 8.25, 3.5, N["GND"])
add_track(board, 8.25, 5.0, 8.25, 4.5, N["GND"])
add_track(board, 7.25, 5.5, 8.25, 5.5, N["GND"])
add_track(board, 8.25, 5.5, 8.25, 6.5, N["GND"])
add_track(board, 8.25, 6.5, 6.75, 6.5, N["GND"])
add_track(board, 6.75, 6.5, 6.75, 6.0, N["GND"])
add_track(board, 7.25, 6.0, 6.75, 6.0, N["GND"])
add_track(board, 7.75, 6.0, 6.75, 6.0, N["GND"])
add_track(board, 6.48, 3.0, 6.75, 3.0, N["GND"])
add_track(board, 6.75, 3.0, 6.75, 3.5, N["GND"])
add_track(board, 7.98, 3.0, 8.25, 3.0, N["GND"])
add_track(board, 8.25, 3.0, 8.25, 3.5, N["GND"])
add_track(board, 9.48, 3.0, 8.25, 3.0, N["GND"])
add_track(board, 3.9, 0.85, 3.9, 1.0, N["GND"])
add_track(board, 3.9, 9.15, 3.9, 9.0, N["GND"])
add_track(board, 13.9, 0.85, 13.9, 1.0, N["GND"])
add_track(board, 13.9, 9.15, 13.9, 9.0, N["GND"])

# Add GND copper zones (try API, fallback to S-expression)
try:
    for layer_name, layer_const in [("B.Cu", B_Cu), ("F.Cu", F_Cu)]:
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer_const)
        zone.SetNetCode(N["GND"])
        zone.SetMinThickness(mm2nm(0.2))
        zone.SetHatchStyle(pcbnew.ZONE_HATCH_STYLE_EDGE)
        zone.SetHatchGap(mm2nm(0.5))
        zone.SetThermalReliefGap(mm2nm(0.5))
        zone.SetThermalReliefBridgeWidth(mm2nm(0.5))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in [(0.5, 0.5), (14.5, 0.5), (14.5, 9.5), (0.5, 9.5)]:
            outline.Append(mm2nm(x), mm2nm(y))
        board.Add(zone)
        zone.SetIsFilled(True)
    print("Zones added via API")
except Exception as e:
    print(f"Zone API failed (will add via S-expr post-processing): {e}")

tracks = list(board.GetTracks())
print(f"Added {len(tracks)} tracks")

# Save
print(f"Saving via pcbnew...")
board.Save(BOARD_PATH)
print(f"Saved (nets will be corrupted by KiCAD 9.0 save bug)")

# ===========================================================================
# STEP 3: Post-process saved file to fix net corruption
# ===========================================================================
print("\n" + "=" * 60)
print("STEP 3: Post-process to fix net code corruption")
print("=" * 60)

with open(BOARD_PATH, 'r') as f:
    content = f.read()

# Routing table: ((x1, y1, x2, y2, width), correct_net_name)
ROUTING_TABLE = [
    ((0.65, 7.25, 10.65, 7.25, 0.30), "3V3"),
    ((0.65, 6.75, 10.65, 6.75, 0.30), "GND"),
    ((0.65, 6.25, 10.65, 6.25, 0.15), "SPI_SCK"),
    ((0.65, 5.75, 10.65, 5.75, 0.15), "SPI_MOSI"),
    ((0.65, 5.25, 10.65, 5.25, 0.15), "SPI_MISO"),
    ((0.65, 4.75, 10.65, 4.75, 0.15), "RST"),
    ((0.65, 4.25, 10.65, 4.25, 0.15), "CS0"),
    ((0.65, 3.75, 10.65, 3.75, 0.15), "CS1"),
    ((0.65, 3.25, 10.65, 3.25, 0.15), "CS2"),
    ((0.65, 2.75, 10.65, 2.75, 0.15), "CS3"),
    ((0.65, 7.25, 5.52, 7.25, 0.15), "3V3"),
    ((5.52, 7.25, 5.52, 3.00, 0.15), "3V3"),
    ((5.52, 7.25, 7.02, 7.25, 0.15), "3V3"),
    ((7.02, 7.25, 7.02, 3.00, 0.15), "3V3"),
    ((7.02, 7.25, 6.49, 7.25, 0.15), "3V3"),
    ((6.49, 7.25, 6.49, 8.00, 0.15), "3V3"),
    ((6.49, 7.25, 8.49, 7.25, 0.15), "3V3"),
    ((8.49, 7.25, 8.49, 4.00, 0.15), "3V3"),
    ((8.49, 7.25, 7.49, 7.25, 0.15), "3V3"),
    ((7.49, 7.25, 7.49, 4.00, 0.15), "3V3"),
    ((6.75, 4.00, 6.75, 7.25, 0.15), "3V3"),
    ((0.65, 6.25, 4.00, 6.25, 0.15), "SPI_SCK"),
    ((4.00, 6.25, 4.00, 5.00, 0.15), "SPI_SCK"),
    ((4.00, 5.00, 7.75, 5.00, 0.15), "SPI_SCK"),
    ((0.65, 5.75, 4.50, 5.75, 0.15), "SPI_MOSI"),
    ((4.50, 5.75, 4.50, 5.00, 0.15), "SPI_MOSI"),
    ((4.50, 5.00, 7.25, 5.00, 0.15), "SPI_MOSI"),
    ((0.65, 5.25, 4.49, 5.25, 0.15), "SPI_MISO"),
    ((4.49, 5.25, 4.49, 5.00, 0.15), "SPI_MISO"),
    ((5.51, 5.00, 6.75, 5.00, 0.15), "SPI_MISO"),
    ((7.51, 8.00, 7.51, 4.50, 0.15), "RST"),
    ((7.51, 4.50, 7.25, 4.50, 0.15), "RST"),
    ((0.65, 4.75, 7.25, 4.75, 0.15), "RST"),
    ((7.25, 4.75, 7.25, 4.50, 0.15), "RST"),
    ((9.51, 4.00, 8.25, 4.00, 0.15), "3V3"),
    ((8.51, 4.00, 7.75, 4.00, 0.15), "3V3"),
    ((0.65, 4.25, 5.49, 4.25, 0.15), "CS0"),
    ((5.49, 4.25, 5.49, 4.50, 0.15), "CS0"),
    ((0.65, 3.75, 5.49, 3.75, 0.15), "CS1"),
    ((5.49, 3.75, 5.49, 8.00, 0.15), "CS1"),
    ((0.65, 3.25, 8.49, 3.25, 0.15), "CS2"),
    ((8.49, 3.25, 8.49, 8.00, 0.15), "CS2"),
    ((0.65, 2.75, 7.49, 2.75, 0.15), "CS3"),
    ((7.49, 2.75, 7.49, 8.00, 0.15), "CS3"),
    ((6.51, 4.50, 6.51, 5.50, 0.15), "COMMON_CS"),
    ((6.51, 5.50, 7.75, 5.50, 0.15), "COMMON_CS"),
    ((6.51, 8.00, 6.51, 5.50, 0.15), "COMMON_CS"),
    ((8.51, 8.00, 8.51, 7.00, 0.15), "COMMON_CS"),
    ((8.51, 7.00, 6.51, 7.00, 0.15), "COMMON_CS"),
    ((6.51, 7.00, 6.51, 5.50, 0.15), "COMMON_CS"),
    ((9.51, 8.00, 9.51, 7.50, 0.15), "COMMON_CS"),
    ((9.51, 7.50, 8.51, 7.50, 0.15), "COMMON_CS"),
    ((8.51, 7.50, 8.51, 7.00, 0.15), "COMMON_CS"),
    ((7.75, 4.50, 7.75, 3.50, 0.15), "GND"),
    ((7.75, 3.50, 8.25, 3.50, 0.15), "GND"),
    ((7.25, 3.50, 7.25, 3.00, 0.15), "CAP_LOCAL"),
    ((7.25, 3.00, 8.52, 3.00, 0.15), "CAP_LOCAL"),
    ((0.65, 6.75, 6.75, 6.75, 0.15), "GND"),
    ((6.75, 6.75, 6.75, 3.50, 0.15), "GND"),
    ((6.75, 3.50, 8.25, 3.50, 0.15), "GND"),
    ((7.25, 4.00, 6.75, 4.00, 0.15), "GND"),
    ((6.75, 4.00, 6.75, 3.50, 0.15), "GND"),
    ((6.75, 4.50, 6.75, 4.00, 0.15), "GND"),
    ((8.25, 4.50, 8.25, 3.50, 0.15), "GND"),
    ((8.25, 5.00, 8.25, 4.50, 0.15), "GND"),
    ((7.25, 5.50, 8.25, 5.50, 0.15), "GND"),
    ((8.25, 5.50, 8.25, 6.50, 0.15), "GND"),
    ((8.25, 6.50, 6.75, 6.50, 0.15), "GND"),
    ((6.75, 6.50, 6.75, 6.00, 0.15), "GND"),
    ((7.25, 6.00, 6.75, 6.00, 0.15), "GND"),
    ((7.75, 6.00, 6.75, 6.00, 0.15), "GND"),
    ((6.48, 3.00, 6.75, 3.00, 0.15), "GND"),
    ((6.75, 3.00, 6.75, 3.50, 0.15), "GND"),
    ((7.98, 3.00, 8.25, 3.00, 0.15), "GND"),
    ((8.25, 3.00, 8.25, 3.50, 0.15), "GND"),
    ((9.48, 3.00, 8.25, 3.00, 0.15), "GND"),
    ((3.90, 0.85, 3.90, 1.00, 0.15), "GND"),
    ((3.90, 9.15, 3.90, 9.00, 0.15), "GND"),
    ((13.90, 0.85, 13.90, 1.00, 0.15), "GND"),
    ((13.90, 9.15, 13.90, 9.00, 0.15), "GND"),
]

# Net name to code mapping (the CORRECT codes we want)
NET_CODES = {
    "3V3": 1, "GND": 2, "SPI_SCK": 3, "SPI_MOSI": 4, "SPI_MISO": 5,
    "RST": 6, "CS0": 7, "CS1": 8, "CS2": 9, "CS3": 10,
    "CAP_LOCAL": 11, "COMMON_CS": 12
}

# Match each segment in the saved file and fix its net code
def fix_segment(match):
    """Callback for re.sub to fix a segment's net code."""
    seg_text = match.group(0)

    # Extract coordinates
    start_match = re.search(r'\(start\s+([\d.]+)\s+([\d.]+)\)', seg_text)
    end_match = re.search(r'\(end\s+([\d.]+)\s+([\d.]+)\)', seg_text)
    width_match = re.search(r'\(width\s+([\d.]+)\)', seg_text)

    if not all([start_match, end_match, width_match]):
        return seg_text

    sx, sy = round(float(start_match.group(1)), 2), round(float(start_match.group(2)), 2)
    ex, ey = round(float(end_match.group(1)), 2), round(float(end_match.group(2)), 2)
    w = round(float(width_match.group(1)), 2)

    # Find matching net
    for (x1, y1, x2, y2, tw), net_name in ROUTING_TABLE:
        if (abs(sx - x1) < 0.02 and abs(sy - y1) < 0.02 and
            abs(ex - x2) < 0.02 and abs(ey - y2) < 0.02 and
            abs(w - tw) < 0.02):
            correct_code = NET_CODES[net_name]
            # Replace the (net N) in this segment
            return re.sub(r'\(net\s+\d+\)', f'(net {correct_code})', seg_text)
        if (abs(sx - x2) < 0.02 and abs(sy - y2) < 0.02 and
            abs(ex - x1) < 0.02 and abs(ey - y1) < 0.02 and
            abs(w - tw) < 0.02):
            correct_code = NET_CODES[net_name]
            return re.sub(r'\(net\s+\d+\)', f'(net {correct_code})', seg_text)

    return seg_text

# Fix all segments
content = re.sub(r'\(segment\s*\n.*?\n\s*\)', fix_segment, content, flags=re.DOTALL)
print("Fixed segment net codes")

# Fix net definitions: replace the corrupted list with the correct one
# Find the net definitions section (between setup and first footprint or gr_line)
old_net_defs = re.findall(r'^\s*\(net\s+\d+\s+"[^"]*"\)\s*$', content, re.MULTILINE)
old_net_zero = re.findall(r'^\s*\(net\s+0\s+""\)\s*$', content, re.MULTILINE)

print(f"  Old net defs: {old_net_defs}")

# Build correct net definitions
correct_net_defs = ['\t(net 0 "")']
for name, code in sorted(NET_CODES.items(), key=lambda x: x[1]):
    correct_net_defs.append(f'\t(net {code} "{name}")')

# Remove all existing net definitions and insert correct ones
# Net defs are root-level children of kicad_pcb (indented with single tab, not nested)
content = re.sub(r'^\t\(net\s+\d+\s+"[^"]*"\)\s*\n', '', content, flags=re.MULTILINE)
# Find insertion point: after setup section, before first gr_line/footprint
setup_match = list(re.finditer(r'^\t\(setup\b', content, re.MULTILINE))
if setup_match:
    setup_pos = setup_match[-1].start()
    # Find the closing ) of setup section (at root indentation level)
    end_of_section = content.find('\n', content.find('\t)\n', setup_pos))
    if end_of_section > 0:
        insertion_point = end_of_section + 1
    else:
        insertion_point = setup_pos
else:
    insertion_point = 0

net_block = '\n'.join(correct_net_defs) + '\n'
content = content[:insertion_point] + net_block + content[insertion_point:]
print("Replaced net definitions section")

# Also fix zone net assignments
content = re.sub(
    r'(\(zone\s*\n\s*\(net\s+)\d+',
    r'\g<1>2',  # All zones should be on net 2 (GND)
    content
)
content = re.sub(
    r'(\(zone\s*\n\s*\(net_name\s+)"[^"]*"',
    r'\g<1>"GND"',
    content
)

# Ensure zones exist - if API failed to add them, insert them
if content.count('(zone') == 0:
    import uuid as uuid_mod
    zone_uuid = str(uuid_mod.uuid4())
    zone_uuid2 = str(uuid_mod.uuid4())

    zones_section = f"""	(zone
		(net {NET_CODES['GND']})
		(net_name "GND")
		(layers "B.Cu")
		(name "")
		(hatch edge 0.5)
		(connect_pads yes (clearance 0.0))
		(min_thickness 0.2)
		(filled_areas_thickness no)
		(fill yes (thermal_gap 0.5) (thermal_bridge_width 0.5))
		(polygon
			(pts
				(xy 0.5 0.5)
				(xy 14.5 0.5)
				(xy 14.5 9.5)
				(xy 0.5 9.5)
			)
		)
		(uuid "{zone_uuid}")
	)
	(zone
		(net {NET_CODES['GND']})
		(net_name "GND")
		(layers "F.Cu")
		(name "")
		(hatch edge 0.5)
		(connect_pads yes (clearance 0.0))
		(min_thickness 0.2)
		(filled_areas_thickness no)
		(fill yes (thermal_gap 0.5) (thermal_bridge_width 0.5))
		(polygon
			(pts
				(xy 0.5 0.5)
				(xy 14.5 0.5)
				(xy 14.5 9.5)
				(xy 0.5 9.5)
			)
		)
		(uuid "{zone_uuid2}")
	)"""

    # Insert before (embedded_fonts no)
    insert_pos = content.rfind('(embedded_fonts no)')
    if insert_pos > 0:
        content = content[:insert_pos] + zones_section + '\n' + content[insert_pos:]
        print("Added GND copper pour zones")

# Write fixed file
with open(BOARD_PATH, 'w') as f:
    f.write(content)

print(f"Written fixed board ({len(content)} bytes)")

# Verify paren balance
depth = 0
for ch in content:
    if ch == '(': depth += 1
    elif ch == ')': depth -= 1
    if depth < 0:
        print("ERROR: Negative depth!")
        break
print(f"Paren balance: {depth} (should be 0)")

# ===========================================================================
# STEP 4: Verify with kicad-cli
# ===========================================================================
print("\n" + "=" * 60)
print("STEP 4: Verification")
print("=" * 60)

# Check segment net codes in the file
seg_nets_in_file = re.findall(r'\(segment.*?\(net (\d+)\)', content, re.DOTALL)
net_dist = Counter(seg_nets_in_file)
print(f"Segment net codes in file ({len(seg_nets_in_file)} segments):")
for code in sorted(net_dist.keys(), key=int):
    net_name_map = {v: k for k, v in NET_CODES.items()}
    name = net_name_map.get(int(code), "?")
    print(f"  Net {code} ({name}): {net_dist[code]} segments")

# Run kicad-cli DRC
result = subprocess.run(
    ["kicad-cli", "pcb", "drc", BOARD_PATH],
    capture_output=True, text=True, timeout=30
)
print(f"\nkicad-cli DRC: {result.stdout.strip().split(chr(10))[0]}")
print(f"  {result.stdout.strip().split(chr(10))[1] if len(result.stdout.strip().split(chr(10))) > 1 else ''}")

# Check DRC for net distribution
drc_path = BOARD_PATH.replace('.kicad_pcb', '-drc.rpt')
if os.path.exists(drc_path):
    with open(drc_path) as f:
        drc = f.read()
    track_nets = re.findall(r'Track \[([^\]]+)\]', drc)
    drc_net_dist = Counter(track_nets)
    print(f"\nTrack nets in DRC report:")
    for net_name, count in drc_net_dist.most_common():
        print(f"  [{net_name}]: {count}")

print("\n" + "=" * 60)
print("BUILD COMPLETE")
print("=" * 60)
