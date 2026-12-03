# BNO085 LGA Fanout Feasibility Note

Updated on 2026-05-28.

## Selected V1 Direction

V1 will use a standard-process rigid BNO085 sensor island instead of direct
BNO085 SIP fanout on the main finger FPC.

The main FPC keeps the validated 14-pin proximal interface and routes the
finger-length bus spine. Each sensor position exposes an 8-signal landing
interface for a reusable rigid island: `3V3`, `GND`, `SPI_SCK`, `SPI_MOSI`,
`SPI_MISO`, `RST`, `CS`, and `INT`.

This preserves the firmware and host protocol while avoiding HDI/microvia risk
for the first wearable article.

## Current Finding

The current local BNO085 SIP footprint uses a 0.50 mm pad pitch and 0.30 mm
square pads. That leaves only 0.20 mm copper-to-copper corridor between
adjacent pads.

The planned standard FPC rule is 0.10 mm trace width with 0.10 mm clearance.
Escaping a trace between two adjacent pads would require:

```text
0.10 mm clearance + 0.10 mm trace + 0.10 mm clearance = 0.30 mm
```

That is larger than the available 0.20 mm corridor. So the inner BNO085 pads
cannot be cleanly escaped on a standard 2-layer 0.10/0.10 mm FPC using this
footprint geometry without a different fanout strategy.

This explains the earlier routed draft failure: direct local fanout around the
LGA created shorting, crossing, and clearance violations.

## Current PCB State

`bno085_finger_flex.kicad_pcb` now uses a safer rigid-island landing draft:

- Four 8-pad rigid-island landing footprints are placed.
- The 14-pin FPC connector is routed into clean bottom and top bus spines.
- Each landing pad is routed to its bus spine with staggered branch fanout.
- The invalid local LGA fanout, vias, and GND zones were removed.
- KiCad DRC now reports 0 violations and 0 unconnected pads for the main FPC
  rigid-island landing draft.

Do not fabricate this PCB yet. The schematic still needs rigid-island sync, and
the reusable BNO085 rigid-island PCB still needs exact package binding and
component routing.

## Viable Next Options

1. Lock the exact BNO085 orderable part and package drawing, then rebuild the
   footprint from that package drawing. If the exact recommended land pattern
   gives smaller pads or asymmetric pads, rerun the fanout check.
2. Use an advanced process with finer trace/space or microvia/via-in-pad
   support. This is higher risk and should not be the first cheap FPC article.
3. Use a small rigid sensor island, rigid-flex island, or proven BNO085 module
   footprint for the first wearable article, then keep the 14-pin flex spine as
   the interconnect. This is the selected V1 path.
4. Move to a 4-layer or HDI flex stack if the raw SIP must stay directly on the
   single-piece FPC.

Recommended next gate: finish the reusable rigid island schematic/PCB around
the exact BNO085 package drawing, then verify both the rigid-island DRC and the
main FPC-to-island assembly DFM before ordering.
