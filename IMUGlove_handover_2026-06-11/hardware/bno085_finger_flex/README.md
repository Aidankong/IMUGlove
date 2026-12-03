# BNO085 Finger Flex Hardware Source

This directory is the source package for the single-finger flexible IMU strip.
For V1 it uses a hybrid construction: one main finger FPC plus four small
standard-process rigid BNO085 sensor islands.

## Architecture

- One 2-layer PI main FPC per finger.
- One 14-pin 0.5 mm proximal FPC connector/tail.
- Four 8-signal rigid-island landing patterns on the FPC:
  - `U0`: hand/back reference IMU
  - `U1`: proximal phalanx IMU
  - `U2`: middle phalanx IMU
  - `U3`: distal phalanx IMU
- Four reusable rigid BNO085 sensor islands defined in
  `../bno085_rigid_island/`.
- Bend zones carry only traces. They must contain no components, pads, vias, or
  copper pours that make the flex locally stiff.

## V1 Mechanical Reference

The first article targets an adult medium index finger rather than a
user-specific fit. These values are the KiCad layout source of truth until a
measured wearer-specific table replaces them:

| ID | Meaning | Value |
|---|---:|---:|
| `M0` | Proximal FPC exit to `U0` center | 20 mm |
| `M1` | `U0` center to `U1` center | 32 mm |
| `M2` | `U1` center to `U2` center | 22.5 mm |
| `M3` | `U2` center to `U3` center | 23 mm |
| `M4` | MCP dynamic bend keepout width | 16 mm |
| `M5` | PIP dynamic bend keepout width | 12 mm |
| `M6` | DIP dynamic bend keepout width | 10 mm |
| `M7` | Proximal strain relief length | 15 mm |
| `M8` | Main comfortable FPC strip width | 8.5 mm |
| `M9` | Maximum stiffened sensor island width | 12 mm |

Keep the strip 8.0-9.0 mm wide outside the sensor islands. Local stiffened
islands may widen to 12 mm, but stiffeners must not cross bend keepouts.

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

## Rigid Island Interface

The main FPC does not directly fan out the BNO085 SIP for V1. Each sensor
position connects to a reusable rigid island through eight signals. The per-Ux
mapping lives in `rigid_island_fpc_mapping.csv`.

| Rigid island pad | Main FPC net |
|---:|---|
| 1 | `3V3` |
| 2 | `GND` |
| 3 | `SPI_SCK` |
| 4 | `SPI_MOSI` |
| 5 | `SPI_MISO` |
| 6 | `RST` |
| 7 | `CS0`, `CS1`, `CS2`, or `CS3` by island position |
| 8 | `INT0`, `INT1`, `INT2`, or `INT3` by island position |

## Layout Constraints

- Keep each rigid-island landing area outside dynamic bend keepouts.
- Do not place copper, vias, pads, or silkscreen text in dynamic bend zones.
- Route `SPI_SCK` with continuous ground reference where possible.
- Use at least 0.10 mm signal trace width and 0.10 mm clearance for the first
  article; use 0.25 mm or wider `3V3` and `GND` traces where routing allows.
- Use large enough island landing pads for hand assembly/rework where possible.
- Keep the 8-signal island pad order identical for `U0..U3`; only pad 7/8 map
  to different `CSx` / `INTx` nets.
- Add visible axis arrows and island IDs on silkscreen or coverlay openings.
- Add at least one fiducial near each populated FPC unit when using SMT panel
  assembly.

Detailed layout gates live in `fpc_layout_requirements.csv`. Fill
`mechanical_measurements_template.csv` before drawing the final outline and bend
keepouts.

## Fabrication Defaults

- Main FPC: 2-layer PI, ENIG, coverlay, local reinforcement under rigid-island
  landing pads.
- Rigid islands: standard 2-layer FR4, ENIG, 0.6 mm preferred.
- Proximal connector/tail: 14-pin, 0.5 mm pitch.
- Panel: 5 mm border, tooling holes, and per-unit fiducials for SMT.
- Adhesive: optional backing tape only in non-bend zones.

## Status

This directory is an electrical/mechanical source package, not a fabrication
output. The KiCad schematic has been redrawn for readability, but still needs
to be synced from the earlier direct-BNO085 view to the selected rigid-island
view. The PCB file now has a 14-pin FPC connector, four 8-pad rigid-island
landing footprints, bottom/top bus spines, and routed branch connections from
each landing pad to the correct shared or per-island net.

The previous direct LGA fanout draft was removed because it produced shorts,
crossings, and clearance errors. The current rigid-island landing PCB DRC
reports 0 violations and 0 unconnected pads using the project FPC rules
(`0.10 mm` trace/clearance and `0.35/0.15 mm` vias). Do not send it to
fabrication yet: the schematic still needs rigid-island sync, the reusable
rigid BNO085 island still needs exact component placement/routing, and a full
fabrication release has not been generated.

Before ordering, sync the schematic to four rigid-island landing connectors,
finish the reusable rigid-island PCB in `../bno085_rigid_island/`, then run
KiCad ERC/DRC and JLC FPC/PCB DFM.

Use `fabrication_release_manifest.csv` as the release checklist for the files
that must exist before sending the flex to fabrication.
