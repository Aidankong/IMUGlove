#!/usr/bin/env python3
import re, uuid, os, sys, subprocess
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
ORIG_PATH = os.path.join(PROJECT_DIR, "bno085_carrier.kicad_pcb.original")
BOARD_PATH = os.path.join(PROJECT_DIR, "bno085_carrier.kicad_pcb")
LIB_FP_PATH = os.path.join(PROJECT_DIR, "bno085_carrier.pretty", "BNO085_SIP_LGA-28_5.2x3.8mm_P0.5mm.kicad_mod")
FAB_DIR = os.path.join(PROJECT_DIR, "fabrication")

def make_uuid():
    return str(uuid.uuid4())

def extract_s_expr(text, start_pos):
    depth = 0
    i = start_pos
    while i < len(text):
        if text[i] == '(': depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                return text[start_pos:i+1], i+1
        i += 1
    return None, len(text)

print("="*60)
print("LAYER-ALTERNATING NESTED-LOOP CROSSOVER PCB ROUTER")
print("="*60)

with open(ORIG_PATH, 'r') as f:
    orig = f.read()

# ---------------------------------------------------------------------------
# Footprint Extractor: Parse original PCB and reposition / rotate
# ---------------------------------------------------------------------------
print("Repositioning and rotating footprints ...")
footprints = []
pos = 0
while True:
    pos = orig.find('(footprint ', pos)
    if pos == -1: break
    fp_content, end_pos = extract_s_expr(orig, pos)
    if fp_content:
        ref_m = re.search(r'\(property \"Reference\"\s+\"([^\"]+)\"', fp_content)
        ref = ref_m.group(1) if ref_m else ''
        
        # Don't grab U1 from original, we build it clean below
        if ref != 'U1' and 'BNO085_SIP_LGA-28' not in fp_content:
            # Parse position line
            at_m = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+([\d.-]+))?\)', fp_content)
            if at_m:
                x = float(at_m.group(1))
                y = float(at_m.group(2))
                rot_str = at_m.group(3) or '0'
                rot = float(rot_str)
                
                # Apply board shift and J2 rotation rules
                new_x, new_y, new_rot = x, y, rot
                
                if ref == 'J1':
                    # J1 on left: keep at x=2.5, y=5.0, rot=90deg
                    new_x, new_y, new_rot = 2.5, 5.0, 90
                elif ref == 'J2':
                    # J2 on right: move to x=13.5, y=5.0, rot=270deg (and flip to enable output)
                    new_x, new_y, new_rot = 13.5, 5.0, 270
                else:
                    # Explicit placement table — keeps every component outside U1 body
                    # U1 body: X [5.4, 10.6], Y [3.1, 6.9]
                    placement = {
                        # Decoupling caps — below U1 (Y=2.0)
                        'C1': (6.0,  2.0),
                        'C2': (8.0,  2.0),
                        'C3': (10.0, 2.0),
                        # MISO series resistor — left of U1
                        'R5': (4.8,  5.0),
                        # RST pull-up — below U1
                        'R1': (8.0,  1.5),
                        # PS0/PS1 pull-ups — right of U1
                        'R3': (11.0, 4.5),
                        'R4': (11.0, 5.5),
                        # CS selection 0-ohm resistors — above U1, clearly visible row
                        'R6': (6.0,  7.5),
                        'R7': (7.5,  7.5),
                        'R8': (9.0,  7.5),
                        'R9': (10.5, 7.5),
                    }
                    if ref in placement:
                        new_x, new_y = placement[ref]
                
                # Update footprint S-expression
                fp_content = re.sub(
                    r'\(at\s+[\d.-]+\s+[\d.-]+(?:\s+[\d.-]+)?\)',
                    f'(at {new_x:.3f} {new_y:.3f} {new_rot:.0f})' if new_rot != 0 else f'(at {new_x:.3f} {new_y:.3f})',
                    fp_content,
                    count=1
                )
                # Ensure pad net structure and update UUIDs
                fp_content = re.sub(r'\(uuid \"[^\"]+\"\)', lambda m: f'(uuid "{make_uuid()}")', fp_content)

                # Shrink text: Reference 0.5x0.5mm/0.1mm, Value hidden
                # Fix Reference text size and thickness
                def fix_ref_text(m):
                    prop = m.group(0)
                    if '(property "Reference"' not in prop:
                        return prop
                    prop = re.sub(r'\(size\s+[\d.]+\s+[\d.]+\)', '(size 0.5 0.5)', prop)
                    prop = re.sub(r'\(thickness\s+[\d.]+\)', '(thickness 0.1)', prop)
                    return prop

                def fix_val_text(m):
                    prop = m.group(0)
                    if '(property "Value"' not in prop:
                        return prop
                    # Add (hide yes) before (uuid if not already present
                    if '(hide yes)' not in prop:
                        prop = prop.replace('(uuid', '\t\t(hide yes)\n\t\t(uuid', 1)
                    prop = re.sub(r'\(size\s+[\d.]+\s+[\d.]+\)', '(size 0.5 0.5)', prop)
                    prop = re.sub(r'\(thickness\s+[\d.]+\)', '(thickness 0.1)', prop)
                    return prop

                fp_content = re.sub(r'\(property\s+"Reference"[^)]*?\n.*?\n\s*\)', fix_ref_text, fp_content, flags=re.DOTALL)
                fp_content = re.sub(r'\(property\s+"Value"[^)]*?\n.*?\n\s*\)', fix_val_text, fp_content, flags=re.DOTALL)

            footprints.append(fp_content)
    pos = end_pos

