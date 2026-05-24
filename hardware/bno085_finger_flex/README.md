# BNO085 Finger Flex Hardware Source

This directory is the source package for the single-finger flexible IMU strip.
It replaces the earlier per-joint rigid carrier approach for the first
wearable prototype.

## Architecture

- One 2-layer PI FPC per finger.
- One 14-pin 0.5 mm proximal FPC connector/tail.
- Four stiffened sensor islands on the FPC:
  - `U0`: hand/back reference IMU
  - `U1`: proximal phalanx IMU
  - `U2`: middle phalanx IMU
  - `U3`: distal phalanx IMU
- Bend zones carry only traces. They must contain no components, pads, vias, or
  copper pours that make the flex locally stiff.

## 14P Finger Connector Pinout

| Pin | Net | Direction | Notes |
|---:|---|---|---|
| 1 | `3V3` | power | Shared 3.3 V rail |
| 2 | `GND` | power | Shared return |
| 3 | `SPI_SCK` | MCU to IMU | Shared SPI clock |
| 4 | `SPI_MOSI` | MCU to IMU | Shared SPI MOSI |
| 5 | `SPI_MISO` | IMU to MCU | Shared MISO through per-IMU 1 k series resistors |
| 6 | `RST` | MCU to IMU | Shared reset |
| 7 | `CS0` | MCU to U0 | Unique chip select |
| 8 | `CS1` | MCU to U1 | Unique chip select |
| 9 | `CS2` | MCU to U2 | Unique chip select |
| 10 | `CS3` | MCU to U3 | Unique chip select |
| 11 | `INT0` | U0 to MCU | BNO085 `H_INTN`, active low |
| 12 | `INT1` | U1 to MCU | BNO085 `H_INTN`, active low |
| 13 | `INT2` | U2 to MCU | BNO085 `H_INTN`, active low |
| 14 | `INT3` | U3 to MCU | BNO085 `H_INTN`, active low |

## BNO085 Island Net Rules

Use the local `BNO085_SIP_LGA-28_5.2x3.8mm_P0.5mm` footprint pad names as the
source of truth, then verify against the exact purchased BNO085 SIP datasheet
before ordering.

| BNO085 pad name | Net |
|---|---|
| `VIN` | `3V3` |
| `CAP` | local `CAP_Ux`, 0.1 uF to `GND` within 2 mm |
| `PS0` | `3V3` for SPI mode |
| `PS1` | `3V3` for SPI mode |
| `BOOT` / `BOOTN` | pull high to `3V3`; do not tie low in normal operation |
| `RST` | shared `RST` |
| `SCK` | `SPI_SCK` |
| `MOSI` | `SPI_MOSI` |
| `MISO` | local `MISO_Ux` through 1 k to shared `SPI_MISO` |
| `CS` / `WAKE/CS` | matching `CSx` |
| `HINT` / `H_INTN` | matching `INTx` |
| all `GND` pads | `GND` |
| `TX`, `RX` | no-connect for SPI prototype |

## Layout Constraints

- Keep each sensor island stiffened under and around the BNO085 and passives.
- Do not place copper, vias, pads, or silkscreen text in dynamic bend zones.
- Route `SPI_SCK` with continuous ground reference where possible.
- Keep `CAP_Ux` capacitor closest to the BNO085 `CAP` pad.
- Place the MISO series resistor on each island near the BNO085 MISO pad.
- Add visible axis arrows and island IDs on silkscreen or coverlay openings.
- Add at least one fiducial near each populated FPC unit when using SMT panel
  assembly.

Detailed layout gates live in `fpc_layout_requirements.csv`. Fill
`mechanical_measurements_template.csv` before drawing the final outline and bend
keepouts.

## Fabrication Defaults

- FPC: 2-layer PI, ENIG, coverlay, local stiffeners at sensor islands.
- Proximal connector/tail: 14-pin, 0.5 mm pitch.
- Panel: 5 mm border, tooling holes, and per-unit fiducials for SMT.
- Adhesive: optional backing tape only in non-bend zones.

## Status

This directory is ready as an electrical/mechanical source package, not as a
fabrication output. Create the KiCad flex PCB from these constraints, then run
KiCad ERC/DRC and JLC DFM before ordering.

Use `fabrication_release_manifest.csv` as the release checklist for the files
that must exist before sending the flex to fabrication.
