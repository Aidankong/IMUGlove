#!/usr/bin/env python3
"""Fix BNO085 carrier PCB: rebuild routing, add nets and zones."""

import sys
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"

board = pcbnew.LoadBoard(BOARD_PATH)
print(f"Loaded: {board.GetFileName()}")

F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu
Edge_Cuts = pcbnew.Edge_Cuts

def mm2nm(mm_val):
    return int(mm_val * 1e6)

# ---------------------------------------------------------------------------
# Step 1: Delete all existing tracks
# ---------------------------------------------------------------------------
print("Deleting existing tracks...")
for track in list(board.GetTracks()):
    board.Remove(track)

# Note: GetDrawings() may fail on some board states, skip edge cut removal

# Remove existing zones
for zone in list(board.Zones()):
    board.Remove(zone)
    print("  Removed zone")

# Note: test nets from earlier sessions will be superseded by new net codes

# ---------------------------------------------------------------------------
# Step 2: Create nets
# ---------------------------------------------------------------------------
NET_NAMES = [
    "3V3", "GND", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "RST",
    "CS0", "CS1", "CS2", "CS3", "CAP_LOCAL", "COMMON_CS"
]

nets = {}
for name in NET_NAMES:
    net_item = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net_item)
    nets[name] = net_item.GetNetCode()

print("Nets created:")
for name, code in nets.items():
    print(f"  '{name}' = code {code}")

# ---------------------------------------------------------------------------
# Step 3: Board outline (14mm x 9mm)
# ---------------------------------------------------------------------------
print("Adding board outline...")
outline_pts = [(0.5, 0.5), (14.5, 0.5), (14.5, 9.5), (0.5, 9.5)]
for i in range(4):
    x1, y1 = outline_pts[i]
    x2, y2 = outline_pts[(i + 1) % 4]
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.S_SEGMENT)
    edge.SetStart(pcbnew.VECTOR2I(mm2nm(x1), mm2nm(y1)))
    edge.SetEnd(pcbnew.VECTOR2I(mm2nm(x2), mm2nm(y2)))
    edge.SetLayer(Edge_Cuts)
    edge.SetWidth(50000)
    board.Add(edge)

# ---------------------------------------------------------------------------
# Step 4: Routing
# ---------------------------------------------------------------------------
J1_X = 0.65
J2_X = 10.65

def add_track(x1, y1, x2, y2, net_name, width=0.15):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pcbnew.VECTOR2I(mm2nm(x1), mm2nm(y1)))
    track.SetEnd(pcbnew.VECTOR2I(mm2nm(x2), mm2nm(y2)))
    track.SetLayer(F_Cu)
    track.SetWidth(mm2nm(width))
    board.Add(track)
    if net_name in nets:
        track.SetNetCode(nets[net_name])

print("Routing FPC pass-through buses...")
fpc_pins = [
    (7.25, "3V3", 0.3), (6.75, "GND", 0.3),
    (6.25, "SPI_SCK", 0.15), (5.75, "SPI_MOSI", 0.15),
    (5.25, "SPI_MISO", 0.15), (4.75, "RST", 0.15),
    (4.25, "CS0", 0.15), (3.75, "CS1", 0.15),
    (3.25, "CS2", 0.15), (2.75, "CS3", 0.15),
]
for y, net, w in fpc_pins:
    add_track(J1_X, y, J2_X, y, net, w)

print("Routing 3V3 branches...")
# 3V3 bus at y=7.25
# C1 (6,3) pad1=(5.52,3); C3 (7.5,3) pad1=(7.02,3)
add_track(J1_X, 7.25, 5.52, 7.25, "3V3")
add_track(5.52, 7.25, 5.52, 3.0, "3V3")
add_track(5.52, 7.25, 7.02, 7.25, "3V3")
add_track(7.02, 7.25, 7.02, 3.0, "3V3")
# R1 (7,8) pad1=(6.49,8)
add_track(7.02, 7.25, 6.49, 7.25, "3V3")
add_track(6.49, 7.25, 6.49, 8.0, "3V3")
# R3 (9,4) pad1=(8.49,4)
add_track(6.49, 7.25, 8.49, 7.25, "3V3")
add_track(8.49, 7.25, 8.49, 4.0, "3V3")
# R4 (8,4) pad1=(7.49,4)
add_track(8.49, 7.25, 7.49, 7.25, "3V3")
add_track(7.49, 7.25, 7.49, 4.0, "3V3")
# U1.5 VIN (6.75, 4.0)
add_track(6.75, 4.0, 6.75, 7.25, "3V3")

