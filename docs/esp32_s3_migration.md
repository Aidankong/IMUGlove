# ESP32-S3 N16R8 Firmware Migration

Updated on 2026-05-25.

## Status

- The main four-BNO085 firmware now supports both STM32F103 Blue Pill and ESP32-S3 through Arduino target detection.
- The serial binary protocol is unchanged: `A5 5A version type seq len payload xor`.
- The ESP32-S3 build passes with Arduino-ESP32 `3.0.0`.
- UART upload and serial validation pass on `COM5` with ESP32-S3 MAC `a4:cb:8f:d9:f9:20`.
- Native USB CDC upload and serial validation pass on `COM8` with the same ESP32-S3.
- Recommended generic board target: `esp32:esp32:esp32s3`.

## Compile

```powershell
& 'C:\Tools\arduino-cli\arduino-cli.exe' compile `
  --fqbn 'esp32:esp32:esp32s3:FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi,USBMode=hwcdc,CDCOnBoot=cdc,UploadMode=default' `
  finger_imu_multi_instance_firmware/
```

Observed build size:

- Program: 315509 bytes, 10% of a 3 MB app partition.
- RAM globals: 27920 bytes, 8% of 327680 bytes.

## Upload

After the ESP32-S3 board appears as a COM port:

```powershell
& 'C:\Tools\arduino-cli\arduino-cli.exe' upload `
  -p COMx `
  --fqbn 'esp32:esp32:esp32s3:FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi,USBMode=hwcdc,CDCOnBoot=cdc,UploadMode=default' `
  finger_imu_multi_instance_firmware/
```

Replace `COMx` with the actual ESP32-S3 upload port.

Observed on this bench:

- `COM8` is the ESP32-S3 native USB CDC upload/log port.
- `COM5` is the ESP32-S3 UART upload/log port when `CDCOnBoot=default` is used.

## WiFi UDP Transport

The ESP32-S3 firmware can mirror the same binary frames from USB CDC to WiFi
UDP. STM32 builds ignore the WiFi code path.

On ESP32-S3, the firmware connects WiFi first, opens UDP, then performs one
post-connect IMU reinitialization (`# wifi_post_connect_reinit`). This avoids
accepting a BNO085 initialization that was disturbed by WiFi startup current
spikes.

1. Copy the local config template:

```powershell
Copy-Item finger_imu_multi_instance_firmware\wifi_config.h.example finger_imu_multi_instance_firmware\wifi_config.h
```

2. Edit `finger_imu_multi_instance_firmware\wifi_config.h` with the router SSID
   and password. Leave `LUXGLOVE_WIFI_TARGET_IP` empty for subnet broadcast, or
   set it to the PC IP if the router blocks broadcast/client-to-client traffic.
   `LUXGLOVE_WIFI_TX_POWER` defaults to `WIFI_POWER_2dBm` to reduce ESP32-S3
   current spikes when the router is nearby.
3. Recompile and upload with the ESP32-S3 FQBN above.
4. Open USB CDC at `460800` once and confirm the boot log prints
   `# wifi_connected,ip,<esp32-ip>,target,<target-ip>,data_port,5011,command_port,5012`.

The wireless data port is `5011`; command packets use UDP `5012`. Commands are
single ASCII bytes and reuse the USB behavior: `c`, `p`, `r`, `b`, `v`, `i`, `?`.
USB CDC remains enabled for upload, logs, and fallback capture.

WiFi capture:

```powershell
py tools\bno085_capture_log.py --udp-port 5011 --duration-s 60 --csv logs\esp32s3_wifi_60s.csv --summary-csv logs\esp32s3_wifi_60s_summary.csv
```

In `tools\luxglove_host_app.py`, choose `WiFi UDP`, keep the listen port at
`5011`, and send commands to `255.255.255.255:5012` unless a fixed ESP32-S3 IP
is more reliable on the current router. MuJoCo finger forwarding still uses UDP
`5010`, so it does not conflict with IMU input.

If WiFi connects but the log shows all IMUs stuck in
`# retry_inactive,I,<id>,attempt,<n>` with `ERR,enable_report,I,<id>`, first
compare against a WiFi-disabled USB capture. If USB immediately recovers, treat
it as a 3.3 V rail/current-spike issue: use a powered USB port or external
3.3 V regulator for the BNO085 harness, keep grounds common, and add local bulk
capacitance near the IMU rail before retrying WiFi.

Observed fix on this bench: power the BNO085 harness from the ST-Link 3.3 V/GND
rail while keeping ESP32-S3 GND tied to the same ground. With WiFi set to
`RoboticLab`, UDP unicast target `192.168.10.95`, and `WIFI_POWER_2dBm`, a cold
boot WiFi UDP 60 s capture passed after the post-connect reinit:

| IMU | Samples | p95 gap ms | max gap ms |
|---|---:|---:|---:|
| 0 | 5995 | 11.246 | 13.227 |
| 1 | 6014 | 11.179 | 14.757 |
| 2 | 5989 | 11.368 | 14.554 |
| 3 | 6000 | 11.301 | 15.207 |

