# Local Toolchain Status

Checked on 2026-05-25 in `C:\Users\Administrator\Documents\IMUGlove`.

## Available

- Python launcher: `py` -> Python 3.11.9
- Python package: `pyserial` -> 3.5
- Python package: `PyQt6` -> 6.11.0
- Python package: `mujoco` -> 3.8.1
- Arduino CLI: `C:\Tools\arduino-cli\arduino-cli.exe` -> 1.5.0
- STM32duino core: `STMicroelectronics:stm32` -> 2.12.0
- Arduino-ESP32 core: `esp32:esp32` -> 3.0.0
- CH340/CH341 Windows driver: WCH CH341SER 3.91, signed by Nanjing Qinheng Microelectronics Co., Ltd.

## Not Found

- `kicad-cli`
- `pytest`

## Firmware Validation

- `arduino-cli compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_multi_instance_firmware/` passes.
- STM32 build size after shared-target migration: 34000 bytes Flash (51%), 13848 bytes RAM (67%).
- `arduino-cli compile --fqbn esp32:esp32:esp32s3:FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi,USBMode=hwcdc,CDCOnBoot=default,UploadMode=default finger_imu_multi_instance_firmware/` passes.
- ESP32-S3 UART build size: 315509 bytes Flash (10% of 3 MB app partition), 27920 bytes RAM globals (8%).
- Non-Intel serial port now enumerates as `COM4` / `USB-SERIAL CH340`.
- `tools\bno085_serial_viewer.py COM4` can open the port, but no binary frames were observed in an 8 second short test.
- `tools\bno085_capture_log.py COM4 --duration-s 5` produced 0 samples on all four IMU IDs.
- STM32 upload is blocked until Windows enumerates an ST-Link device.
- ESP32-S3 N16R8 enumerates as `COM5` / `VID_1A86&PID_55D3`, MAC `a4:cb:8f:d9:f9:20`.
- ESP32-S3 upload to `COM5` passes via UART.
- ESP32-S3 60 second capture on `COM5` passes: samples `5929/5952/5924/5933`, p95 gap `10.534/10.485/10.540/10.533 ms`, max gap `20.831/20.483/20.846/20.554 ms`.
- ESP32-S3 native USB CDC enumerates as `COM8` / `VID_303A&PID_1001`, same MAC `a4:cb:8f:d9:f9:20`.
- ESP32-S3 upload to `COM8` passes with `CDCOnBoot=cdc`.
- ESP32-S3 60 second USB CDC capture on `COM8` passes: samples `5982/6004/5978/5990`, p95 gap `10.585/10.488/10.538/10.515 ms`, max gap `20.280/20.485/20.441/20.508 ms`.
- `tools\luxglove_host_app.py` imports with PyQt6 and its `SerialWorker` decodes the current binary frame stream from `COM8` without errors in a 2.5 second smoke test.
- DOGlove MuJoCo assets are copied into `models\doglove\`; `models\doglove\hand_meshes\leap_hand\scene.xml` loads with MuJoCo 3.8.1 (`nq=16`, `nu=16`).

## Impact

- Python protocol and logging tests can run locally through their `unittest`
  entry points.
- Firmware compile can run locally with Arduino CLI for STM32duino and
  Arduino-ESP32.
- STM32 upload still requires the physical ST-Link device to appear in Device
  Manager; ESP32-S3 validation can proceed over native USB CDC or UART.
- Native USB CDC is now the preferred development data path; UART remains a
  working fallback for upload and recovery.
- KiCad ERC/DRC and fabrication export must be run later in KiCad GUI or after
  installing `kicad-cli`.
