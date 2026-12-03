#!/usr/bin/env python3
"""Fix BNO085 carrier PCB: load S-expr board with correct nets, rebuild tracks via API."""
import sys, os
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"

F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu

def mm2nm(mm_val):
    return int(mm_val * 1e6)

def add_track(board, x1, y1, x2, y2, net_code, width=0.15):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pcbnew.VECTOR2I(mm2nm(x1), mm2nm(y1)))
    track.SetEnd(pcbnew.VECTOR2I(mm2nm(x2), mm2nm(y2)))
    track.SetLayer(F_Cu)
    track.SetWidth(mm2nm(width))
    track.SetNetCode(net_code)
    board.Add(track)

def add_zone(board, net_code, layer, polygon_xy):
    """Add a copper pour zone. polygon_xy: list of (x,y) in mm."""
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNetCode(net_code)
    zone.SetMinThickness(mm2nm(0.2))
    zone.SetHatchStyle(pcbnew.ZONE_HATCH_STYLE_EDGE)
    zone.SetHatchGap(mm2nm(0.5))
    zone.SetThermalReliefGap(mm2nm(0.5))
    zone.SetThermalReliefBridgeWidth(mm2nm(0.5))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)

    outline = zone.Outline()
    outline.NewOutline()
    for x, y in polygon_xy:
        outline.Append(mm2nm(x), mm2nm(y))

    board.Add(zone)
    zone.SetIsFilled(True)

# Load the board (nets are correct via S-expression)
board = pcbnew.LoadBoard(BOARD_PATH)
ni = board.GetNetInfo()
print(f"Loaded board with {ni.GetNetCount()} nets")

# Get net codes
net_codes = {}
for i in range(ni.GetNetCount()):
    name = ni.GetNetItem(i).GetNetname()
    if name:
        net_codes[name] = i
print(f"Nets: {net_codes}")

N = net_codes

# Delete all existing tracks
for t in list(board.GetTracks()):
    board.Remove(t)

# Delete all existing zones
for z in list(board.Zones()):
    board.Remove(z)

print("Removed old tracks and zones")

# ===== Add all tracks =====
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
# J1/J2 mount pads to GND
add_track(board, 3.9, 0.85, 3.9, 1.0, N["GND"])
add_track(board, 3.9, 9.15, 3.9, 9.0, N["GND"])
add_track(board, 13.9, 0.85, 13.9, 1.0, N["GND"])
add_track(board, 13.9, 9.15, 13.9, 9.0, N["GND"])

print(f"Added all tracks")

# ===== Add copper zones =====
# Bottom GND pour
add_zone(board, N["GND"], B_Cu, [(0.5, 0.5), (14.5, 0.5), (14.5, 9.5), (0.5, 9.5)])
# Top GND pour
add_zone(board, N["GND"], F_Cu, [(0.5, 0.5), (14.5, 0.5), (14.5, 9.5), (0.5, 9.5)])

print(f"Added zones")

# Save
board.Save(BOARD_PATH)
print(f"Saved {BOARD_PATH}")

# ===== Verify =====
board_v = pcbnew.LoadBoard(BOARD_PATH)
ni_v = board_v.GetNetInfo()
tracks_v = list(board_v.GetTracks())
zones_v = list(board_v.Zones())

print(f"\nVerification:")
print(f"  Nets: {ni_v.GetNetCount()}")
for i in range(ni_v.GetNetCount()):
    print(f"    Net {i}: '{ni_v.GetNetItem(i).GetNetname()}'")

print(f"  Tracks: {len(tracks_v)}")
print(f"  Zones: {len(zones_v)}")

# Net distribution
net_counts = {}
for t in tracks_v:
    code = t.GetNetCode()
    net_counts[code] = net_counts.get(code, 0) + 1

print(f"\n  Net distribution:")
for code in sorted(net_counts.keys()):
    name = ni_v.GetNetItem(code).GetNetname() if code < ni_v.GetNetCount() else "?"
    print(f"    Net {code} '{name}': {net_counts[code]} tracks")

print("\nDone!")
