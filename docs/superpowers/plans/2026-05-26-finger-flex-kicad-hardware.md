# Finger Flex KiCad Hardware Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build fabrication-ready KiCad sources for the single-finger BNO085 flex strip and its ESP32-S3-friendly proximal interface board.

**2026-05-28 recheck note:** the current KiCad output is still not
fabrication-ready, but the main FPC PCB has moved past the partial bus-spine
stage. It now has four 8-pad rigid-island landing footprints, routed branch
fanout to the bottom/top bus spines, and a KiCad DRC report with 0 violations
and 0 unconnected pads. The earlier dense BNO085 LGA fanout draft was removed
because it caused shorts/crossings/clearance errors. The selected V1 direction
is a hybrid: main finger FPC plus reusable standard-process rigid BNO085 sensor
islands. The next real layout gate is to sync the FPC schematic to that
rigid-island interface and finish the reusable rigid-island PCB around the
exact BNO085 package drawing.

**Architecture:** The first hardware article is one adult medium index-finger FPC carrying four BNO085 SIP islands and one rigid proximal adapter board. The FPC preserves the validated 14-pin SPI/CS/INT/RST interface; the adapter maps that interface to the current ESP32-S3 pinout while preserving STM32/debug access.

**Tech Stack:** KiCad 10.0.3 on Windows, KiCad S-expression schematic/PCB files, `kicad-cli` ERC/DRC/export, JLCPCB flex fabrication constraints.

---

### Task 1: Lock Source Constraints

**Files:**
- Modify: `hardware/bno085_finger_flex/mechanical_measurements_template.csv`
- Modify: `hardware/bno085_finger_flex/fpc_layout_requirements.csv`
- Modify: `hardware/bno085_finger_flex/README.md`
- Modify: `hardware/finger_interface_board/README.md`
- Modify: `hardware/finger_interface_board/interface_pinout.csv`

- [ ] **Step 1: Record adult medium reference geometry**

Write these values into `hardware/bno085_finger_flex/mechanical_measurements_template.csv`:

```csv
measurement_id,description,value_mm,method,required_before
M0,proximal_fpc_exit_to_u0_center,20,adult_medium_reference,FPC_layout
M1,u0_center_to_u1_center,32,adult_medium_reference,FPC_layout
M2,u1_center_to_u2_center,22.5,adult_medium_reference,FPC_layout
M3,u2_center_to_u3_center,23,adult_medium_reference,FPC_layout
M4,mcp_dynamic_bend_keepout_width,16,adult_medium_reference,FPC_layout
M5,pip_dynamic_bend_keepout_width,12,adult_medium_reference,FPC_layout
M6,dip_dynamic_bend_keepout_width,10,adult_medium_reference,FPC_layout
M7,proximal_strain_relief_length,15,adult_medium_reference,FPC_layout
M8,comfortable_fpc_strip_width,8.5,adult_medium_reference,FPC_outline
M9,maximum_stiffener_island_width,12,adult_medium_reference,FPC_outline
```

- [ ] **Step 2: Add layout gates for flex geometry**

Append rows to `hardware/bno085_finger_flex/fpc_layout_requirements.csv`:

```csv
mechanical_reference,adult medium index-finger geometry is used for v1,source_review,M0-M9 values are present in mechanical_measurements_template.csv
strip_width,main FPC strip width is 8.5 mm except local sensor islands,pcb_measurement,strip width is 8.0-9.0 mm outside islands
sensor_island_width,local stiffened sensor island width is no more than 12 mm,pcb_measurement,U0-U3 stiffeners are <= 12 mm wide
bend_keepouts,MCP/PIP/DIP bend keepouts are 16/12/10 mm,pcb_measurement,keepout polygons match mechanical_measurements_template.csv
trace_geometry,initial FPC routing uses conservative trace and space,pcb_drc,signal traces are >= 0.10 mm and clearance is >= 0.10 mm
power_integrity,3V3 and GND use wider traces than signal traces,pcb_review,3V3 and GND are >= 0.25 mm where routing allows
```

- [ ] **Step 3: Update READMEs**

Update `hardware/bno085_finger_flex/README.md` to state that v1 targets an adult medium index finger and list the M0-M9 values. Update `hardware/finger_interface_board/README.md` to make ESP32-S3 the v1 host target and STM32 the compatibility/debug target.

- [ ] **Step 4: Verify text consistency**

Run:

```powershell
rg -n "adult medium|ESP32-S3|14-pin|M0|M9|CS0|INT3" hardware\bno085_finger_flex hardware\finger_interface_board
```

Expected: The adult-medium geometry appears in the flex source package, and ESP32-S3 appears as the interface board v1 host.

- [ ] **Step 5: Commit source constraints**

```powershell
git add hardware\bno085_finger_flex hardware\finger_interface_board docs\superpowers\plans\2026-05-26-finger-flex-kicad-hardware.md
git commit -m "docs: lock finger flex hardware constraints"
```

### Task 2: Create KiCad Project Skeletons

