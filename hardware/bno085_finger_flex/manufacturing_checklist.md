# Finger Flex Manufacturing Checklist

## Before KiCad Layout

- Measure the user's actual finger geometry:
  - proximal FPC exit point to U0 center
  - U0 to U1 center
  - U1 to U2 center
  - U2 to U3 center
  - bend zones to keep clear around MCP/PIP/DIP
- Confirm whether U0 lives on the hand back, palm-side strap, or proximal
  finger base.
- Confirm the exact BNO085 SIP orderable part and package drawing for the
  reusable rigid island PCB.
- Confirm the rigid island attachment method: castellated edge pads, bottom
  solder pads, or a low-profile board-to-FPC connector.
- Fill `mechanical_measurements_template.csv`; do not finalize the board outline
  from guessed finger dimensions.
- Review `fpc_layout_requirements.csv` and convert every bend zone into a PCB
  keepout before routing.

## KiCad ERC/DRC Gates

- ERC has 0 errors.
- DRC has 0 errors.
- Every rigid-island landing pad has the intended net.
- Pad 7 maps to the matching `CSx` net and pad 8 maps to the matching `INTx`
  net for each island.
- `3V3` does not touch `GND`.
- Bend zones contain no components, pads, vias, copper pours, or stiffeners.
- FPC panel has 5 mm borders, tooling holes, and per-unit fiducials.

## Bring-Up Gates

- Unpowered resistance between `3V3` and `GND` is not shorted.
- All four CS lines idle high before SPI starts.
- Each INT line toggles independently when its IMU has data ready.
- Selecting one IMU does not cause any other IMU to drive MISO.
- `r` command can reinitialize all four IMUs.
- 60 s run: each IMU reports at least 95 samples/s, p95 gap <= 15 ms,
  max gap <= 30 ms.
- Capture the 60 s run with:
  `python tools\bno085_capture_log.py COMx --duration-s 60 --csv logs\finger_v1_60s.csv --summary-csv logs\finger_v1_60s_summary.csv`.
