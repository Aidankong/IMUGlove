#!/usr/bin/env python3
"""Generate a clean BNO085 carrier PCB S-expression file from scratch.

Extracts footprints from the original file intact, then builds a minimal
board skeleton matching the structure of known-good test files.
"""
import re, uuid as uuid_mod, os

ORIG_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb.original"
BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"

def make_uuid():
    return str(uuid_mod.uuid4())

# Read original file
with open(ORIG_PATH, 'r') as f:
    orig = f.read()

# ---------------------------------------------------------------------------
# Extract all footprint S-expressions intact from the original
# ---------------------------------------------------------------------------
def extract_s_expr(text, start_pos):
    """Extract a balanced S-expression starting at start_pos. Returns (content, end_pos)."""
    depth = 0
    i = start_pos
    while i < len(text):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                return text[start_pos:i+1], i + 1
        i += 1
    return None, len(text)

footprints = []
pos = 0
while True:
    pos = orig.find('(footprint ', pos)
    if pos == -1:
        break
    fp_content, end_pos = extract_s_expr(orig, pos)
    if fp_content:
        footprints.append(fp_content)
    pos = end_pos

print(f"Extracted {len(footprints)} footprints")

# ---------------------------------------------------------------------------
# Extract setup, general, layers, etc. from original (only from before first footprint)
# ---------------------------------------------------------------------------
first_fp_pos = orig.find('(footprint ')
pre_fp = orig[:first_fp_pos]

def extract_section(text, tag):
    """Extract a top-level section at depth 1 from the pre-footprint area.
    Includes the leading indentation tab."""
    depth = 0
    i = 0
    while i < len(text):
        if text[i] == '(':
            depth += 1
            if depth == 2:  # Root children of kicad_pcb
                if text.startswith(f'({tag}', i):
                    # Extract starting from the preceding \t to preserve indentation
                    content, end_pos = extract_s_expr(text, i - 1)
                    return content
            i += 1
        elif text[i] == ')':
            depth -= 1
            i += 1
        else:
            i += 1
    return None

general = extract_section(pre_fp, 'general')
setup = extract_section(pre_fp, 'setup')
paper = extract_section(pre_fp, 'paper')
title_block = extract_section(pre_fp, 'title_block')
layers = extract_section(pre_fp, 'layers')

if not all([general, layers, setup]):
    print("ERROR: Missing critical sections")
    print(f"  general: {bool(general)}, layers: {bool(layers)}, setup: {bool(setup)}")
    exit(1)

# Fix sections that may lack leading tab (extract_s_expr starts at '(' position)
def ensure_tab(section):
    if section and not section.startswith('\t'):
        return '\t' + section
    return section

general = ensure_tab(general)
setup = ensure_tab(setup)
paper = ensure_tab(paper) if paper else paper
title_block = ensure_tab(title_block) if title_block else title_block
layers = ensure_tab(layers)

print(f"Extracted: general ({len(general)} chars), layers ({len(layers)} chars), setup ({len(setup)} chars)")

# ---------------------------------------------------------------------------
# Post-process footprints: add (net 0) to pads lacking net assignment.
# KiCAD needs explicit (net ...) in pads to correctly preserve net codes.
# ---------------------------------------------------------------------------
def add_net_to_pads(fp_text):
    """Insert (net 0) into every pad entry that lacks a net assignment."""
    result = []
    pos = 0
    while pos < len(fp_text):
        pad_start = fp_text.find('(pad ', pos)
        if pad_start == -1:
            result.append(fp_text[pos:])
            break
        result.append(fp_text[pos:pad_start])
        pad_content, pad_end = extract_s_expr(fp_text, pad_start)
        if '(net ' not in pad_content:
            uuid_match = re.search(r'\n(\t+)(\(uuid )', pad_content)
            if uuid_match:
                indent = uuid_match.group(1)
                insert_pos = uuid_match.start()
                pad_content = (pad_content[:insert_pos] +
                              f'\n{indent}(net 0)' +
                              pad_content[insert_pos:])
        result.append(pad_content)
        pos = pad_end
    return ''.join(result)

# NOTE: (net 0) in pads causes KiCAD 9.0.9 to fail loading the board.
# We skip adding (net 0) and instead rely on post-processing to fix net codes.
# footprints = [add_net_to_pads(fp) for fp in footprints]
# print(f"Added (net 0) to pads missing net assignment")

# ---------------------------------------------------------------------------
# Build the clean board file
# ---------------------------------------------------------------------------
NET_NAMES = ["3V3","GND","SPI_SCK","SPI_MOSI","SPI_MISO","RST",
             "CS0","CS1","CS2","CS3","CAP_LOCAL","COMMON_CS"]

# Net definitions
net_defs = ['\t(net 0 "")']
for i, name in enumerate(NET_NAMES):
    net_defs.append(f'\t(net {i+1} "{name}")')

