# Finger Interface Board Hardware Source

This board is the rigid proximal adapter for one BNO085 finger-flex strip. It
keeps the bulky connector, pull-ups, power entry, and test points off the moving
finger joints.

## Required Interfaces

### Finger FPC Connector

Use a 14-pin 0.5 mm FPC connector matching `../bno085_finger_flex/`.

| Pin | Net |
|---:|---|
| 1 | `3V3` |
| 2 | `GND` |
| 3 | `SPI_SCK` |
| 4 | `SPI_MOSI` |
| 5 | `SPI_MISO` |
| 6 | `RST` |
| 7 | `CS0` |
| 8 | `CS1` |
| 9 | `CS2` |
| 10 | `CS3` |
| 11 | `INT0` |
| 12 | `INT1` |
| 13 | `INT2` |
| 14 | `INT3` |

### MCU Header

Expose the same nets on a debug-friendly header for STM32 validation:

- `3V3`
- `GND`
- `SPI_SCK`
- `SPI_MOSI`
- `SPI_MISO`
- `RST`
- `CS0..CS3`
- `INT0..INT3`

Do not put GPIO expanders in v1. CS and INT timing should remain direct.

## Pull-Ups and Test Points

- Add 10 k pull-ups from `CS0..CS3` to `3V3`.
- Add one 10 k pull-up from `RST` to `3V3` unless the MCU board already
  provides a guaranteed reset pull-up.
- Provide labeled test points for `3V3`, `GND`, `SPI_SCK`, `SPI_MISO`,
  `SPI_MOSI`, `RST`, each `CSx`, and each `INTx`.

Use `interface_test_points.csv` as the exact test point source of truth.

## ESP32-S3 Expansion

Reserve a secondary header footprint or unpopulated pads for a future ESP32-S3
main board. The v1 adapter does not need USB, Wi-Fi, battery, or charging.

## Status

This directory is a source package for the adapter board. Create KiCad schematic
and PCB files from these constraints, then run ERC/DRC before fabrication.

Use `fabrication_release_manifest.csv` as the release checklist for the files
that must exist before sending the interface board to fabrication.
