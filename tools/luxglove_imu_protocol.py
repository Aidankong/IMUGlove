"""LuxGlove serial protocol parsing helpers."""

from __future__ import annotations

from typing import Any


class ProtocolError(ValueError):
    """Raised when a line is not a supported LuxGlove serial frame."""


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
        raise ProtocolError("not a LuxGlove IMU data line")

    while idx < len(parts):
        tag = parts[idx]
        if tag == "Q0" and idx + 4 < len(parts):
            values["qx"] = float(parts[idx + 1])
            values["qy"] = float(parts[idx + 2])
            values["qz"] = float(parts[idx + 3])
            values["qw"] = float(parts[idx + 4])
            idx += 5
        elif tag == "YPR" and idx + 3 < len(parts):
            values["yaw_deg"] = float(parts[idx + 1])
            values["pitch_deg"] = float(parts[idx + 2])
            values["roll_deg"] = float(parts[idx + 3])
            idx += 4
        elif tag == "S" and idx + 1 < len(parts):
            values["status"] = float(parts[idx + 1])
            idx += 2
        elif tag == "QR" and idx + 4 < len(parts):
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
        raise ProtocolError("not a LuxGlove finger line")

    values: dict[str, float] = {"timestamp_ms": float(parts[2])}
    idx = 3
    while idx < len(parts):
        tag = parts[idx]
        if tag in {"MCP", "PIP", "DIP", "TOTAL"} and idx + 1 < len(parts):
            values[f"{tag.lower()}_deg"] = float(parts[idx + 1])
            idx += 2
        elif tag in {"MCP_YPR", "PIP_YPR", "DIP_YPR"} and idx + 3 < len(parts):
            prefix = tag[:3].lower()
            values[f"{prefix}_yaw_deg"] = float(parts[idx + 1])
            values[f"{prefix}_pitch_deg"] = float(parts[idx + 2])
            values[f"{prefix}_roll_deg"] = float(parts[idx + 3])
            idx += 4
        else:
            idx += 1

    return values


def parse_stats_line(line: str) -> dict[str, Any]:
    text = line.strip()
    if text.startswith("#"):
        text = text[1:].strip()
    parts = text.split(",")
    if len(parts) < 3 or parts[0] != "stats":
        raise ProtocolError("not a LuxGlove stats line")

    values: dict[str, Any] = {}
    idx = 1
    while idx + 1 < len(parts):
        key = parts[idx]
        raw_value = parts[idx + 1]
        try:
            if any(ch in raw_value for ch in ".eE"):
                value: Any = float(raw_value)
            else:
                value = int(raw_value)
        except ValueError:
            value = raw_value
        values[key] = value
        idx += 2
    return values


def classify_line(line: str) -> tuple[str, dict[str, Any] | str]:
    text = line.strip()
    if not text:
        raise ProtocolError("empty line")
    if text.startswith("F,"):
        return "finger", parse_finger_line(text)
    if text.startswith("I,") or text.startswith("T,"):
        return "imu", parse_data_line(text)
    if text.startswith("# stats"):
        return "stats", parse_stats_line(text)
    if text.startswith("#") or text.startswith("ERR"):
        return "status", text
    raise ProtocolError("unknown LuxGlove line")