# Board outline (Edge.Cuts rectangle)
outline = f"""\t(gr_line
		(start 0.5 0.5)
		(end 14.5 0.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "{make_uuid()}")
	)
	(gr_line
		(start 14.5 0.5)
		(end 14.5 9.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "{make_uuid()}")
	)
	(gr_line
		(start 14.5 9.5)
		(end 0.5 9.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "{make_uuid()}")
	)
	(gr_line
		(start 0.5 9.5)
		(end 0.5 0.5)
		(stroke
			(width 0.05)
			(type default)
		)
		(layer "Edge.Cuts")
		(uuid "{make_uuid()}")
	)"""

# ---------------------------------------------------------------------------
# Generate all track segments
# ---------------------------------------------------------------------------
def seg(x1, y1, x2, y2, net_code, width=0.15):
    return f"""\t(segment
		(start {x1} {y1})
		(end {x2} {y2})
		(width {width})
		(layer "F.Cu")
		(net {net_code})
		(uuid "{make_uuid()}")
	)"""

segments = []

N_3V3, N_GND = 1, 2
N_SCK, N_MOSI, N_MISO = 3, 4, 5
N_RST = 6
N_CS0, N_CS1, N_CS2, N_CS3 = 7, 8, 9, 10
N_CAP, N_COMCS = 11, 12

PW = 0.3
SG = 0.15
J1_X, J2_X = 0.65, 10.65

# FPC pass-through buses
segments.append(seg(J1_X, 7.25, J2_X, 7.25, N_3V3, PW))
segments.append(seg(J1_X, 6.75, J2_X, 6.75, N_GND, PW))
segments.append(seg(J1_X, 6.25, J2_X, 6.25, N_SCK))
segments.append(seg(J1_X, 5.75, J2_X, 5.75, N_MOSI))
segments.append(seg(J1_X, 5.25, J2_X, 5.25, N_MISO))
segments.append(seg(J1_X, 4.75, J2_X, 4.75, N_RST))
segments.append(seg(J1_X, 4.25, J2_X, 4.25, N_CS0))
segments.append(seg(J1_X, 3.75, J2_X, 3.75, N_CS1))
segments.append(seg(J1_X, 3.25, J2_X, 3.25, N_CS2))
segments.append(seg(J1_X, 2.75, J2_X, 2.75, N_CS3))

# 3V3 branches
segments.append(seg(J1_X, 7.25, 5.52, 7.25, N_3V3))
segments.append(seg(5.52, 7.25, 5.52, 3.0, N_3V3))
segments.append(seg(5.52, 7.25, 7.02, 7.25, N_3V3))
segments.append(seg(7.02, 7.25, 7.02, 3.0, N_3V3))
segments.append(seg(7.02, 7.25, 6.49, 7.25, N_3V3))
segments.append(seg(6.49, 7.25, 6.49, 8.0, N_3V3))
segments.append(seg(6.49, 7.25, 8.49, 7.25, N_3V3))
segments.append(seg(8.49, 7.25, 8.49, 4.0, N_3V3))
segments.append(seg(8.49, 7.25, 7.49, 7.25, N_3V3))
segments.append(seg(7.49, 7.25, 7.49, 4.0, N_3V3))
segments.append(seg(6.75, 4.0, 6.75, 7.25, N_3V3))

# SPI
segments.append(seg(J1_X, 6.25, 4.0, 6.25, N_SCK))
segments.append(seg(4.0, 6.25, 4.0, 5.0, N_SCK))
segments.append(seg(4.0, 5.0, 7.75, 5.0, N_SCK))
segments.append(seg(J1_X, 5.75, 4.5, 5.75, N_MOSI))
segments.append(seg(4.5, 5.75, 4.5, 5.0, N_MOSI))
segments.append(seg(4.5, 5.0, 7.25, 5.0, N_MOSI))
segments.append(seg(J1_X, 5.25, 4.49, 5.25, N_MISO))
segments.append(seg(4.49, 5.25, 4.49, 5.0, N_MISO))
segments.append(seg(5.51, 5.0, 6.75, 5.0, N_MISO))

# RST
segments.append(seg(7.51, 8.0, 7.51, 4.5, N_RST))
segments.append(seg(7.51, 4.5, 7.25, 4.5, N_RST))
segments.append(seg(J1_X, 4.75, 7.25, 4.75, N_RST))
segments.append(seg(7.25, 4.75, 7.25, 4.5, N_RST))

# PS0/PS1 pullups
segments.append(seg(9.51, 4.0, 8.25, 4.0, N_3V3))
segments.append(seg(8.51, 4.0, 7.75, 4.0, N_3V3))