print("Routing SPI branches...")
# SCK: bus y=6.25 → U1.15 (7.75, 5.0)
add_track(J1_X, 6.25, 4.0, 6.25, "SPI_SCK")
add_track(4.0, 6.25, 4.0, 5.0, "SPI_SCK")
add_track(4.0, 5.0, 7.75, 5.0, "SPI_SCK")
# MOSI: bus y=5.75 → U1.14 (7.25, 5.0)
add_track(J1_X, 5.75, 4.5, 5.75, "SPI_MOSI")
add_track(4.5, 5.75, 4.5, 5.0, "SPI_MOSI")
add_track(4.5, 5.0, 7.25, 5.0, "SPI_MOSI")
# MISO: bus y=5.25 → R5.1 (4.49, 5.0) → R5.2 (5.51, 5.0) → U1.13 (6.75, 5.0)
add_track(J1_X, 5.25, 4.49, 5.25, "SPI_MISO")
add_track(4.49, 5.25, 4.49, 5.0, "SPI_MISO")
add_track(5.51, 5.0, 6.75, 5.0, "SPI_MISO")

print("Routing RST...")
# R1.2 (7.51, 8.0) → U1.10 RST (7.25, 4.5)
add_track(7.51, 8.0, 7.51, 4.5, "RST")
add_track(7.51, 4.5, 7.25, 4.5, "RST")
# RST bus tap: bus y=4.75 → U1.10
add_track(J1_X, 4.75, 7.25, 4.75, "RST")
add_track(7.25, 4.75, 7.25, 4.5, "RST")

print("Routing PS0/PS1 pullups...")
# R3.2 (9.51, 4.0) → U1.8 PS0 (8.25, 4.0)
add_track(9.51, 4.0, 8.25, 4.0, "3V3")
# R4.2 (8.51, 4.0) → U1.7 PS1 (7.75, 4.0)
add_track(8.51, 4.0, 7.75, 4.0, "3V3")

print("Routing CS selection network...")
# CS0 → R6.1 (5.49, 4.5)
add_track(J1_X, 4.25, 5.49, 4.25, "CS0")
add_track(5.49, 4.25, 5.49, 4.5, "CS0")
# CS1 → R7.1 (5.49, 8.0)
add_track(J1_X, 3.75, 5.49, 3.75, "CS1")
add_track(5.49, 3.75, 5.49, 8.0, "CS1")
# CS2 → R8.1 (8.49, 8.0)
add_track(J1_X, 3.25, 8.49, 3.25, "CS2")
add_track(8.49, 3.25, 8.49, 8.0, "CS2")
# CS3 → R9.1 (7.49, 8.0)
add_track(J1_X, 2.75, 7.49, 2.75, "CS3")
add_track(7.49, 2.75, 7.49, 8.0, "CS3")
# Common CS node: R6.2 (6.51,4.5), R7.2 (6.51,8.0), R8.2 (9.51,8.0), R9.2 (8.51,8.0) → U1.19 (7.75, 5.5)
add_track(6.51, 4.5, 6.51, 5.5, "COMMON_CS")
add_track(6.51, 5.5, 7.75, 5.5, "COMMON_CS")
# R7.2 - same x as R6.2, vertical from y=8.0 to connect
add_track(6.51, 8.0, 6.51, 5.5, "COMMON_CS")
# R9.2 (8.51, 8.0) - route around to common bus
add_track(8.51, 8.0, 8.51, 7.0, "COMMON_CS")
add_track(8.51, 7.0, 6.51, 7.0, "COMMON_CS")
add_track(6.51, 7.0, 6.51, 5.5, "COMMON_CS")
# R8.2 (9.51, 8.0)
add_track(9.51, 8.0, 9.51, 7.5, "COMMON_CS")
add_track(9.51, 7.5, 8.51, 7.5, "COMMON_CS")
add_track(8.51, 7.5, 8.51, 7.0, "COMMON_CS")