**Files:**
- Create: `hardware/bno085_finger_flex/bno085_finger_flex.kicad_pro`
- Create: `hardware/bno085_finger_flex/bno085_finger_flex.kicad_sch`
- Create: `hardware/bno085_finger_flex/bno085_finger_flex.kicad_pcb`
- Create: `hardware/finger_interface_board/finger_interface_board.kicad_pro`
- Create: `hardware/finger_interface_board/finger_interface_board.kicad_sch`
- Create: `hardware/finger_interface_board/finger_interface_board.kicad_pcb`
- Create: `hardware/bno085_finger_flex/sym-lib-table`
- Create: `hardware/bno085_finger_flex/fp-lib-table`
- Create: `hardware/finger_interface_board/sym-lib-table`
- Create: `hardware/finger_interface_board/fp-lib-table`

- [ ] **Step 1: Generate KiCad 10 project files**

Create two KiCad 10 projects, one per board. Keep the project names exactly `bno085_finger_flex` and `finger_interface_board`.

- [ ] **Step 2: Reuse existing BNO085 footprint library**

Reference the existing footprint library:

```text
hardware/bno085_carrier/bno085_carrier.pretty
```

The `fp-lib-table` entry must make `bno085_carrier:BNO085_SIP_LGA-28_5.2x3.8mm_P0.5mm` available to both new boards.

- [ ] **Step 3: Open with KiCad CLI**

Run:

```powershell
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' sch export netlist hardware\bno085_finger_flex\bno085_finger_flex.kicad_sch -o $env:TEMP\bno085_finger_flex.net
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' sch export netlist hardware\finger_interface_board\finger_interface_board.kicad_sch -o $env:TEMP\finger_interface_board.net
```

Expected: Both commands complete without parse errors.

- [ ] **Step 4: Commit project skeletons**

```powershell
git add hardware\bno085_finger_flex hardware\finger_interface_board
git commit -m "hardware: add finger flex kicad project skeletons"
```

### Task 3: Draw Finger Flex Schematic

**Files:**
- Modify: `hardware/bno085_finger_flex/bno085_finger_flex.kicad_sch`
- Modify: `hardware/bno085_finger_flex/finger_flex_bom.csv`
- Modify: `hardware/bno085_finger_flex/finger_flex_net_constraints.csv`

- [ ] **Step 1: Add connector and net labels**

Add one 14-pin finger connector with these pins:

```text
1 3V3
2 GND
3 SPI_SCK
4 SPI_MOSI
5 SPI_MISO
6 RST
7 CS0
8 CS1
9 CS2
10 CS3
11 INT0
12 INT1
13 INT2
14 INT3
```

- [ ] **Step 2: Add four BNO085 blocks**

For `U0..U3`, connect:

```text
VIN -> 3V3
GND pads -> GND
SCK -> SPI_SCK
MOSI -> SPI_MOSI
MISO -> R_MISOx -> SPI_MISO
CS / WAKE/CS -> matching CSx
HINT / H_INTN -> matching INTx
RST -> RST
PS0 -> 3V3
PS1 -> 3V3
BOOT / BOOTN -> 3V3 through required pull-up
CAP -> CAP_Ux local 0.1 uF to GND
TX/RX -> no-connect
```

- [ ] **Step 3: Add local passives**

For each island add:

```text
C_VINx 0.1 uF from 3V3 to GND
C_BULKx 1 uF from 3V3 to GND
C_CAPx 0.1 uF from CAP_Ux to GND
R_MISOx 1 k in series from BNO085 MISO to SPI_MISO
R_BOOTx 10 k from BOOT/BOOTN to 3V3 if the chosen BNO085 package exposes BOOT/BOOTN as a configurable pad
```

- [ ] **Step 4: Run schematic ERC**

Run:

```powershell
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' sch erc hardware\bno085_finger_flex\bno085_finger_flex.kicad_sch --output hardware\bno085_finger_flex\fab\bno085_finger_flex_erc.rpt
```

Expected: 0 errors. Warnings are allowed only for intentional no-connect pins and must be listed in the report.

- [ ] **Step 5: Commit flex schematic**

```powershell
git add hardware\bno085_finger_flex
git commit -m "hardware: draw bno085 finger flex schematic"
```

### Task 4: Layout Finger Flex PCB

**Files:**
- Modify: `hardware/bno085_finger_flex/bno085_finger_flex.kicad_pcb`
- Create: `hardware/bno085_finger_flex/fab/fpc_stackup_and_stiffener_note.md`

- [ ] **Step 1: Create adult medium outline**

Draw an 8.5 mm wide flex strip with four stiffened sensor islands no wider than 12 mm. Place island centers using M0-M3 from `mechanical_measurements_template.csv`.

- [ ] **Step 2: Create bend keepouts**

Create mechanical keepout polygons for MCP/PIP/DIP zones:

```text
MCP: 16 mm
PIP: 12 mm
DIP: 10 mm
```

