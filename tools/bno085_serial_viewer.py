#!/usr/bin/env python3
"""Read LuxGlove BNO085 demo serial output and print compact values."""

from __future__ import annotations

import argparse
import csv
import select
import sys
import time
from pathlib import Path

try:
    import serial
except ImportError as exc:
    raise SystemExit(
        "pyserial is required. Install it with: python3 -m pip install pyserial"
    ) from exc


def parse_data_line(line: str) -> dict[str, float]:
    parts = line.strip().split(",")
    if len(parts) >= 15 and parts[0] == "I" and parts[2] == "T":
        values: dict[str, float] = {
            "imu_id": float(parts[1]),
            "timestamp_ms": float(parts[3]),
        }
        idx = 4
    elif len(parts) >= 13 and parts[0] == "T":
        values = {"imu_id": 0.0, "timestamp_ms": float(parts[1])}
        idx = 2
    else:
        raise ValueError("not a LuxGlove data line")

    while idx < len(parts):
        tag = parts[idx]
        if tag == "Q0":
            values["qx"] = float(parts[idx + 1])
            values["qy"] = float(parts[idx + 2])
            values["qz"] = float(parts[idx + 3])
            values["qw"] = float(parts[idx + 4])
            idx += 5
        elif tag == "YPR":
            values["yaw_deg"] = float(parts[idx + 1])
            values["pitch_deg"] = float(parts[idx + 2])
            values["roll_deg"] = float(parts[idx + 3])
            idx += 4
        elif tag == "S":
            values["status"] = float(parts[idx + 1])
            idx += 2
        elif tag == "QR":
            values["qrel_x"] = float(parts[idx + 1])
            values["qrel_y"] = float(parts[idx + 2])
            values["qrel_z"] = float(parts[idx + 3])
            values["qrel_w"] = float(parts[idx + 4])
            idx += 5
        else:
            idx += 1

    return values


def parse_finger_line(line: str) -> dict[str, float]:
    parts = line.strip().split(",")
    if len(parts) < 10 or parts[0] != "F" or parts[1] != "T":
        raise ValueError("not a LuxGlove finger line")

    values: dict[str, float] = {"timestamp_ms": float(parts[2])}
    idx = 3
    while idx < len(parts):
        tag = parts[idx]
        if tag in {"MCP", "PIP", "DIP", "TOTAL"}:
            values[f"{tag.lower()}_deg"] = float(parts[idx + 1])
            idx += 2
        elif tag in {"MCP_YPR", "PIP_YPR", "DIP_YPR"}:
            prefix = tag[:3].lower()
            values[f"{prefix}_yaw_deg"] = float(parts[idx + 1])
            values[f"{prefix}_pitch_deg"] = float(parts[idx + 2])
            values[f"{prefix}_roll_deg"] = float(parts[idx + 3])
            idx += 4
        else:
            idx += 1

    return values


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="Serial port, for example /dev/ttyUSB0")
    parser.add_argument("--baud", type=int, default=460800)
    parser.add_argument("--csv", type=Path, help="Optional CSV log path")
    args = parser.parse_args()

    fieldnames = [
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

    csv_file = None
    writer = None
    if args.csv:
        csv_file = args.csv.open("w", newline="", encoding="utf-8")
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()

    try:
        with serial.Serial(args.port, args.baud, timeout=1) as ser:
            print(f"# opened {args.port} at {args.baud}")
            print("# press Ctrl-C to stop; type c/p/r/? then Enter to send a command")
            while True:
                if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
                    cmd = sys.stdin.readline().strip()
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


if __name__ == "__main__":
    sys.exit(main())
