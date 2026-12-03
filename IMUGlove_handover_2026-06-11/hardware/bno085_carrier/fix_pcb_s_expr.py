#!/usr/bin/env python3
"""Fix BNO085 carrier PCB by directly editing the S-expression file."""

import re
import uuid as uuid_mod

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"
ORIG_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb.original"

def make_uuid():
    return str(uuid_mod.uuid4())

# Read original file (pre-script state)
with open(ORIG_PATH, 'r') as f:
    content = f.read()

# ---------------------------------------------------------------------------
# Step 1: Remove all existing segments (old traces on net 0)
# ---------------------------------------------------------------------------
# Remove segment entries
content = re.sub(
    r'\s*\(segment\s*\n.*?\n\s*\)',
    '',
    content,
    flags=re.DOTALL
)

# Remove old edge cuts (gr_line on Edge.Cuts)
content = re.sub(
    r'\s*\(gr_line\s*\n.*?\(layer "Edge\.Cuts"\).*?\n\s*\)',
    '',
    content,
    flags=re.DOTALL
)

# ---------------------------------------------------------------------------
# Step 2: Add named nets after (net 0 "")
# ---------------------------------------------------------------------------
net_defs_lines = [
    '	(net 1 "3V3")',
    '	(net 2 "GND")',
    '	(net 3 "SPI_SCK")',
    '	(net 4 "SPI_MOSI")',
    '	(net 5 "SPI_MISO")',
    '	(net 6 "RST")',
    '	(net 7 "CS0")',
    '	(net 8 "CS1")',
    '	(net 9 "CS2")',
    '	(net 10 "CS3")',
    '	(net 11 "CAP_LOCAL")',
    '	(net 12 "COMMON_CS")',
]
NET_DEFS = '\n'.join(net_defs_lines)

content = content.replace('	(net 0 "")\n', f'	(net 0 "")\n{NET_DEFS}\n', 1)

# ---------------------------------------------------------------------------
# Step 3: Add board outline (Edge.Cuts rectangle)
# ---------------------------------------------------------------------------
OUTLINE = """	(gr_line
		(start 0.5 0.5)
		(end 14.5 0.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "%s")
	)
	(gr_line
		(start 14.5 0.5)
		(end 14.5 9.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "%s")
	)
	(gr_line
		(start 14.5 9.5)
		(end 0.5 9.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "%s")
	)
	(gr_line
		(start 0.5 9.5)
		(end 0.5 0.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "%s")
	)""" % (make_uuid(), make_uuid(), make_uuid(), make_uuid())

# Insert after the last (net ...) definition
last_net_pos = content.rfind('(net ')
end_of_last_net = content.find(')\n', last_net_pos) + 2
content = content[:end_of_last_net] + '\n' + OUTLINE + content[end_of_last_net:]

# ---------------------------------------------------------------------------
# Step 4: Add all track segments
# ---------------------------------------------------------------------------
segments = []

def seg(x1, y1, x2, y2, net_code, width=0.15):
    """Generate a segment S-expression."""
    return f"""	(segment
		(start {x1} {y1})
		(end {x2} {y2})
		(width {width})
		(layer "F.Cu")
		(net {net_code})
		(uuid "{make_uuid()}")
	)"""

# Helper: pass-through bus
def bus(y, net, w=0.15):
    segments.append(seg(0.65, y, 10.65, y, net, w))

# Helper: L-shaped route (horizontal then vertical)
def route_L(x_start, y_start, y_corner, x_end, y_end, net, w=0.15):
    segments.append(seg(x_start, y_start, x_start, y_corner, net, w))
    segments.append(seg(x_start, y_corner, x_end, y_corner, net, w))
    if y_corner != y_end:
        segments.append(seg(x_end, y_corner, x_end, y_end, net, w))

# Net codes
N_3V3, N_GND = 1, 2
N_SCK, N_MOSI, N_MISO = 3, 4, 5
N_RST = 6
N_CS0, N_CS1, N_CS2, N_CS3 = 7, 8, 9, 10
N_CAP, N_COMCS = 11, 12

PW = 0.3  # power track width
SG = 0.15  # signal track width

# === FPC pass-through buses ===
bus(7.25, N_3V3, PW)
bus(6.75, N_GND, PW)
bus(6.25, N_SCK)
bus(5.75, N_MOSI)
bus(5.25, N_MISO)
bus(4.75, N_RST)
bus(4.25, N_CS0)
bus(3.75, N_CS1)
bus(3.25, N_CS2)
bus(2.75, N_CS3)