The keepouts must ban components, pads, vias, copper pours, and stiffeners.

- [ ] **Step 3: Place parts**

Place `U0..U3` centered on their stiffened islands, aligned with identical axis orientation. Place each `C_CAPx` within 2 mm of the BNO085 CAP pad and each `R_MISOx` before the shared `SPI_MISO` trace.

- [ ] **Step 4: Route conservatively**

Use at least:

```text
signals: 0.10 mm trace / 0.10 mm clearance
3V3/GND: 0.25 mm preferred trace where space allows
vias: avoid inside flex bend zones
```

- [ ] **Step 5: Run DRC**

Run:

```powershell
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' pcb drc hardware\bno085_finger_flex\bno085_finger_flex.kicad_pcb --output hardware\bno085_finger_flex\fab\bno085_finger_flex_drc.rpt
```

Expected: 0 errors and no bend-zone violations.

- [ ] **Step 6: Commit flex layout**

```powershell
git add hardware\bno085_finger_flex
git commit -m "hardware: layout bno085 finger flex fpc"
```

### Task 5: Draw and Layout Interface Board

**Files:**
- Modify: `hardware/finger_interface_board/finger_interface_board.kicad_sch`
- Modify: `hardware/finger_interface_board/finger_interface_board.kicad_pcb`
- Modify: `hardware/finger_interface_board/interface_bom.csv`
- Modify: `hardware/finger_interface_board/interface_test_points.csv`

- [ ] **Step 1: Draw schematic**

Add:

```text
FPC1: 14-pin 0.5 mm connector with the validated finger pinout
J_ESP32: ESP32-S3 header matching docs/esp32_s3_migration.md
J_STM32_DEBUG: optional STM32 Blue Pill compatible 14-pin header
R_CS0..R_CS3: 10 k pull-up to 3V3
R_RST: 10 k pull-up to 3V3
R_SCK/R_MOSI/R_RST/R_CS0..R_CS3: optional 33 ohm series footprints, populated as 0 ohm for first article if needed
C_IN: 1 uF at the FPC connector
TP_*: one test point for every power and signal net
```

- [ ] **Step 2: Layout rigid adapter**

Place the FPC connector on one edge, the ESP32 header on the opposite side, test points between them, and pull-ups near the FPC connector. Keep labels readable from the top side.

- [ ] **Step 3: Run ERC and DRC**

Run:

```powershell
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' sch erc hardware\finger_interface_board\finger_interface_board.kicad_sch --output hardware\finger_interface_board\fab\finger_interface_board_erc.rpt
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' pcb drc hardware\finger_interface_board\finger_interface_board.kicad_pcb --output hardware\finger_interface_board\fab\finger_interface_board_drc.rpt
```

Expected: 0 errors.

- [ ] **Step 4: Commit interface board**

```powershell
git add hardware\finger_interface_board
git commit -m "hardware: add esp32 finger interface board"
```

### Task 6: Generate Fabrication Outputs

**Files:**
- Create: `hardware/bno085_finger_flex/fab/bno085_finger_flex_gerber.zip`
- Create: `hardware/bno085_finger_flex/fab/bno085_finger_flex_bom_jlc.csv`
- Create: `hardware/bno085_finger_flex/fab/bno085_finger_flex_cpl_jlc.csv`
- Create: `hardware/finger_interface_board/fab/finger_interface_board_gerber.zip`
- Create: `hardware/finger_interface_board/fab/finger_interface_board_bom_jlc.csv`
- Create: `hardware/finger_interface_board/fab/finger_interface_board_cpl_jlc.csv`

- [ ] **Step 1: Export fabrication files**

Use `kicad-cli pcb export gerbers`, `kicad-cli pcb export drill`, and KiCad BOM/CPL export for each board. Zip each Gerber output.

- [ ] **Step 2: Update release manifests**

Mark generated artifacts in each `fabrication_release_manifest.csv` only after the corresponding file exists and DRC passes.

- [ ] **Step 3: Final verification**

Run:

```powershell
git diff --check
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' sch erc hardware\bno085_finger_flex\bno085_finger_flex.kicad_sch --output hardware\bno085_finger_flex\fab\bno085_finger_flex_erc.rpt
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' pcb drc hardware\bno085_finger_flex\bno085_finger_flex.kicad_pcb --output hardware\bno085_finger_flex\fab\bno085_finger_flex_drc.rpt
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' sch erc hardware\finger_interface_board\finger_interface_board.kicad_sch --output hardware\finger_interface_board\fab\finger_interface_board_erc.rpt
& 'C:\Users\Administrator\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe' pcb drc hardware\finger_interface_board\finger_interface_board.kicad_pcb --output hardware\finger_interface_board\fab\finger_interface_board_drc.rpt
```

Expected: no whitespace errors; each ERC/DRC report has 0 errors.

- [ ] **Step 4: Commit fabrication release**

```powershell
git add hardware\bno085_finger_flex hardware\finger_interface_board
git commit -m "hardware: prepare finger flex fabrication release"
```