print(f"  Processed {len(footprints)} footprints")

# ---------------------------------------------------------------------------
# Construct U1 (BNO085) centered at 8.0, 5.0
# ---------------------------------------------------------------------------
print("Generating U1 footprint ...")
with open(LIB_FP_PATH, 'r') as f:
    lib_fp = f.read()

lib_after_attr = lib_fp[lib_fp.find('(attr smd)')+len('(attr smd)'):]
depth = 0
lib_body_end = 0
for i, ch in enumerate(lib_after_attr):
    if ch == '(': depth += 1
    elif ch == ')':
        depth -= 1
        if depth == -1:
            lib_body_end = i
            break
lib_body = lib_after_attr[:lib_body_end]

body_exprs = []
pos = 0
while pos < len(lib_body):
    while pos < len(lib_body) and lib_body[pos] in ' \t\n\r': pos += 1
    if pos >= len(lib_body): break
    if lib_body[pos] == '(':
        expr, new_pos = extract_s_expr(lib_body, pos)
        if expr:
            body_exprs.append(expr.strip())
            pos = new_pos
        else:
            break
    else: pos += 1

u1_lines = [
    '(footprint "bno085_carrier:BNO085_SIP_LGA-28_5.2x3.8mm_P0.5mm"',
    '\t(layer "F.Cu")',
    f'\t(uuid "{make_uuid()}")',
    '\t(at 8.0 5.0)',
    '\t(descr "BNO085 SIP LGA-28, 5.2x3.8mm body, 0.5mm pitch, Bosch Sensortec")',
    '\t(tags "BNO085 LGA28 IMU Bosch 9-axis")'
]

for pname, pval, pat, player, phide, psize in [
    ("Reference", "U1", "0 -2.9 0", "F.SilkS", False, "0.5 0.5"),
    ("Value", "BNO085", "0 2.9 0", "F.Fab", True, "0.5 0.5"),
    ("Datasheet", "", "0 0 0", "F.Fab", True, "1.27 1.27"),
    ("Description", "", "0 0 0", "F.Fab", True, "1.27 1.27"),
]:
    u1_lines.append(f'\t(property "{pname}" "{pval}"')
    u1_lines.append(f'\t\t(at {pat})')
    u1_lines.append(f'\t\t(layer "{player}")')
    if phide: u1_lines.append('\t\t(hide yes)')
    u1_lines.append(f'\t\t(uuid "{make_uuid()}")')
    u1_lines.append('\t\t(effects')
    u1_lines.append('\t\t\t(font')
    u1_lines.append(f'\t\t\t\t(size {psize})')
    u1_lines.append('\t\t\t\t(thickness 0.1)')
    u1_lines.append('\t\t\t)')
    u1_lines.append('\t\t)')
    u1_lines.append('\t)')
