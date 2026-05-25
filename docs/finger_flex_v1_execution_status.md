# Finger Flex V1 Execution Status

Updated on 2026-05-25.

## Phase Status

| Phase | Status | Evidence / Next Gate |
|---|---|---|
| 1. Toolchain and baseline | Partial | Python checks and plan validation run locally. Arduino CLI 1.5.0, STM32duino 2.12.0, Arduino-ESP32 3.0.0, pyserial 3.5, PyQt6 6.11.0, MuJoCo 3.8.1, and WCH CH341SER 3.91 are installed; `kicad-cli` and `pytest` are not installed. |
| 2. FPC schematic | Blocked by KiCad | Electrical source files and net constraints exist; KiCad schematic still needs GUI/CLI creation and ERC. |
| 3. FPC PCB layout | Blocked by measurement + KiCad | Mechanical measurement template exists; actual finger dimensions and bend keepouts must be filled before layout. |
| 4. Interface board KiCad | Blocked by KiCad | Pinout, BOM, test point table, and release manifest exist; schematic/PCB still need KiCad. |
| 5. Four-module harness test | Passed on ESP32-S3 | Event-driven firmware, inactive/stale IMU auto-retry, and binary capture logger compile for both BluePill and ESP32-S3 N16R8. ESP32-S3 N16R8 enumerates as `COM8` over native USB CDC and `COM5` over UART. USB CDC upload succeeds; 60 second USB CDC capture passes with samples `5982/6004/5978/5990`, p95 gap `10.585/10.488/10.538/10.515 ms`, and max gap `20.280/20.485/20.441/20.508 ms`. |
| 6. FPC first-article bring-up | Blocked by fabrication | Bring-up protocol exists; requires fabricated/assembled FPC and interface board. |
| 7. Wearable mechanical iteration | Blocked by first article | Wear test criteria exist; requires assembled flex on finger. |

## Repository-Ready Artifacts

- Event-driven four-BNO085 firmware in `finger_imu_multi_instance_firmware/`, including stale and inactive-route reinitialization. Arduino compile passes for `STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8` and ESP32-S3 N16R8; ESP32-S3 USB CDC upload and 60 second four-IMU capture pass on `COM8`.
- Binary protocol parser and serial viewer in `tools/`; the serial viewer handles Windows stdin polling.
- Binary capture logger: `tools/bno085_capture_log.py`.
- PyQt host application `tools/luxglove_host_app.py` now reads the current binary frame stream and updates IMU/finger views from the same protocol as the capture logger.
- ESP32-S3 migration notes in `docs/esp32_s3_migration.md`.
- Single-finger FPC source package in `hardware/bno085_finger_flex/`.
- Proximal interface board source package in `hardware/finger_interface_board/`.
- Bring-up procedure in `docs/finger_flex_v1_bringup_protocol.md`.
- DOGlove MuJoCo assets in `models/doglove/`; the host app default model is `models/doglove/hand_meshes/leap_hand/scene.xml`.

## External Gates Before Fabrication

1. Install KiCad GUI or `kicad-cli`.
2. Fill `hardware/bno085_finger_flex/mechanical_measurements_template.csv`.
3. Create KiCad schematic and PCB files for both hardware packages.
4. Run ERC/DRC with 0 errors.
5. Generate fabrication files listed in each `fabrication_release_manifest.csv`.
6. Pass JLC DFM before order submission.
