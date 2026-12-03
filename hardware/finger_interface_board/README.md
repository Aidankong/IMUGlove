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

### ESP32-S3 Host Header

Expose the same nets on a debug-friendly header for the current ESP32-S3 N16R8
prototype:

| Net | ESP32-S3 pin |
|---|---|
| `3V3` | external 3.3 V IMU rail |
| `GND` | `GND` |
| `SPI_SCK` | `GPIO12` / `IO12` |
| `SPI_MOSI` | `GPIO11` / `IO11` |
| `SPI_MISO` | `GPIO13` / `IO13` |
| `RST` | `GPIO18` / `IO18` |
| `CS0` | `GPIO10` / `IO10` |
| `CS1` | `GPIO9` / `IO9` |
| `CS2` | `GPIO8` / `IO8` |
| `CS3` | `GPIO7` / `IO7` |
| `INT0` | `GPIO4` / `IO4` |
| `INT1` | `GPIO5` / `IO5` |
| `INT2` | `GPIO6` / `IO6` |
| `INT3` | `GPIO15` / `IO15` |

Keep ESP32-S3, the 3.3 V IMU rail, and any debug adapter on common ground.
Power the IMU strip from a dedicated 3.3 V rail; do not feed 5 V into the FPC.

### STM32 Compatibility Header

Expose the same nets on an optional debug-friendly header for STM32 validation:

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

ESP32-S3 is now the v1 host target. The adapter does not include USB, Wi-Fi,
battery charging, or voltage regulation; those stay on the ESP32-S3 development
board or the external power module for the first article.

## Status

This directory is a source package for the adapter board. The KiCad schematic
has been redrawn for readability and now uses separate FPC, ESP32-S3, and STM32
connector symbols. The PCB file is still an unrouted mechanical skeleton with no
footprints, copper segments, or vias, and must not be sent to fabrication.

Before ordering, place the FPC connector, ESP32/STM32 headers, passives, and
test points, route the board, then run ERC/DRC before fabrication.

Use `fabrication_release_manifest.csv` as the release checklist for the files
that must exist before sending the interface board to fabrication.