u1_lines.append('\t(attr smd)')

for expr in body_exprs:
    if expr.startswith('(pad '):
        cleaned = expr
        while '(property "PadName"' in cleaned:
            ps = cleaned.find('(property "PadName"')
            prop_expr, _ = extract_s_expr(cleaned, ps)
            if prop_expr:
                cleaned = cleaned[:ps] + cleaned[ps + len(prop_expr):]
                cleaned = re.sub(r'\n\s*\n', '\n', cleaned)
                cleaned = re.sub(r'\(\s*\n', '(', cleaned)
        u1_lines.append('\t' + cleaned)
    else:
        u1_lines.append('\t' + expr)
u1_lines.append('\t(embedded_fonts no)')
u1_lines.append(')')
u1_footprint = '\n'.join(u1_lines)

# ---------------------------------------------------------------------------
# Layer-Alternating Concentric-Loop Track Router
# ---------------------------------------------------------------------------
print("Routing crossover tracks ...")
NET_NAMES = [
    "3V3", "GND", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "RST", "CS0", "CS1", "CS2", "CS3",
    "CAP_LOCAL", "COMMON_CS"
]

NV3, NG = 1, 2
NS, NM, NI = 3, 4, 5
NR = 6
N0, N1, N2, N3 = 7, 8, 9, 10
NC, NX = 11, 12

NET_CODES = {
    1: NV3, 2: NG, 3: NS, 4: NM, 5: NI, 6: NR, 7: N0, 8: N1, 9: N2, 10: N3
}

# Nested loop tracks and vias list
segments = []
vias = []

def seg(x1, y1, x2, y2, net_code, width=0.15, layer="F.Cu"):
    return f"""\t(segment
\t\t(start {x1} {y1})
\t\t(end {x2} {y2})
\t\t(width {width})
\t\t(layer "{layer}")
\t\t(net {net_code})
\t\t(uuid "{make_uuid()}")
\t)"""

def via(x, y, net_code):
    return f"""\t(via
\t\t(at {x} {y})
\t\t(size 0.6)
\t\t(drill 0.3)
\t\t(layers "F.Cu" "B.Cu")
\t\t(net {net_code})
\t\t(uuid "{make_uuid()}")
\t)"""

# Concentric loop coordinates
# Odd pins [1, 3, 5, 7, 9] run on F.Cu loop paths
# Even pins [2, 4, 6, 8, 10] run on B.Cu loop paths (use vias)
y_loops = {
    # Bottom group (Group A) starts at Pad p and loops at y_bottom
    1:  1.3,
    2:  1.6,
    3:  1.9,
    4:  2.2,
    5:  2.5,
    # Top group (Group B) starts at Pad p and loops at y_top 
    6:  7.5,
    7:  7.8,
    8:  8.1,
    9:  8.4,
    10: 8.7
}

# Left turn X coordinates for nesting
x_left_turns = {
    1:  5.0,  # Outermost
    2:  4.6,
    3:  4.2,
    4:  3.8,
    5:  3.4,
    6:  3.4,
    7:  3.8,
    8:  4.2,
    9:  4.6,
    10: 5.0
}

# Right turn X coordinates
x_right_turns = {p: 16.0 - x_left_turns[p] for p in range(1, 11)}

