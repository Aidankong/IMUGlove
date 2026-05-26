# Finger Flex V1 Bring-Up Protocol

This procedure turns the single-finger BNO085 plan into repeatable acceptance
data. It applies first to a four-module wire harness, then to the FPC first
article.

## Capture Command

Use the binary logger for 60 s validation:

```powershell
python tools\bno085_capture_log.py COM8 --duration-s 60 --csv Logs\finger_v1_60s.csv --summary-csv Logs\finger_v1_60s_summary.csv
```

For an existing raw binary capture:

```powershell
python tools\bno085_capture_log.py --input-bin logs\finger_v1_60s.bin --csv logs\finger_v1_60s.csv --summary-csv logs\finger_v1_60s_summary.csv
```

For ESP32-S3 WiFi UDP validation after USB CDC has passed:

```powershell
python tools\bno085_capture_log.py --udp-port 5011 --duration-s 60 --csv logs\finger_v1_wifi_60s.csv --summary-csv logs\finger_v1_wifi_60s_summary.csv
```

If no packets arrive, confirm Windows firewall allows Python/UDP 5011 and the
router does not enable AP/client isolation. If broadcast is blocked, set
`LUXGLOVE_WIFI_TARGET_IP` in `finger_imu_multi_instance_firmware\wifi_config.h`
to the PC address and re-upload.

If UDP receives only stats frames with zero samples, check the USB CDC log for
`ERR,enable_report` and `# retry_inactive`. A USB capture with WiFi disabled is
the control test: if it returns to four active IMUs, fix the BNO085 3.3 V rail
or add local decoupling before accepting WiFi.

For the current ESP32-S3 bench setup, the BNO085 harness passes WiFi validation
when powered from the ST-Link 3.3 V/GND rail with common ground to the ESP32-S3.
The firmware performs one WiFi post-connect reinit so the 60 s UDP test can be
run directly after boot without opening USB CDC.

The CSV fields are fixed:

```text
host_us,frame_type,imu_id,sensor_us,qx,qy,qz,qw,status,skew_ms,samples_per_sec,max_gap_ms
```

## Acceptance Gates

- Four IMUs initialize active in 20 consecutive power cycles.
- If a route misses the initialization INT window, firmware retries inactive IMUs
  automatically; no `# retry_inactive` sequence should persist for more than
  5 s on a known-good harness.
- 60 s run: every IMU reports >= 95 samples/s.
- 60 s run: p95 host receive gap is <= 15 ms for every IMU.
- 60 s run: max host receive gap is <= 30 ms for every IMU.
- ESP32-S3 WiFi UDP 60 s run meets the same sample/gap targets after USB CDC
  validation passes.
- Finger frame aligned skew is <= 5 ms during normal motion.
- `r` command reinitializes all four IMUs without power cycling.

## Electrical Checks

- Before power: `3V3` to `GND` is not shorted.
- Before SPI starts: `CS0..CS3` are high.
- During SPI: only the selected IMU drives `SPI_MISO`.
- Each `INTx` produces an observable falling edge.
- Shared `RST` pulls all four BNO085 parts into a clean restart.

## Firmware Recovery Checks

- With one IMU temporarily disconnected, the log should show
  `# retry_inactive,I,<id>,attempt,<n>` at about 1 Hz.
- After reconnecting that route and resetting/reinitializing, the same IMU
  should become active without requiring host-side code changes.
- During normal operation, `# reinit_one` events should be rare. Repeated
  `stale` or `tx_no_int` recovery events point to wiring, power, or INT timing
  problems that should be fixed before FPC fabrication.

## Mechanical Checks

- FPC bend zones remain free of parts, vias, pads, test points, stiffener edges,
  and copper pours.
- IMU islands do not move relative to the finger during fast bends.
- 100 repeated bends do not cause reset, sample dropout, or visible FPC damage.
