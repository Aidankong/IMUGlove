#!/usr/bin/env python3
"""Fix BNO085 carrier PCB using pcbnew API with incremental saves."""

import sys, os
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"
ORIG_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb.original"

F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu
Edge_Cuts = pcbnew.Edge_Cuts

def mm2nm(mm_val):
    return int(mm_val * 1e6)

def add_track(board, x1, y1, x2, y2, net_code, width=0.15):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pcbnew.VECTOR2I(mm2nm(x1), mm2nm(y1)))
    track.SetEnd(pcbnew.VECTOR2I(mm2nm(x2), mm2nm(y2)))
    track.SetLayer(F_Cu)
    track.SetWidth(mm2nm(width))
    board.Add(track)
    track.SetNetCode(net_code)

# ---------------------------------------------------------------------------
# Restore original
# ---------------------------------------------------------------------------
os.system(f"cp {ORIG_PATH} {BOARD_PATH}")

# ---------------------------------------------------------------------------
# Step 1: Load, delete tracks, create nets, save
# ---------------------------------------------------------------------------
board = pcbnew.LoadBoard(BOARD_PATH)
print("Step 1: Setup nets")

# Remove tracks
for t in list(board.GetTracks()):
    board.Remove(t)

# Remove zones
for z in list(board.Zones()):
    board.Remove(z)

# Create all nets
NET_NAMES = [
    "3V3", "GND", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "RST",
    "CS0", "CS1", "CS2", "CS3", "CAP_LOCAL", "COMMON_CS"
]
nets = {}
for name in NET_NAMES:
    net_item = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net_item)
    nets[name] = net_item.GetNetCode()

print(f"  Created {len(nets)} nets")
for name, code in nets.items():
    print(f"    '{name}' code={code}")

board.Save(BOARD_PATH)
print("  Saved")

# ---------------------------------------------------------------------------
# Step 2: Reload, add all tracks, save
# ---------------------------------------------------------------------------
board2 = pcbnew.LoadBoard(BOARD_PATH)
ni2 = board2.GetNetInfo()
print(f"\nStep 2: Adding tracks to board with {ni2.GetNetCount()} nets")

# Re-find net codes
net_codes = {}
for i in range(ni2.GetNetCount()):
    name = ni2.GetNetItem(i).GetNetname()
    net_codes[name] = i
print(f"  Net codes: {net_codes}")

N3V3 = net_codes["3V3"]
NGND = net_codes["GND"]
NSCK = net_codes["SPI_SCK"]
NMOSI = net_codes["SPI_MOSI"]
NMISO = net_codes["SPI_MISO"]
NRST = net_codes["RST"]
NCS0 = net_codes["CS0"]
NCS1 = net_codes["CS1"]
NCS2 = net_codes["CS2"]
NCS3 = net_codes["CS3"]
NCAP = net_codes["CAP_LOCAL"]
NCOMCS = net_codes["COMMON_CS"]

# FPC pass-through buses
J1_X, J2_X = 0.65, 10.65
add_track(board2, J1_X, 7.25, J2_X, 7.25, N3V3, 0.3)
add_track(board2, J1_X, 6.75, J2_X, 6.75, NGND, 0.3)
add_track(board2, J1_X, 6.25, J2_X, 6.25, NSCK)
add_track(board2, J1_X, 5.75, J2_X, 5.75, NMOSI)
add_track(board2, J1_X, 5.25, J2_X, 5.25, NMISO)
add_track(board2, J1_X, 4.75, J2_X, 4.75, NRST)
add_track(board2, J1_X, 4.25, J2_X, 4.25, NCS0)
add_track(board2, J1_X, 3.75, J2_X, 3.75, NCS1)
add_track(board2, J1_X, 3.25, J2_X, 3.25, NCS2)
add_track(board2, J1_X, 2.75, J2_X, 2.75, NCS3)

# 3V3 branches
add_track(board2, J1_X, 7.25, 5.52, 7.25, N3V3)
add_track(board2, 5.52, 7.25, 5.52, 3.0, N3V3)
add_track(board2, 5.52, 7.25, 7.02, 7.25, N3V3)
add_track(board2, 7.02, 7.25, 7.02, 3.0, N3V3)
add_track(board2, 7.02, 7.25, 6.49, 7.25, N3V3)
add_track(board2, 6.49, 7.25, 6.49, 8.0, N3V3)
add_track(board2, 6.49, 7.25, 8.49, 7.25, N3V3)
add_track(board2, 8.49, 7.25, 8.49, 4.0, N3V3)
add_track(board2, 8.49, 7.25, 7.49, 7.25, N3V3)
add_track(board2, 7.49, 7.25, 7.49, 4.0, N3V3)
add_track(board2, 6.75, 4.0, 6.75, 7.25, N3V3)  # VIN

# SPI
add_track(board2, J1_X, 6.25, 4.0, 6.25, NSCK)
add_track(board2, 4.0, 6.25, 4.0, 5.0, NSCK)
add_track(board2, 4.0, 5.0, 7.75, 5.0, NSCK)
add_track(board2, J1_X, 5.75, 4.5, 5.75, NMOSI)
add_track(board2, 4.5, 5.75, 4.5, 5.0, NMOSI)
add_track(board2, 4.5, 5.0, 7.25, 5.0, NMOSI)
add_track(board2, J1_X, 5.25, 4.49, 5.25, NMISO)
add_track(board2, 4.49, 5.25, 4.49, 5.0, NMISO)
add_track(board2, 5.51, 5.0, 6.75, 5.0, NMISO)

