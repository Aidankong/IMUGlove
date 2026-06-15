# Finger Flex V1 Execution Status

Updated on 2026-05-28.

## Phase Status

| Phase | Status | Evidence / Next Gate |
|---|---|---|
| 1. Toolchain and baseline | Partial | Python checks and plan validation run locally. Arduino CLI 1.5.0, STM32duino 2.12.0, Arduino-ESP32 3.0.0, KiCad 10.0.3, pyserial 3.5, PyQt6 6.11.0, MuJoCo 3.8.1, and WCH CH341SER 3.91 are installed; `pytest` is not installed. |
| 2. FPC schematic | Readable, needs rigid-island sync | `hardware/bno085_finger_flex/bno085_finger_flex.kicad_sch` is readable and ERC-clean, but it still reflects the earlier direct BNO085-on-FPC logical blocks. The selected V1 hardware path now moves BNO085 and local passives to `hardware/bno085_rigid_island/`; the next schematic task is replacing those direct blocks with four 8-pad rigid-island landing connectors. |
| 3. FPC PCB layout | Hybrid rigid-island landing draft, DRC-clean | Adult-medium single-finger reference geometry is locked in `mechanical_measurements_template.csv`. `bno085_finger_flex.kicad_pcb` now has the 14-pin connector, four 8-pad rigid-island landing footprints, bottom/top bus spines, and routed branch fanout from every landing pad to the correct net. The invalid dense direct-SIP fanout/via/GND-zone draft was removed. KiCad DRC reports 0 violations and 0 unconnected pads for the main FPC PCB. Next gate: sync the schematic to rigid-island connectors and finish the reusable rigid-island PCB. |
| 4. Interface board KiCad | Readable schematic, mechanical PCB only | `hardware/finger_interface_board/finger_interface_board.kicad_sch` is now on A3 with separate FPC, ESP32-S3, and STM32 connector symbols, optional series damping footprints, CS/RST pull-ups, input capacitor, and all test points. KiCad netlist export and ERC pass with 0 violations. `finger_interface_board.kicad_pcb` remains an unrouted mechanical skeleton and is explicitly marked not for fabrication. |
| 5. Four-module harness test | Passed on ESP32-S3 | Event-driven firmware, inactive/stale IMU auto-retry, and binary capture logger compile for both BluePill and ESP32-S3 N16R8. ESP32-S3 N16R8 enumerates as `COM8` over native USB CDC and `COM5` over UART. USB CDC upload succeeds; 60 second USB CDC capture passes with samples `5982/6004/5978/5990`, p95 gap `10.585/10.488/10.538/10.515 ms`, and max gap `20.280/20.485/20.441/20.508 ms`. |
| 6. FPC first-article bring-up | Blocked by fabrication | Bring-up protocol exists; requires fabricated/assembled FPC and interface board. |
| 7. Wearable mechanical iteration | Blocked by first article | Wear test criteria exist; requires assembled flex on finger. |

## Repository-Ready Artifacts

- Event-driven four-BNO085 firmware in `finger_imu_multi_instance_firmware/`, including stale and inactive-route reinitialization. Arduino compile passes for `STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8` and ESP32-S3 N16R8; ESP32-S3 USB CDC upload and 60 second four-IMU capture pass on `COM8`.
- Binary protocol parser and serial viewer in `tools/`; the serial viewer handles Windows stdin polling.
- Binary capture logger: `tools/bno085_capture_log.py`.
- PyQt host application `tools/luxglove_host_app.py` now reads the current binary frame stream and updates IMU/finger views from the same protocol as the capture logger.
- ESP32-S3 migration notes in `docs/esp32_s3_migration.md`.
- Single-finger FPC source package, readable KiCad schematic, DRC-clean rigid-island landing PCB draft, selected rigid-island mapping, and BNO085 fanout feasibility note in `hardware/bno085_finger_flex/`.
- Reusable rigid BNO085 sensor island constraint package and KiCad interface/placement skeleton in `hardware/bno085_rigid_island/`.
- Proximal ESP32-S3/STM32 interface board source package and readable KiCad schematic plus unrouted mechanical PCB skeleton in `hardware/finger_interface_board/`.
- Bring-up procedure in `docs/finger_flex_v1_bringup_protocol.md`.
- DOGlove MuJoCo assets in `models/doglove/`; the host app default model is `models/doglove/hand_meshes/leap_hand/scene.xml`.

## External Gates Before Fabrication

1. Lock the exact BNO085 SIP orderable part and package drawing.
2. Replace the abstract BNO085 symbol with exact pin numbers that match the selected SIP footprint.
3. Replace the main FPC schematic direct-BNO085 blocks with four 8-signal rigid-island landing connectors.
4. Bind the exact BNO085 package drawing in the reusable rigid BNO085 sensor island schematic and PCB.
5. Place the exact BNO085, passives, FPC connector, headers, and test point footprints on their respective KiCad PCB files.
6. Route the rigid island and interface board with bend keepouts respected.
7. Re-run ERC/DRC with 0 errors.
8. Generate fabrication files listed in each `fabrication_release_manifest.csv`.
9. Pass JLC DFM before order submission.