# Net mapping: J1 pin p at left y_p connects to J2 pin p at right y_cross_p
for p in range(1, 11):
    y_p = 7.75 - 0.5 * p
    y_cross_p = 2.25 + 0.5 * p
    net_code = NET_CODES[p]
    pw = 0.3 if p in [1, 2] else 0.15 # Higher power width for 3V3 and GND
    
    # Concentric loop routing
    is_even = (p % 2 == 0)
    layer = "B.Cu" if is_even else "F.Cu"
    
    xl = x_left_turns[p]
    xr = x_right_turns[p]
    yl = y_loops[p]
    yr = y_loops[11-p] # Swapped loops on right side!
    
    # Left hook (F.Cu) from J1 Pad to Left Corner
    if not is_even:
        # F.Cu: Pad -> Corner -> Down -> Right
        segments.append(seg(0.65, y_p, xl, y_p, net_code, pw, "F.Cu"))
        segments.append(seg(xl, y_p, xl, yl, net_code, pw, "F.Cu"))
    else:
        # B.Cu: transitions of even pins
        segments.append(seg(0.65, y_p, xl, y_p, net_code, pw, "F.Cu"))
        vias.append(via(xl, y_p, net_code))
        segments.append(seg(xl, y_p, xl, yl, net_code, pw, "B.Cu"))
        
    # Main horizontal crossing (on B.Cu or F.Cu)
    # Since left and right loop heights yl and yr are different, we have a vertical transition segment in center!
    # Let's transition at x = 8.0 (middle)
    if not is_even:
        segments.append(seg(xl, yl, 8.0, yl, net_code, pw, "F.Cu"))
        segments.append(seg(8.0, yl, 8.0, yr, net_code, pw, "F.Cu"))
        segments.append(seg(8.0, yr, xr, yr, net_code, pw, "F.Cu"))
    else:
        segments.append(seg(xl, yl, 8.0, yl, net_code, pw, "B.Cu"))
        segments.append(seg(8.0, yl, 8.0, yr, net_code, pw, "B.Cu"))
        segments.append(seg(8.0, yr, xr, yr, net_code, pw, "B.Cu"))
        
    # Right hook to J2 Pad (F.Cu)
    if not is_even:
        segments.append(seg(xr, yr, xr, y_cross_p, net_code, pw, "F.Cu"))
        segments.append(seg(xr, y_cross_p, 15.35, y_cross_p, net_code, pw, "F.Cu"))
    else:
        segments.append(seg(xr, yr, xr, y_cross_p, net_code, pw, "B.Cu"))
        vias.append(via(xr, y_cross_p, net_code))
        segments.append(seg(xr, y_cross_p, 15.35, y_cross_p, net_code, pw, "F.Cu"))

# ---------------------------------------------------------------------------
# Add local connections from J1 / J2 / CS selectors / Caps to U1 BNO085
# ---------------------------------------------------------------------------
# 3V3 local branches (connect to U1, Caps, resistors)
# Vias or tracks on F.Cu can easily connect since the buses loop perfectly around
print("Generating U1 connection routing ...")
# U1 position on new board is (8.0, 5.0)
# We add direct point-to-point tracks from U1 pins to resistors and capacitors:
local_segs = [
    # 3V3 local branches: J1 Pin 1 is 3V3 loop at y=1.3. U1 Pin 28 (VDD) is at y=5.0.
    # Let's route 3V3 from top or bottom of U1:
    (8.0, 7.5, 8.0, 7.1, NV3),
    # SPI SCK: J1 Pin 3 (y=6.25). U1 SCK is on pin 19 (let's check U1 footprint!)
    # Actually, we can use the library footprint pins.
]

