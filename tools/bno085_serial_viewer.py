#!/usr/bin/env python3
"""Read LuxGlove BNO085 demo serial output and print compact values."""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

from luxglove_imu_protocol import (
    BinaryFrame,
    BinaryFrameStream,
    parse_data_line,
    parse_finger_line,
)
from bno085_capture_log import CSV_FIELDS as BINARY_CSV_FIELDS, frame_to_csv_row

try:
    import serial
except ImportError as exc:
    raise SystemExit(
        "pyserial is required. Install it with: python3 -m pip install pyserial"
    ) from exc


def _read_command_nonblocking() -> str:
    if not sys.stdin.isatty():
        return ""

    if sys.platform == "win32":
        import msvcrt

        if not msvcrt.kbhit():
            return ""
        char = msvcrt.getwch()
        return "" if char in ("\r", "\n") else char

    import select

    if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.readline().strip()
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="Serial port, for example /dev/ttyUSB0")
    parser.add_argument("--baud", type=int, default=460800)
    parser.add_argument("--csv", type=Path, help="Optional CSV log path")
    parser.add_argument(
        "--text",
        action="store_true",
        help="Use legacy line-oriented text parsing instead of binary frames",
    )
    args = parser.parse_args()

    text_fieldnames = [
        "host_time_s",
        "imu_id",
        "timestamp_ms",
        "qx",
        "qy",
        "qz",
        "qw",
        "yaw_deg",
        "pitch_deg",
        "roll_deg",
        "status",
    ]
    fieldnames = text_fieldnames if args.text else BINARY_CSV_FIELDS

    csv_file = None
    writer = None
    if args.csv:
        csv_file = args.csv.open("w", newline="", encoding="utf-8")
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()

    try:
        with serial.Serial(args.port, args.baud, timeout=1) as ser:
            print(f"# opened {args.port} at {args.baud}")
            print("# press Ctrl-C to stop; type c/p/r/b/v/i/? then Enter to send a command")
            if not args.text:
                stream = BinaryFrameStream()
                while True:
                    cmd = _read_command_nonblocking()
                    if cmd:
                        ser.write(cmd[0].encode("ascii", errors="ignore"))

                    chunk = ser.read(256)
                    if not chunk:
                        continue
                    for frame in stream.feed(chunk):
                        print(format_binary_frame(frame))
                        if writer is not None:
                            rows = frame_to_csv_row(frame)
                            if isinstance(rows, dict):
                                writer.writerow(rows)
                            else:
                                writer.writerows(rows)
                            csv_file.flush()
                return 0

            while True:
                cmd = _read_command_nonblocking()
                if cmd:
                    ser.write(cmd[0].encode("ascii", errors="ignore"))

                raw = ser.readline()
                if not raw:
                    continue
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                if line.startswith("#") or line.startswith("ERR"):
                    print(line)
                    continue
                if line.startswith("F,"):
                    try:
                        finger = parse_finger_line(line)
                    except ValueError:
                        print(f"# skip: {line}")
                        continue
                    print(
                        "finger t={timestamp_ms:9.0f} mcp={mcp_deg:+7.2f} "
                        "pip={pip_deg:+7.2f} dip={dip_deg:+7.2f} "
                        "total={total_deg:+7.2f}".format(**finger)
                    )
                    continue
                try:
                    row = parse_data_line(line)
                except ValueError:
                    print(f"# skip: {line}")
                    continue

                row["host_time_s"] = time.time()
                print(
                    "imu={imu_id:.0f} t={timestamp_ms:9.0f} q=({qx:+.4f},{qy:+.4f},{qz:+.4f},{qw:+.4f}) "
                    "ypr=({yaw_deg:+7.2f},{pitch_deg:+7.2f},{roll_deg:+7.2f}) "
                    "status={status:.0f}".format(**row)
                )

                if writer is not None:
                    writer.writerow({key: row.get(key, "") for key in fieldnames})
                    csv_file.flush()
    except KeyboardInterrupt:
        print("\n# stopped")
    finally:
        if csv_file is not None:
            csv_file.close()

    return 0


def format_binary_frame(frame: BinaryFrame) -> str:
    payload = frame.payload
    if frame.kind == "imu":
        return (
            "imu={imu_id} seq={report_sequence:3d} host_us={host_us:10d} "
            "sensor_us={sensor_us:12d} q=({qx:+.4f},{qy:+.4f},{qz:+.4f},{qw:+.4f}) "
            "status={status}"
        ).format(**payload)
    if frame.kind == "finger":
        return (
            "finger host_us={host_us:10d} target_us={target_us:10d} "
            "mcp={mcp_deg:+7.2f} pip={pip_deg:+7.2f} dip={dip_deg:+7.2f} "
            "total={total_deg:+7.2f} skew_ms={skew_ms:.2f}"
        ).format(**payload)
    if frame.kind == "stats":
        return (
            "# stats t={timestamp_ms} "
            "I0={i0_samples}/gap{i0_max_gap_ms}/no_int{i0_tx_no_int}/active{i0_active} "
            "I1={i1_samples}/gap{i1_max_gap_ms}/no_int{i1_tx_no_int}/active{i1_active} "
            "I2={i2_samples}/gap{i2_max_gap_ms}/no_int{i2_tx_no_int}/active{i2_active} "
            "I3={i3_samples}/gap{i3_max_gap_ms}/no_int{i3_tx_no_int}/active{i3_active}"
        ).format(**payload)
    return f"{frame.kind} seq={frame.sequence} payload={payload!r}"


if __name__ == "__main__":
    sys.exit(main())