# === 3V3 branches ===
# 3V3 bus at y=7.25 → C1.1 (5.52, 3.0), C3.1 (7.02, 3.0), R1.1 (6.49, 8.0), R3.1 (8.49, 4.0), R4.1 (7.49, 4.0), U1.5 VIN (6.75, 4.0)
segments.append(seg(0.65, 7.25, 5.52, 7.25, N_3V3))
segments.append(seg(5.52, 7.25, 5.52, 3.0, N_3V3))
segments.append(seg(5.52, 7.25, 7.02, 7.25, N_3V3))
segments.append(seg(7.02, 7.25, 7.02, 3.0, N_3V3))
segments.append(seg(7.02, 7.25, 6.49, 7.25, N_3V3))
segments.append(seg(6.49, 7.25, 6.49, 8.0, N_3V3))
segments.append(seg(6.49, 7.25, 8.49, 7.25, N_3V3))
segments.append(seg(8.49, 7.25, 8.49, 4.0, N_3V3))
segments.append(seg(8.49, 7.25, 7.49, 7.25, N_3V3))
segments.append(seg(7.49, 7.25, 7.49, 4.0, N_3V3))
# VIN
segments.append(seg(6.75, 4.0, 6.75, 7.25, N_3V3))

# === SPI branches ===
# SCK: bus y=6.25 → U1.15 (7.75, 5.0)
segments.append(seg(0.65, 6.25, 4.0, 6.25, N_SCK))
segments.append(seg(4.0, 6.25, 4.0, 5.0, N_SCK))
segments.append(seg(4.0, 5.0, 7.75, 5.0, N_SCK))
# MOSI: bus y=5.75 → U1.14 (7.25, 5.0)
segments.append(seg(0.65, 5.75, 4.5, 5.75, N_MOSI))
segments.append(seg(4.5, 5.75, 4.5, 5.0, N_MOSI))
segments.append(seg(4.5, 5.0, 7.25, 5.0, N_MOSI))
# MISO: bus y=5.25 → R5.1 (4.49, 5.0) → R5.2 (5.51, 5.0) → U1.13 (6.75, 5.0)
segments.append(seg(0.65, 5.25, 4.49, 5.25, N_MISO))
segments.append(seg(4.49, 5.25, 4.49, 5.0, N_MISO))
segments.append(seg(5.51, 5.0, 6.75, 5.0, N_MISO))

# === RST ===
# R1.2 (7.51, 8.0) → U1.10 (7.25, 4.5)
segments.append(seg(7.51, 8.0, 7.51, 4.5, N_RST))
segments.append(seg(7.51, 4.5, 7.25, 4.5, N_RST))
# RST bus tap: bus y=4.75 → U1.10 (7.25, 4.5)
segments.append(seg(0.65, 4.75, 7.25, 4.75, N_RST))
segments.append(seg(7.25, 4.75, 7.25, 4.5, N_RST))

# === PS0/PS1 pullups ===
# R3.2 (9.51, 4.0) → U1.8 PS0 (8.25, 4.0)
segments.append(seg(9.51, 4.0, 8.25, 4.0, N_3V3))
# R4.2 (8.51, 4.0) → U1.7 PS1 (7.75, 4.0)
segments.append(seg(8.51, 4.0, 7.75, 4.0, N_3V3))

# === CS selection network ===
# CS0 → R6.1 (5.49, 4.5)
segments.append(seg(0.65, 4.25, 5.49, 4.25, N_CS0))
segments.append(seg(5.49, 4.25, 5.49, 4.5, N_CS0))
# CS1 → R7.1 (5.49, 8.0)
segments.append(seg(0.65, 3.75, 5.49, 3.75, N_CS1))
segments.append(seg(5.49, 3.75, 5.49, 8.0, N_CS1))
# CS2 → R8.1 (8.49, 8.0)
segments.append(seg(0.65, 3.25, 8.49, 3.25, N_CS2))
segments.append(seg(8.49, 3.25, 8.49, 8.0, N_CS2))
# CS3 → R9.1 (7.49, 8.0)
segments.append(seg(0.65, 2.75, 7.49, 2.75, N_CS3))
segments.append(seg(7.49, 2.75, 7.49, 8.0, N_CS3))

# Common CS node (COMMON_CS): R6.2 (6.51, 4.5), R7.2 (6.51, 8.0), R8.2 (9.51, 8.0), R9.2 (8.51, 8.0) → U1.19 (7.75, 5.5)
# R6.2 → U1.19
segments.append(seg(6.51, 4.5, 6.51, 5.5, N_COMCS))
segments.append(seg(6.51, 5.5, 7.75, 5.5, N_COMCS))
# R7.2 (same x as R6.2)
segments.append(seg(6.51, 8.0, 6.51, 5.5, N_COMCS))
# R9.2 (8.51, 8.0) → route to common bus
segments.append(seg(8.51, 8.0, 8.51, 7.0, N_COMCS))
segments.append(seg(8.51, 7.0, 6.51, 7.0, N_COMCS))
segments.append(seg(6.51, 7.0, 6.51, 5.5, N_COMCS))
# R8.2 (9.51, 8.0) → route to common bus
segments.append(seg(9.51, 8.0, 9.51, 7.5, N_COMCS))
segments.append(seg(9.51, 7.5, 8.51, 7.5, N_COMCS))
segments.append(seg(8.51, 7.5, 8.51, 7.0, N_COMCS))