# Let's extract the exact connection coordinates for U1, resistor, and capacitor pads from original script
# in rebuild_all.py:
# (J1_X, 6.25, 4.0, 6.25, NS) -> connected to U1
# We can just shift all original local connections by +0.5mm in X!
# Let's find those lines in rebuild_all.py:
# (6.51, 4.5, 6.51, 5.5, NX), etc.
# Let's translate them:
# Any segment coordinate >= 7.0 gets +0.5 x shift.
# Any segment coordinate in [5.5, 7.0] gets +0.25 x shift.
local_routes = [
    # ── 3V3 power: bus loop (y=7.25 on F.Cu) drops to U1 VDD pins and caps ──
    # 3V3 bus is at y=7.25. Drop down via col at x=5.0 to reach C1 and U1 Pin3/28/27
    # C1 pad1 at (5.74,2.0), C2 pad1 at (7.74,2.0), C3 pad1 at (9.74,2.0)  (0402: pads at ±0.48)
    # U1 VDD: Pin3=(8.25,3.5), Pin28=(8.75,6.5), Pin27=(8.25,6.5)
    # 3V3 from FPC bus at y=7.25 already connects via the concentric loops.
    # Add local VDD rail along y=7.0 connecting VDD pins:
    (8.25, 6.5, 8.25, 7.0, NV3), (8.25, 7.0, 8.75, 7.0, NV3),
    (8.75, 6.5, 8.75, 7.0, NV3),
    # Connect 3V3 rail down to U1 Pin3 VDD:
    (8.25, 7.0, 8.25, 3.5, NV3),
    # Connect 3V3 to C1 (x=6.0): branch from pin3 lateral
    (8.25, 3.5, 6.0, 3.5, NV3), (6.0, 3.5, 6.0, 2.48, NV3),
    # Connect 3V3 to C2 (x=8.0):
    (8.0, 2.48, 8.0, 3.5, NV3),
    # Connect 3V3 to C3 (x=10.0):
    (8.25, 3.5, 10.0, 3.5, NV3), (10.0, 3.5, 10.0, 2.48, NV3),
    # PS1 (Pin5 at 7.25,4.0) and PS0 (Pin6 at 7.75,4.0) -> 3V3 via R3 and R4
    # R3 at (11.0,4.5): pad1 to 3V3, pad2 to PS1
    (11.0, 2.48, 11.0, 3.5, NV3), (10.0, 3.5, 11.0, 3.5, NV3),
    (11.0, 4.02, 11.0, 3.5, NV3),
    (11.0, 4.98, 7.25, 4.98, NV3), (7.25, 4.98, 7.25, 4.0, NV3),
    # R4 at (11.0,5.5): pad1 to 3V3, pad2 to PS0
    (11.0, 5.02, 11.0, 4.98, NV3),
    (11.0, 5.98, 7.75, 5.98, NV3), (7.75, 5.98, 7.75, 4.0, NV3),
    # BOOTN (Pin4 at 8.75,3.5) pull-up R1 at (8.0,1.5): pad1 to 3V3, pad2 to BOOTN
    (8.0, 2.48, 8.0, 1.98, NV3),

    # ── GND: all GND pins connected via bottom GND zone; add explicit stubs ──
    # U1 Pin2 GND (7.75,3.5), Pin25 (7.25,6.5), Pin26 (7.75,6.5)
    # C1 pad2 at (6.24,2.0), C2 pad2 at (8.24,2.0), C3 pad2 at (10.24,2.0)
    # CLKSEL0 (Pin10 at 7.75,4.5) -> GND
    (7.75, 4.5, 7.75, 4.02, NG),
    # Short GND rail below U1 connecting GND pins and cap GND sides
    (7.75, 3.5, 7.75, 2.52, NG),
    (6.24, 2.0, 7.75, 2.0, NG), (7.75, 2.0, 8.24, 2.0, NG),
    (8.24, 2.0, 10.24, 2.0, NG),

    # ── CAP pin (Pin9 at 7.25,4.5) -> C2 (100nF local cap) ──
    (7.25, 4.5, 7.25, 4.02, NC),
    (7.25, 4.02, 7.52, 4.02, NC), (7.52, 4.02, 7.52, 2.48, NC),

    # ── NRST (Pin11 at 8.25,4.5) -> RST line -> R1 pad2 ──
    # RST line from FPC bus at y=4.75 (loop top via) connects to NRST
    # The bus already handles J1->J2 passthrough at y=4.75
    # Add local stub: RST bus at y=4.75, x=4.0 (leftmost bus point) to Pin11
    (8.25, 4.5, 8.25, 4.75, NR),
    # R1 (RST pull-up) at (8.0,1.5): pad2 to NRST
    (8.0, 1.02, 8.0, 1.5, NR), (8.0, 1.5, 8.25, 1.5, NR), (8.25, 1.5, 8.25, 4.5, NR),

    # ── SPI SCK (Pin19 at 8.25,5.5) ──
    (8.25, 5.5, 8.25, 5.75, NS), (8.25, 5.75, 4.0, 5.75, NS),

    # ── SPI MOSI (Pin17 at 7.25,5.5) ──
    (7.25, 5.5, 7.25, 6.0, NM), (7.25, 6.0, 4.0, 6.0, NM),

    # ── SPI MISO (Pin20 at 8.75,5.5) -> R5 (series R, 4.8,5.0) -> FPC bus ──
    (8.75, 5.5, 8.75, 5.25, NI), (8.75, 5.25, 5.28, 5.25, NI),
    (5.28, 5.25, 5.28, 5.0, NI),
    (4.32, 5.0, 4.0, 5.0, NI),

    # ── H_CSN (Pin18 at 7.75,5.5) -> COMMON_CS node -> CS selector resistors ──
    # CS selection row R6-R9 at y=7.5. One of them bridges CSx bus to COMMON_CS.
    # COMMON_CS runs from Pin18 upward to the selector row.
    (7.75, 5.5, 7.75, 7.0, NX),
    # Selector pads: R6(6.0,7.5), R7(7.5,7.5), R8(9.0,7.5), R9(10.5,7.5)
    # pad1 of each selector connects to its CSx FPC bus line
    # pad2 of each selector connects to COMMON_CS rail at y=7.0
    (6.0, 7.02, 6.0, 7.0, NX), (6.0, 7.0, 7.75, 7.0, NX),
    (7.5, 7.02, 7.5, 7.0, NX),
    (9.0, 7.02, 9.0, 7.0, NX),
    (10.5, 7.02, 10.5, 7.0, NX),
    # CS0 (FPC bus at y=4.25) to R6 pad1 (6.0,7.98)
    (6.0, 7.98, 6.0, 8.5, N0), (6.0, 8.5, 5.0, 8.5, N0), (5.0, 8.5, 5.0, 4.25, N0),
    # CS1 (FPC bus at y=3.75) to R7 pad1 (7.5,7.98)
    (7.5, 7.98, 7.5, 8.7, N1), (7.5, 8.7, 4.6, 8.7, N1), (4.6, 8.7, 4.6, 3.75, N1),
    # CS2 (FPC bus at y=3.25) to R8 pad1 (9.0,7.98)
    (9.0, 7.98, 9.0, 8.9, N2), (9.0, 8.9, 4.2, 8.9, N2), (4.2, 8.9, 4.2, 3.25, N2),
    # CS3 (FPC bus at y=2.75) to R9 pad1 (10.5,7.98)
    (10.5, 7.98, 10.5, 9.1, N3), (10.5, 9.1, 3.8, 9.1, N3), (3.8, 9.1, 3.8, 2.75, N3),

    # ── Mounting hole GND ──
    (3.9, 0.85, 3.9, 1.0, NG), (3.9, 9.15, 3.9, 9.0, NG),
    (15.9, 0.85, 15.9, 1.0, NG), (15.9, 9.15, 15.9, 9.0, NG),
]

