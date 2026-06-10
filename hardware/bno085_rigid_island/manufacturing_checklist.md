# BNO085 Rigid Island Manufacturing Checklist

## Before Layout

- Lock the exact BNO085 orderable part number and package drawing.
- Confirm the land pattern against the selected package drawing.
- Confirm whether the island attaches to the main FPC by castellated edge pads,
  bottom solder pads, or a low-profile board-to-FPC connector.
- Confirm island outline fits the `U0..U3` stiffened areas on the main FPC.

## KiCad Gates

- ERC has 0 errors.
- DRC has 0 errors.
- BNO085 `VIN`, `CAP`, `PS0`, `PS1`, `BOOT`, `RST`, `SCK`, `MOSI`, `MISO`, `CS`,
  `H_INTN`, and all `GND` pads are assigned intentionally.
- `PS0` and `PS1` select SPI mode locally.
- `R_MISO` is between BNO085 `MISO` and the island `SPI_MISO` pad.
- No unintentional short exists between `3V3` and `GND`.

## Bring-Up Gates

- Unpowered resistance between `3V3` and `GND` is not shorted.
- `CS` idles high when the main controller is idle.
- `INT` toggles when the IMU has data ready.
- One rigid island passes single-IMU SPI bring-up before assembling four islands
  on the full finger FPC.