# RST
add_track(board2, 7.51, 8.0, 7.51, 4.5, NRST)
add_track(board2, 7.51, 4.5, 7.25, 4.5, NRST)
add_track(board2, J1_X, 4.75, 7.25, 4.75, NRST)
add_track(board2, 7.25, 4.75, 7.25, 4.5, NRST)

# PS0/PS1
add_track(board2, 9.51, 4.0, 8.25, 4.0, N3V3)
add_track(board2, 8.51, 4.0, 7.75, 4.0, N3V3)

# CS selection
add_track(board2, J1_X, 4.25, 5.49, 4.25, NCS0)
add_track(board2, 5.49, 4.25, 5.49, 4.5, NCS0)
add_track(board2, J1_X, 3.75, 5.49, 3.75, NCS1)
add_track(board2, 5.49, 3.75, 5.49, 8.0, NCS1)
add_track(board2, J1_X, 3.25, 8.49, 3.25, NCS2)
add_track(board2, 8.49, 3.25, 8.49, 8.0, NCS2)
add_track(board2, J1_X, 2.75, 7.49, 2.75, NCS3)
add_track(board2, 7.49, 2.75, 7.49, 8.0, NCS3)
# Common CS node
add_track(board2, 6.51, 4.5, 6.51, 5.5, NCOMCS)
add_track(board2, 6.51, 5.5, 7.75, 5.5, NCOMCS)
add_track(board2, 6.51, 8.0, 6.51, 5.5, NCOMCS)
add_track(board2, 8.51, 8.0, 8.51, 7.0, NCOMCS)
add_track(board2, 8.51, 7.0, 6.51, 7.0, NCOMCS)
add_track(board2, 6.51, 7.0, 6.51, 5.5, NCOMCS)
add_track(board2, 9.51, 8.0, 9.51, 7.5, NCOMCS)
add_track(board2, 9.51, 7.5, 8.51, 7.5, NCOMCS)
add_track(board2, 8.51, 7.5, 8.51, 7.0, NCOMCS)

# BOOT
add_track(board2, 7.75, 4.5, 7.75, 3.5, NGND)
add_track(board2, 7.75, 3.5, 8.25, 3.5, NGND)

# CAP
add_track(board2, 7.25, 3.5, 7.25, 3.0, NCAP)
add_track(board2, 7.25, 3.0, 8.52, 3.0, NCAP)

# GND
add_track(board2, J1_X, 6.75, 6.75, 6.75, NGND)
add_track(board2, 6.75, 6.75, 6.75, 3.5, NGND)
add_track(board2, 6.75, 3.5, 8.25, 3.5, NGND)
add_track(board2, 7.25, 4.0, 6.75, 4.0, NGND)
add_track(board2, 6.75, 4.0, 6.75, 3.5, NGND)
add_track(board2, 6.75, 4.5, 6.75, 4.0, NGND)
add_track(board2, 8.25, 4.5, 8.25, 3.5, NGND)
add_track(board2, 8.25, 5.0, 8.25, 4.5, NGND)
add_track(board2, 7.25, 5.5, 8.25, 5.5, NGND)
add_track(board2, 8.25, 5.5, 8.25, 6.5, NGND)
add_track(board2, 8.25, 6.5, 6.75, 6.5, NGND)
add_track(board2, 6.75, 6.5, 6.75, 6.0, NGND)
add_track(board2, 7.25, 6.0, 6.75, 6.0, NGND)
add_track(board2, 7.75, 6.0, 6.75, 6.0, NGND)
add_track(board2, 6.48, 3.0, 6.75, 3.0, NGND)
add_track(board2, 6.75, 3.0, 6.75, 3.5, NGND)
add_track(board2, 7.98, 3.0, 8.25, 3.0, NGND)
add_track(board2, 8.25, 3.0, 8.25, 3.5, NGND)
add_track(board2, 9.48, 3.0, 8.25, 3.0, NGND)
add_track(board2, 3.9, 0.85, 3.9, 1.0, NGND)
add_track(board2, 3.9, 9.15, 3.9, 9.0, NGND)
add_track(board2, 13.9, 0.85, 13.9, 1.0, NGND)
add_track(board2, 13.9, 9.15, 13.9, 9.0, NGND)

print(f"  Added tracks, saving...")
board2.Save(BOARD_PATH)
print("  Saved")

# ---------------------------------------------------------------------------
# Step 3: Reload, verify
# ---------------------------------------------------------------------------
board3 = pcbnew.LoadBoard(BOARD_PATH)
ni3 = board3.GetNetInfo()
print(f"\nStep 3: Verification")
print(f"  Nets: {ni3.GetNetCount()}")
for i in range(ni3.GetNetCount()):
    print(f"    Net {i}: '{ni3.GetNetItem(i).GetNetname()}'")

tracks3 = list(board3.GetTracks())
print(f"  Tracks: {len(tracks3)}")

net_counts = {}
for t in tracks3:
    code = t.GetNetCode()
    net_counts[code] = net_counts.get(code, 0) + 1

for code in sorted(net_counts.keys()):
    name = ni3.GetNetItem(code).GetNetname() if code < ni3.GetNetCount() else "?"
    print(f"    Net {code} '{name}': {net_counts[code]} segments")

print("\nDone!")