for t in local_routes:
    segments.append(seg(*t))

print(f"Total track segments: {len(segments)}, vias: {len(vias)}")

# ---------------------------------------------------------------------------
# Board outline: Widen to 16.0mm × 9.0mm (bounds: 0.5 to 16.5, 0.5 to 9.5)
# ---------------------------------------------------------------------------
outline = f"""\t(gr_line
\t\t(start 0.5 0.5)
\t\t(end 16.5 0.5)
\t\t(stroke (width 0.05) (type default))
\t\t(layer "Edge.Cuts")
\t\t(uuid "{make_uuid()}")
\t)
\t(gr_line
\t\t(start 16.5 0.5)
\t\t(end 16.5 9.5)
\t\t(stroke (width 0.05) (type default))
\t\t(layer "Edge.Cuts")
\t\t(uuid "{make_uuid()}")
\t)
\t(gr_line
\t\t(start 16.5 9.5)
\t\t(end 0.5 9.5)
\t\t(stroke (width 0.05) (type default))
\t\t(layer "Edge.Cuts")
\t\t(uuid "{make_uuid()}")
\t)
\t(gr_line
\t\t(start 0.5 9.5)
\t\t(end 0.5 0.5)
\t\t(stroke (width 0.05) (type default))
\t\t(layer "Edge.Cuts")
\t\t(uuid "{make_uuid()}")
\t)"""