# CS selection
segments.append(seg(J1_X, 4.25, 5.49, 4.25, N_CS0))
segments.append(seg(5.49, 4.25, 5.49, 4.5, N_CS0))
segments.append(seg(J1_X, 3.75, 5.49, 3.75, N_CS1))
segments.append(seg(5.49, 3.75, 5.49, 8.0, N_CS1))
segments.append(seg(J1_X, 3.25, 8.49, 3.25, N_CS2))
segments.append(seg(8.49, 3.25, 8.49, 8.0, N_CS2))
segments.append(seg(J1_X, 2.75, 7.49, 2.75, N_CS3))
segments.append(seg(7.49, 2.75, 7.49, 8.0, N_CS3))
# Common CS node
segments.append(seg(6.51, 4.5, 6.51, 5.5, N_COMCS))
segments.append(seg(6.51, 5.5, 7.75, 5.5, N_COMCS))
segments.append(seg(6.51, 8.0, 6.51, 5.5, N_COMCS))
segments.append(seg(8.51, 8.0, 8.51, 7.0, N_COMCS))
segments.append(seg(8.51, 7.0, 6.51, 7.0, N_COMCS))
segments.append(seg(6.51, 7.0, 6.51, 5.5, N_COMCS))
segments.append(seg(9.51, 8.0, 9.51, 7.5, N_COMCS))
segments.append(seg(9.51, 7.5, 8.51, 7.5, N_COMCS))
segments.append(seg(8.51, 7.5, 8.51, 7.0, N_COMCS))

# BOOT to GND
segments.append(seg(7.75, 4.5, 7.75, 3.5, N_GND))
segments.append(seg(7.75, 3.5, 8.25, 3.5, N_GND))

# CAP
segments.append(seg(7.25, 3.5, 7.25, 3.0, N_CAP))
segments.append(seg(7.25, 3.0, 8.52, 3.0, N_CAP))

# GND connections
segments.append(seg(J1_X, 6.75, 6.75, 6.75, N_GND))
segments.append(seg(6.75, 6.75, 6.75, 3.5, N_GND))
segments.append(seg(6.75, 3.5, 8.25, 3.5, N_GND))
segments.append(seg(7.25, 4.0, 6.75, 4.0, N_GND))
segments.append(seg(6.75, 4.0, 6.75, 3.5, N_GND))
segments.append(seg(6.75, 4.5, 6.75, 4.0, N_GND))
segments.append(seg(8.25, 4.5, 8.25, 3.5, N_GND))
segments.append(seg(8.25, 5.0, 8.25, 4.5, N_GND))
segments.append(seg(7.25, 5.5, 8.25, 5.5, N_GND))
segments.append(seg(8.25, 5.5, 8.25, 6.5, N_GND))
segments.append(seg(8.25, 6.5, 6.75, 6.5, N_GND))
segments.append(seg(6.75, 6.5, 6.75, 6.0, N_GND))
segments.append(seg(7.25, 6.0, 6.75, 6.0, N_GND))
segments.append(seg(7.75, 6.0, 6.75, 6.0, N_GND))
segments.append(seg(6.48, 3.0, 6.75, 3.0, N_GND))
segments.append(seg(6.75, 3.0, 6.75, 3.5, N_GND))
segments.append(seg(7.98, 3.0, 8.25, 3.0, N_GND))
segments.append(seg(8.25, 3.0, 8.25, 3.5, N_GND))
segments.append(seg(9.48, 3.0, 8.25, 3.0, N_GND))
segments.append(seg(3.9, 0.85, 3.9, 1.0, N_GND))
segments.append(seg(3.9, 9.15, 3.9, 9.0, N_GND))
segments.append(seg(13.9, 0.85, 13.9, 1.0, N_GND))
segments.append(seg(13.9, 9.15, 13.9, 9.0, N_GND))

# ---------------------------------------------------------------------------
# Copper zones
# ---------------------------------------------------------------------------
zone_b = f"""\t(zone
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

zone_t = f"""\t(zone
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
# Assemble the complete board
# ---------------------------------------------------------------------------
parts = ['(kicad_pcb']
parts.append(f'\t(version 20241229)')
parts.append(f'\t(generator "pcbnew")')
parts.append(f'\t(generator_version "9.0")')
parts.append(general)
if paper:
    parts.append(paper)
if title_block:
    parts.append(title_block)
parts.append(layers)
parts.append(setup)
parts.append('\n'.join(net_defs))
parts.append(outline)
parts.append('\n'.join(footprints))
parts.append('\n'.join(segments))
parts.append(zone_b)
parts.append(zone_t)
parts.append('\t(embedded_fonts no)')
parts.append(')')

content = '\n'.join(parts)

# Verify
depth = 0
for i, ch in enumerate(content):
    if ch == '(':
        depth += 1
    elif ch == ')':
        depth -= 1
    if depth < 0:
        print(f"ERROR: Negative depth at char {i}")
        print(repr(content[max(0,i-100):i+100]))
        exit(1)

print(f"Paren balance: depth={depth} (should be 0)")
print(f"File size: {len(content)} bytes")
print(f"Footprints: {len(footprints)}")
print(f"Segments: {len(segments)}")

with open(BOARD_PATH, 'w') as f:
    f.write(content)

print(f"Written to {BOARD_PATH}")
print("Done!")
