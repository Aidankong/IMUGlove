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