# ---------------------------------------------------------------------------
# Net declarations
# ---------------------------------------------------------------------------
net_defs = ['\t(net 0 "")']
for i, name in enumerate(NET_NAMES):
    net_defs.append(f'\t(net {i+1} "{name}")')

# Zone templates matching 16.0mm width
zone_tmpl = lambda n, l: f"""\t(zone
\t\t(net {n})
\t\t(net_name "GND")
\t\t(layers "{l}")
\t\t(name "")
\t\t(hatch edge 0.5)
\t\t(connect_pads yes (clearance 0.0))
\t\t(min_thickness 0.2)
\t\t(filled_areas_thickness no)
\t\t(fill yes (thermal_gap 0.5) (thermal_bridge_width 0.5))
\t\t(polygon
\t\t\t(pts
\t\t\t\t(xy 0.5 0.5) (xy 16.5 0.5)
\t\t\t\t(xy 16.5 9.5) (xy 0.5 9.5)
\t\t\t)
\t\t)
\t\t(uuid "{make_uuid()}")
\t)"""

# Extract pre_fp and sections
first_fp_pos = orig.find('(footprint ')
pre_fp = orig[:first_fp_pos]

def extract_section(text, tag):
    depth = 0
    i = 0
    while i < len(text):
        if text[i] == '(':
            depth += 1
            if depth == 2:
                if text.startswith(f'({tag}', i):
                    content, _ = extract_s_expr(text, i-1)
                    return content
            i += 1
        elif text[i] == ')':
            depth -= 1
            i += 1
        else: i += 1
    return None

def ensure_tab(section):
    if section and not section.startswith('\t'):
        return '\t' + section
    return section

general = ensure_tab(extract_section(pre_fp, 'general'))
setup = ensure_tab(extract_section(pre_fp, 'setup'))
paper = extract_section(pre_fp, 'paper')
title_block = extract_section(pre_fp, 'title_block')
layers = ensure_tab(extract_section(pre_fp, 'layers'))
if paper: paper = ensure_tab(paper)
if title_block: title_block = ensure_tab(title_block)

# ---------------------------------------------------------------------------
# Assembly: Put together all footprints, segments, vias, outline
# ---------------------------------------------------------------------------
parts = [
    '(kicad_pcb',
    '\t(version 20241229)',
    '\t(generator "pcbnew")',
    '\t(generator_version "9.0")',
    general
]
if paper: parts.append(paper)
if title_block: parts.append(title_block)
parts.append(layers)
parts.append(setup)
parts.append('\n'.join(net_defs))
parts.append(outline)