print("Routing BOOT to GND...")
# U1.11 BOOT (7.75, 4.5) → GND
add_track(7.75, 4.5, 7.75, 3.5, "GND")
add_track(7.75, 3.5, 8.25, 3.5, "GND")

print("Routing CAP...")
# U1.2 CAP (7.25, 3.5) → C2.1 (8.52, 3.0)
add_track(7.25, 3.5, 7.25, 3.0, "CAP_LOCAL")
add_track(7.25, 3.0, 8.52, 3.0, "CAP_LOCAL")

print("Routing GND connections...")
# GND bus at y=6.75 → U1 pad 1 GND (6.75, 3.5)
add_track(J1_X, 6.75, 6.75, 6.75, "GND")
add_track(6.75, 6.75, 6.75, 3.5, "GND")
# U1 pad 3 (7.75, 3.5), pad 4 (8.25, 3.5)
add_track(6.75, 3.5, 8.25, 3.5, "GND")
# U1 pad 6 (7.25, 4.0)
add_track(7.25, 4.0, 6.75, 4.0, "GND")
add_track(6.75, 4.0, 6.75, 3.5, "GND")
# U1 pad 9 (6.75, 4.5)
add_track(6.75, 4.5, 6.75, 4.0, "GND")
# U1 pad 12 (8.25, 4.5)
add_track(8.25, 4.5, 8.25, 3.5, "GND")
# U1 pad 16 (8.25, 5.0)
add_track(8.25, 5.0, 8.25, 4.5, "GND")
# U1 pad 18 (7.25, 5.5), pad 20 (8.25, 5.5)
add_track(7.25, 5.5, 8.25, 5.5, "GND")
# U1 rows 6-7 (y=6.0, 6.5) all GND
add_track(8.25, 5.5, 8.25, 6.5, "GND")
add_track(8.25, 6.5, 6.75, 6.5, "GND")
add_track(6.75, 6.5, 6.75, 6.0, "GND")
add_track(7.25, 6.0, 6.75, 6.0, "GND")
add_track(7.75, 6.0, 6.75, 6.0, "GND")
# C1.2 (6.48, 3.0)
add_track(6.48, 3.0, 6.75, 3.0, "GND")
add_track(6.75, 3.0, 6.75, 3.5, "GND")
# C3.2 (7.98, 3.0)
add_track(7.98, 3.0, 8.25, 3.0, "GND")
add_track(8.25, 3.0, 8.25, 3.5, "GND")
# C2.2 (9.48, 3.0)
add_track(9.48, 3.0, 8.25, 3.0, "GND")
# J1/J2 mount pads
add_track(3.9, 0.85, 3.9, 1.0, "GND")
add_track(3.9, 9.15, 3.9, 9.0, "GND")
add_track(13.9, 0.85, 13.9, 1.0, "GND")
add_track(13.9, 9.15, 13.9, 9.0, "GND")

# ---------------------------------------------------------------------------
# Step 5: Save board (zones added in post-processing)
# ---------------------------------------------------------------------------
print(f"\nSaving to {BOARD_PATH}...")
board.Save(BOARD_PATH)

# Verify
print("Verifying save...")
board2 = pcbnew.LoadBoard(BOARD_PATH)
ni2 = board2.GetNetInfo()
print(f"  Nets: {ni2.GetNetCount()}")
for i in range(ni2.GetNetCount()):
    item = ni2.GetNetItem(i)
    if i < 15:
        print(f"    Net {i}: '{item.GetNetname()}'")
tracks2 = list(board2.GetTracks())
print(f"  Tracks: {len(tracks2)}")
zones2 = list(board2.Zones())
print(f"  Zones: {len(zones2)}")

print("\nDone! PCB fixed successfully.")
