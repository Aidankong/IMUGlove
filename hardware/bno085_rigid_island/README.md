# BNO085 Rigid Sensor Island

This directory defines the first manufacturable sensor-island path for the
IMUGlove finger prototype.

## Decision

V1 should not place the raw BNO085 SIP directly on the single-piece finger FPC.
The current BNO085 land pattern leaves too little routing corridor for a
standard 2-layer 0.10/0.10 mm FPC fanout.

Instead, V1 uses a small standard FR4 rigid island for each IMU:

- The main finger FPC carries the 14-pin bus spine and bend geometry.
- Each rigid island carries one BNO085, local decoupling, mode straps, BOOT
  pull-up, and the MISO series resistor.
- Each rigid island connects to the main FPC through an 8-signal island
  interface: `3V3`, `GND`, `SPI_SCK`, `SPI_MOSI`, `SPI_MISO`, `RST`, `CS`, and
  `INT`.
- The same rigid island PCB can be reused for `U0..U3`; the main FPC maps each
  island's generic `CS` and `INT` pads to `CS0..CS3` and `INT0..INT3`.

This keeps the wearable prototype buildable with cheap, standard processes
while preserving the firmware protocol and the 14-pin proximal interface.

## Mechanical Target

| Item | Target |
|---|---:|
| Board type | 2-layer FR4 rigid PCB |
| Thickness | 0.6 mm preferred, 0.8 mm acceptable |
| Outline | 10.0 mm x 8.0 mm target, 12.0 mm x 8.5 mm max |
| Surface finish | ENIG |
| Connector to FPC | 8 castellated/solder pads or low-profile board-to-FPC pads |
| Assembly side | BNO085 and passives on top side |
| Mounting | Sewn pocket, adhesive, or soldered/laminated to the non-bend island area |

The island must not cross dynamic MCP/PIP/DIP bend keepouts on the main FPC.

## Electrical Interface

The rigid island uses the generic pinout in `rigid_island_pinout.csv`. The main
FPC applies the per-sensor mapping in
`../bno085_finger_flex/rigid_island_fpc_mapping.csv`.

## Layout Rules

- Keep `C_CAP` within 2 mm of the BNO085 `CAP` pad.
- Keep `C_VIN` and `C_BULK` close to `VIN`.
- Strap `PS0` and `PS1` to `3V3` locally for SPI mode.
- Pull `BOOT` / `BOOTN` high to `3V3`.
- Route BNO085 `MISO` through `R_MISO` before the shared `SPI_MISO` interface
  pad.
- Keep `INT` as a dedicated output pad; do not drop it for polling-only
  operation.
- Use 0.15 mm or wider signal traces on the rigid board where possible.
- Use 0.25 mm or wider `3V3` / `GND` where routing allows.

## Status

This package is a design constraint source, not a fabrication release. It now
includes a KiCad interface/placement skeleton:

- `bno085_rigid_island.kicad_sch`: readable project placeholder.
- `bno085_rigid_island.kicad_pcb`: 10.0 mm x 8.0 mm 2-layer FR4 outline,
  8-pad main-FPC interface, and BNO085 placement envelope.
- `bno085_rigid_island_drc.rpt`: current skeleton DRC output, 0 violations and
  0 unconnected pads.

The next KiCad task is to replace the BNO085 placeholder with the exact
orderable SIP footprint, add local passives and straps, then route the island.