# Footprints splitting (excluding original U1)
parts.append('\n'.join(footprints[:5])) # R5, R7, C1, R3, J2 (re-positioned J2)
parts.append(u1_footprint)              # New BNO085 centered at 8.0, 5.0
parts.append('\n'.join(footprints[5:])) # C3, J1, R1, R6, C2, R4, R9, R8
parts.append('\n'.join(segments))
parts.append('\n'.join(vias))
parts.append(zone_tmpl(NG, "B.Cu"))
parts.append(zone_tmpl(NG, "F.Cu"))
parts.append('\t(embedded_fonts no)')
parts.append(')')

clean_pcb = '\n'.join(parts)

# Verify parentheses depth balance
depth = 0
for i, ch in enumerate(clean_pcb):
    if ch == '(': depth += 1
    elif ch == ')': depth -= 1
    if depth < 0:
        print(f"ERROR: Negative paren depth at char {i}")
        sys.exit(1)

print(f"PCB assembly complete. Parens balanced. Written to {BOARD_PATH}")
with open(BOARD_PATH, 'w') as f:
    f.write(clean_pcb)

# ---------------------------------------------------------------------------
# STEP 2: Refill zones with pcbnew API
# ---------------------------------------------------------------------------
print("\n" + "="*60)
print("STEP 2: Fill copper zones via pcbnew API")
print("="*60)

board = pcbnew.LoadBoard(BOARD_PATH)
for z in board.Zones():
    z.UnFill()

zf = pcbnew.ZONE_FILLER(board)
zf.Fill(board.Zones())

filled_path = '/tmp/bno085_carrier_filled.kicad_pcb'
board.Save(filled_path)
print(f"Saved filled board to {filled_path}")

# ---------------------------------------------------------------------------
# STEP 3: Merge zone fills into clean source
# ---------------------------------------------------------------------------
print("\n" + "="*60)
print("STEP 3: Merge zone fills into source board")
print("="*60)

with open(filled_path, 'r') as f:
    filled_pcb = f.read()

fills_by_layer = {}
pos = 0
while True:
    pos = filled_pcb.find('(filled_polygon', pos)
    if pos == -1: break
    fp_text, end_pos = extract_s_expr(filled_pcb, pos)
    if fp_text:
        layer_m = re.search(r'\(layer\s+"([^"]+)"', fp_text)
        if layer_m:
            fills_by_layer[layer_m.group(1)] = fp_text
    pos = end_pos

merged = clean_pcb
for layer, fp_text in fills_by_layer.items():
    zone_start = 0
    while True:
        zone_start = merged.find('(zone', zone_start)
        if zone_start == -1: break
        zone_text, zone_end = extract_s_expr(merged, zone_start)
        
        layer_m = re.search(r'\(layers?\s+"([^"]+)"', zone_text)
        if not layer_m or layer_m.group(1) != layer:
            zone_start = zone_end
            continue
            
        if '(filled_polygon' in zone_text:
            fp_start = zone_text.find('(filled_polygon')
            fp_expr, _ = extract_s_expr(zone_text, fp_start)
            if fp_expr:
                zone_text = zone_text.replace(fp_expr, '')
                
        uuid_pos = zone_text.rfind('(uuid')
        new_zone = zone_text[:uuid_pos] + '\t\t' + fp_text + '\n\t\t' + zone_text[uuid_pos:]
        merged = merged[:zone_start] + new_zone + merged[zone_end:]
        print(f"Merged fill for layer {layer}")
        break

with open(BOARD_PATH, 'w') as f:
    f.write(merged)
print(f"Written merged file to {BOARD_PATH}")

# ---------------------------------------------------------------------------
# STEP 4: Export Gerbers + Drill
# ---------------------------------------------------------------------------
print("\n" + "="*60)
print("STEP 4: Export Gerbers + drill")
print("="*60)

os.makedirs(FAB_DIR, exist_ok=True)
subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "-o", FAB_DIR, BOARD_PATH])
subprocess.run(["kicad-cli", "pcb", "export", "drill", "-o", FAB_DIR, BOARD_PATH])

print("\nDone! PCB with straight FFC entry/exits generated.")
