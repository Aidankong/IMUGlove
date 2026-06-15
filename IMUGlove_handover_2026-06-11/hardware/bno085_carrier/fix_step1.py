#!/usr/bin/env python3
"""Step 1: Create nets and save."""
import sys, os
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import pcbnew

BOARD_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb"
ORIG_PATH = "/home/luxsan_aard/LuxGlove/hardware/bno085_carrier/bno085_carrier.kicad_pcb.original"

os.system(f"cp {ORIG_PATH} {BOARD_PATH}")
board = pcbnew.LoadBoard(BOARD_PATH)

# Delete tracks
for t in list(board.GetTracks()):
    board.Remove(t)
for z in list(board.Zones()):
    board.Remove(z)

# Create nets
NET_NAMES = ["3V3","GND","SPI_SCK","SPI_MOSI","SPI_MISO","RST","CS0","CS1","CS2","CS3","CAP_LOCAL","COMMON_CS"]
for name in NET_NAMES:
    net_item = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net_item)
    print(f"Created net '{name}' code={net_item.GetNetCode()}")

board.Save(BOARD_PATH)
print(f"Saved {BOARD_PATH}")