# === BOOT to GND ===
# U1.11 BOOT (7.75, 4.5) → GND
segments.append(seg(7.75, 4.5, 7.75, 3.5, N_GND))
segments.append(seg(7.75, 3.5, 8.25, 3.5, N_GND))

# === CAP ===
# U1.2 CAP (7.25, 3.5) → C2.1 (8.52, 3.0)
segments.append(seg(7.25, 3.5, 7.25, 3.0, N_CAP))
segments.append(seg(7.25, 3.0, 8.52, 3.0, N_CAP))

# === GND connections ===
# GND bus at y=6.75 → U1 pad 1 (6.75, 3.5)
segments.append(seg(0.65, 6.75, 6.75, 6.75, N_GND))
segments.append(seg(6.75, 6.75, 6.75, 3.5, N_GND))
# U1 pad 3 (7.75, 3.5), pad 4 (8.25, 3.5)
segments.append(seg(6.75, 3.5, 8.25, 3.5, N_GND))
# U1 pad 6 (7.25, 4.0)
segments.append(seg(7.25, 4.0, 6.75, 4.0, N_GND))
segments.append(seg(6.75, 4.0, 6.75, 3.5, N_GND))
# U1 pad 9 (6.75, 4.5)
segments.append(seg(6.75, 4.5, 6.75, 4.0, N_GND))
# U1 pad 12 (8.25, 4.5)
segments.append(seg(8.25, 4.5, 8.25, 3.5, N_GND))
# U1 pad 16 (8.25, 5.0)
segments.append(seg(8.25, 5.0, 8.25, 4.5, N_GND))
# U1 pad 18 (7.25, 5.5), pad 20 (8.25, 5.5)
segments.append(seg(7.25, 5.5, 8.25, 5.5, N_GND))
# U1 rows 6-7: pads 21-28 all GND (y=6.0, y=6.5)
segments.append(seg(8.25, 5.5, 8.25, 6.5, N_GND))
segments.append(seg(8.25, 6.5, 6.75, 6.5, N_GND))
segments.append(seg(6.75, 6.5, 6.75, 6.0, N_GND))
segments.append(seg(7.25, 6.0, 6.75, 6.0, N_GND))
segments.append(seg(7.75, 6.0, 6.75, 6.0, N_GND))
# C1.2 (6.48, 3.0)
segments.append(seg(6.48, 3.0, 6.75, 3.0, N_GND))
segments.append(seg(6.75, 3.0, 6.75, 3.5, N_GND))
# C3.2 (7.98, 3.0)
segments.append(seg(7.98, 3.0, 8.25, 3.0, N_GND))
segments.append(seg(8.25, 3.0, 8.25, 3.5, N_GND))
# C2.2 (9.48, 3.0)
segments.append(seg(9.48, 3.0, 8.25, 3.0, N_GND))
# J1 mount pads to GND: at (3.9, 0.85) and (3.9, 9.15)
segments.append(seg(3.9, 0.85, 3.9, 1.0, N_GND))
segments.append(seg(3.9, 9.15, 3.9, 9.0, N_GND))
# J2 mount pads to GND: at (13.9, 0.85) and (13.9, 9.15)
segments.append(seg(13.9, 0.85, 13.9, 1.0, N_GND))
segments.append(seg(13.9, 9.15, 13.9, 9.0, N_GND))

# ---------------------------------------------------------------------------
# Step 5: Add copper zones
# ---------------------------------------------------------------------------
ZONE_B = f"""	(zone
		(net {N_GND})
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
		(uuid "{make_uuid()}")
	)"""

ZONE_T = f"""	(zone
		(net {N_GND})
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
		(uuid "{make_uuid()}")
	)"""

# ---------------------------------------------------------------------------
# Combine everything
# ---------------------------------------------------------------------------
all_segments = '\n'.join(segments)

# Find insertion point: before the LAST (embedded_fonts no) which is right before the closing )
insert_pos = content.rfind('(embedded_fonts no)')
if insert_pos == -1:
    print("ERROR: Could not find insertion point")
    sys.exit(1)

content = content[:insert_pos] + all_segments + '\n' + ZONE_B + '\n' + ZONE_T + '\n' + content[insert_pos:]

# Write output
with open(BOARD_PATH, 'w') as f:
    f.write(content)

print(f"Written {len(segments)} track segments to {BOARD_PATH}")
print(f"Size: {len(content)} bytes")

# Quick validation
net_count = content.count('(net ')
segment_count = content.count('(segment')
zone_count = content.count('(zone')
print(f"Found: {net_count} nets, {segment_count} segments, {zone_count} zones")
print("Done!")