The PyQt host app was also verified in `WiFi UDP` mode, and MuJoCo finger
forwarding through the host app to UDP `127.0.0.1:5010` was confirmed working.

## STM32 To ESP32-S3 Move Table

These defaults avoid the native USB pins `GPIO19/GPIO20` and ESP32-S3 strapping pins.

| Signal | Current STM32 Blue Pill pin | ESP32-S3 N16R8 pin | Notes |
|---|---|---|---|
| 3V3 | 3V3 | 3V3 | Power the BNO085 harness from 3.3 V only. |
| GND | GND | GND | Keep ESP32-S3, BNO085 harness, and any serial adapter on common ground. |
| SPI_SCK | PA5 | GPIO12 / IO12 | Shared SPI clock. |
| SPI_MOSI | PA7 | GPIO11 / IO11 | Shared host-to-IMU SPI data. |
| SPI_MISO | PA6 | GPIO13 / IO13 | Shared IMU-to-host SPI data. |
| RST | PA8 | GPIO18 / IO18 | Shared BNO085 reset. |
| CS0 | PA0 | GPIO10 / IO10 | IMU0 chip select. |
| CS1 | PA1 | GPIO9 / IO9 | IMU1 chip select. |
| CS2 | PA2 | GPIO8 / IO8 | IMU2 chip select. |
| CS3 | PA3 | GPIO7 / IO7 | IMU3 chip select. |
| INT0 | PB0 | GPIO4 / IO4 | IMU0 active-low interrupt. |
| INT1 | PB1 | GPIO5 / IO5 | IMU1 active-low interrupt. |
| INT2 | PB10 | GPIO6 / IO6 | IMU2 active-low interrupt. |
| INT3 | PB11 | GPIO15 / IO15 | IMU3 active-low interrupt. |
| PS0 / WAKE | 3V3 | 3V3 | BNO085 SPI mode strap; keep high. |
| PS1 | 3V3 | 3V3 | BNO085 SPI mode strap; keep high. |

Move the wires with power disconnected. If the BNO085 harness already has its
own regulated 3.3 V supply, keep that supply and move only `GND` plus signals
to the ESP32-S3.

The defaults can be changed at compile time for the pin map:

- `LUXGLOVE_SPI_SCK`
- `LUXGLOVE_SPI_MISO`
- `LUXGLOVE_SPI_MOSI`
- `LUXGLOVE_BNO08X_RESET`
- `LUXGLOVE_BNO08X_CS0..LUXGLOVE_BNO08X_CS3`
- `LUXGLOVE_BNO08X_INT0..LUXGLOVE_BNO08X_INT3`

If the board exposes a different comfortable pin row, update the constants in
`finger_imu_multi_instance_firmware/finger_imu_multi_instance_firmware.ino`.

## Wiring Notes

- Use 3.3 V logic only. Do not feed 5 V into BNO085 or ESP32-S3 GPIO.
- Tie all grounds together: ESP32-S3, BNO085 harness, and any USB serial adapter.
- Keep BNO085 `PS0` and `PS1` at `3V3` for SPI mode.
- Keep each BNO085 `CS` idle high with pull-ups if the harness does not already provide them.
- For the current bench setup, use native USB CDC for logs and keep `CDCOnBoot=cdc` in the FQBN.
- If the ESP32-S3 board uses a USB-UART bridge for logs instead, switch to `CDCOnBoot=default` so `Serial` stays on UART0.

## Validation

1. Upload the ESP32-S3 build.
2. Open the ESP32-S3 serial port at `460800`.
3. Confirm the boot log prints `# target: ESP32-S3 N16R8`.
4. Run:

```powershell
py tools\bno085_serial_viewer.py COMx
py tools\bno085_capture_log.py COMx --duration-s 60 --csv Logs\esp32s3_finger_v1_60s.csv --summary-csv Logs\esp32s3_finger_v1_60s_summary.csv
```

Acceptance target remains unchanged:

- Each IMU should be near 95 Hz or higher in the summary.
- `p95_gap_ms <= 15`.
- `max_gap_ms <= 30`.
- `# retry_inactive` should not persist for more than 5 seconds on a healthy harness.

Observed 60 second ESP32-S3 capture on `COM5`:

| IMU | Samples | p95 gap ms | max gap ms |
|---|---:|---:|---:|
| 0 | 5929 | 10.534 | 20.831 |
| 1 | 5952 | 10.485 | 20.483 |
| 2 | 5924 | 10.540 | 20.846 |
| 3 | 5933 | 10.533 | 20.554 |

Observed 60 second ESP32-S3 native USB CDC capture on `COM8`:

| IMU | Samples | p95 gap ms | max gap ms |
|---|---:|---:|---:|
| 0 | 5982 | 10.585 | 20.280 |
| 1 | 6004 | 10.488 | 20.485 |
| 2 | 5978 | 10.538 | 20.441 |
| 3 | 5990 | 10.515 | 20.508 |
