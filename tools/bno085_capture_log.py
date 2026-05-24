#!/usr/bin/env python3
"""Capture LuxGlove BNO085 binary frames to fixed-field CSV logs."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, field
import math
from pathlib import Path
import sys
import time
from typing import Any, Iterable

from luxglove_imu_protocol import BinaryFrame, BinaryFrameStream


CSV_FIELDS = [
    "host_us",
    "frame_type",
    "imu_id",
    "sensor_us",
    "qx",
    "qy",
    "qz",
    "qw",
    "status",
    "skew_ms",
    "samples_per_sec",
    "max_gap_ms",
]

SUMMARY_FIELDS = [
    "imu_id",
    "sample_count",
    "p95_gap_ms",
    "max_gap_ms",
    "first_host_us",
    "last_host_us",
]

IMU_COUNT = 4
HOST_TIMER_WRAP_US = 2**32


@dataclass
class _ImuCaptureState:
    sample_count: int = 0
    first_host_us: int | str = ""
    last_host_us: int | str = ""
    gaps_ms: list[float] = field(default_factory=list)


class CaptureStats:
    """Host-side timing summary for one 4-IMU finger capture."""

    def __init__(self, imu_count: int = IMU_COUNT) -> None:
        self._states = [_ImuCaptureState() for _ in range(imu_count)]

    def record(self, frame: BinaryFrame) -> None:
        if frame.kind != "imu":
            return

        imu_id = int(frame.payload["imu_id"])
        if imu_id < 0 or imu_id >= len(self._states):
            return

        host_us = int(frame.payload["host_us"])
        state = self._states[imu_id]
        if state.sample_count == 0:
            state.first_host_us = host_us
        elif isinstance(state.last_host_us, int):
            gap_us = _delta_us(state.last_host_us, host_us)
            state.gaps_ms.append(gap_us / 1000.0)

        state.sample_count += 1
        state.last_host_us = host_us

    def summary_rows(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for imu_id, state in enumerate(self._states):
            rows.append(
                {
                    "imu_id": imu_id,
                    "sample_count": state.sample_count,
                    "p95_gap_ms": _percentile_nearest_rank(state.gaps_ms, 95),
                    "max_gap_ms": max(state.gaps_ms) if state.gaps_ms else "",
                    "first_host_us": state.first_host_us,
                    "last_host_us": state.last_host_us,
                }
            )
        return rows


def _blank_row(frame_type: str) -> dict[str, Any]:
    row = {field_name: "" for field_name in CSV_FIELDS}
    row["frame_type"] = frame_type
    return row


def frame_to_csv_row(frame: BinaryFrame) -> dict[str, Any] | list[dict[str, Any]]:
    """Map one decoded binary frame to fixed CSV rows."""

    payload = frame.payload
    if frame.kind == "imu":
        row = _blank_row("imu")
        row.update(
            {
                "host_us": payload["host_us"],
                "imu_id": payload["imu_id"],
                "sensor_us": payload["sensor_us"],
                "qx": payload["qx"],
                "qy": payload["qy"],
                "qz": payload["qz"],
                "qw": payload["qw"],
                "status": payload["status"],
            }
        )
        return row

    if frame.kind == "finger":
        row = _blank_row("finger")
        row.update(
            {
                "host_us": payload["host_us"],
                "skew_ms": payload["skew_ms"],
            }
        )
        return row

    if frame.kind == "stats":
        rows: list[dict[str, Any]] = []
        host_us = int(payload["timestamp_ms"]) * 1000
        for imu_id in range(IMU_COUNT):
            prefix = f"i{imu_id}"
            row = _blank_row("stats")
            row.update(
                {
                    "host_us": host_us,
                    "imu_id": imu_id,
                    "samples_per_sec": payload[f"{prefix}_samples"],
                    "max_gap_ms": payload[f"{prefix}_max_gap_ms"],
                }
            )
            rows.append(row)
        return rows

    row = _blank_row(frame.kind)
    return row


def iter_frames_from_chunks(chunks: Iterable[bytes]) -> Iterable[BinaryFrame]:
    stream = BinaryFrameStream()
    for chunk in chunks:
        yield from stream.feed(chunk)


def _delta_us(previous: int, current: int) -> int:
    if current >= previous:
        return current - previous
    return current + HOST_TIMER_WRAP_US - previous


def _percentile_nearest_rank(values: list[float], percentile: int) -> float | str:
    if not values:
        return ""
    sorted_values = sorted(values)
    rank = max(1, math.ceil((percentile / 100.0) * len(sorted_values)))
    return sorted_values[rank - 1]


def _write_frame_rows(
    writer: csv.DictWriter, frame: BinaryFrame, stats: CaptureStats
) -> None:
    stats.record(frame)
    rows = frame_to_csv_row(frame)
    if isinstance(rows, dict):
        writer.writerow(rows)
        return
    for row in rows:
        writer.writerow(row)


def _file_chunks(path: Path, chunk_size: int) -> Iterable[bytes]:
    with path.open("rb") as input_file:
        while True:
            chunk = input_file.read(chunk_size)
            if not chunk:
                return
            yield chunk


def _serial_chunks(port: str, baud: int, duration_s: float | None) -> Iterable[bytes]:
    try:
        import serial
    except ImportError as exc:
        raise SystemExit(
            "pyserial is required for serial capture. Install it with: "
            "python -m pip install pyserial"
        ) from exc

    deadline = None if duration_s is None else time.monotonic() + duration_s
    with serial.Serial(port, baud, timeout=1) as ser:
        while deadline is None or time.monotonic() < deadline:
            chunk = ser.read(512)
            if chunk:
                yield chunk


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", nargs="?", help="Serial port, for example COM5")
    parser.add_argument("--baud", type=int, default=460800)
    parser.add_argument("--duration-s", type=float, help="Stop serial capture after N seconds")
    parser.add_argument("--input-bin", type=Path, help="Decode an existing raw binary capture")
    parser.add_argument("--csv", type=Path, required=True, help="Output CSV path")
    parser.add_argument("--summary-csv", type=Path, help="Optional per-IMU summary CSV")
    parser.add_argument("--chunk-size", type=int, default=512)
    args = parser.parse_args(argv)

    if args.input_bin is None and not args.port:
        parser.error("provide either a serial port or --input-bin")

    if args.input_bin is not None:
        chunks = _file_chunks(args.input_bin, args.chunk_size)
    else:
        chunks = _serial_chunks(args.port, args.baud, args.duration_s)

    stats = CaptureStats()
    with args.csv.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for frame in iter_frames_from_chunks(chunks):
            _write_frame_rows(writer, frame, stats)

    if args.summary_csv is not None:
        with args.summary_csv.open("w", newline="", encoding="utf-8") as summary_file:
            writer = csv.DictWriter(summary_file, fieldnames=SUMMARY_FIELDS)
            writer.writeheader()
            writer.writerows(stats.summary_rows())

    return 0


if __name__ == "__main__":
    sys.exit(main())
