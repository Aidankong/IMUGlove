"""LuxGlove serial protocol parsing helpers."""

from __future__ import annotations

from dataclasses import dataclass
import struct
from typing import Any


class ProtocolError(ValueError):
    """Raised when a line is not a supported LuxGlove serial frame."""


FRAME_MAGIC = b"\xA5\x5A"
FRAME_VERSION = 1
FRAME_TYPE_IMU = 0x01
FRAME_TYPE_FINGER = 0x02
FRAME_TYPE_STATS = 0x03

FRAME_TYPE_NAMES = {
    FRAME_TYPE_IMU: "imu",
    FRAME_TYPE_FINGER: "finger",
    FRAME_TYPE_STATS: "stats",
}


@dataclass(frozen=True)
class BinaryFrame:
    frame_type: int
    sequence: int
    payload: dict[str, Any]

    @property
    def kind(self) -> str:
        return FRAME_TYPE_NAMES.get(self.frame_type, f"unknown_{self.frame_type}")


def _frame_checksum(data: bytes) -> int:
    checksum = 0
    for byte in data:
        checksum ^= byte
    return checksum


def encode_binary_frame(frame_type: int, payload: bytes, sequence: int = 0) -> bytes:
    if not 0 <= frame_type <= 0xFF:
        raise ValueError("frame_type must fit in uint8")
    if not 0 <= sequence <= 0xFFFF:
        raise ValueError("sequence must fit in uint16")
    if len(payload) > 0xFFFF:
        raise ValueError("payload too large")

    header = struct.pack(
        "<2sBBHH", FRAME_MAGIC, FRAME_VERSION, frame_type, sequence, len(payload)
    )
    checksum = _frame_checksum(header[2:] + payload)
    return header + payload + bytes([checksum])


def decode_binary_frame(frame: bytes) -> BinaryFrame:
    if len(frame) < 9:
        raise ProtocolError("binary frame too short")
    if frame[:2] != FRAME_MAGIC:
        raise ProtocolError("bad binary frame magic")

    version, frame_type, sequence, payload_len = struct.unpack_from("<BBHH", frame, 2)
    if version != FRAME_VERSION:
        raise ProtocolError(f"unsupported binary frame version {version}")
    expected_len = 8 + payload_len + 1
    if len(frame) != expected_len:
        raise ProtocolError("binary frame length mismatch")

    payload = frame[8 : 8 + payload_len]
    checksum = frame[-1]
    if _frame_checksum(frame[2:-1]) != checksum:
        raise ProtocolError("binary frame checksum mismatch")

    return BinaryFrame(frame_type, sequence, decode_binary_payload(frame_type, payload))


def decode_binary_payload(frame_type: int, payload: bytes) -> dict[str, Any]:
    if frame_type == FRAME_TYPE_IMU:
        if len(payload) != struct.calcsize("<BBBBIQffff"):
            raise ProtocolError("bad IMU payload length")
        (
            imu_id,
            status,
            report_sequence,
            flags,
            host_us,
            sensor_us,
            qx,
            qy,
            qz,
            qw,
        ) = struct.unpack("<BBBBIQffff", payload)
        return {
            "imu_id": imu_id,
            "status": status,
            "report_sequence": report_sequence,
            "flags": flags,
            "host_us": host_us,
            "sensor_us": sensor_us,
            "qx": qx,
            "qy": qy,
            "qz": qz,
            "qw": qw,
        }

    if frame_type == FRAME_TYPE_FINGER:
        if len(payload) != struct.calcsize("<IIfffff"):
            raise ProtocolError("bad finger payload length")
        host_us, target_us, mcp, pip, dip, total, skew_ms = struct.unpack(
            "<IIfffff", payload
        )
        return {
            "host_us": host_us,
            "target_us": target_us,
            "mcp_deg": mcp,
            "pip_deg": pip,
            "dip_deg": dip,
            "total_deg": total,
            "skew_ms": skew_ms,
        }

    if frame_type == FRAME_TYPE_STATS:
        expected_len = 4 + 4 * struct.calcsize("<HHHBB")
        if len(payload) != expected_len:
            raise ProtocolError("bad stats payload length")
        offset = 0
        (timestamp_ms,) = struct.unpack_from("<I", payload, offset)
        offset += 4
        values: dict[str, Any] = {"timestamp_ms": timestamp_ms}
        for imu_id in range(4):
            samples, max_gap_ms, tx_no_int, active, int_asserted = struct.unpack_from(
                "<HHHBB", payload, offset
            )
            offset += struct.calcsize("<HHHBB")
            prefix = f"i{imu_id}"
            values[f"{prefix}_samples"] = samples
            values[f"{prefix}_max_gap_ms"] = max_gap_ms
            values[f"{prefix}_tx_no_int"] = tx_no_int
            values[f"{prefix}_active"] = active
            values[f"{prefix}_int"] = int_asserted
        return values

    return {"raw": payload}


class BinaryFrameStream:
    """Incrementally decode LuxGlove binary frames from a byte stream."""

    def __init__(self) -> None:
        self._buffer = bytearray()

    def feed(self, chunk: bytes) -> list[BinaryFrame]:
        self._buffer.extend(chunk)
        frames: list[BinaryFrame] = []

        while True:
            magic_at = self._buffer.find(FRAME_MAGIC)
            if magic_at < 0:
                self._buffer.clear()
                return frames
            if magic_at > 0:
                del self._buffer[:magic_at]

            if len(self._buffer) < 8:
                return frames

            version, frame_type, sequence, payload_len = struct.unpack_from(
                "<BBHH", self._buffer, 2
            )
            del frame_type, sequence
            if version != FRAME_VERSION:
                del self._buffer[0]
                continue

            frame_len = 8 + payload_len + 1
            if len(self._buffer) < frame_len:
                return frames

            raw = bytes(self._buffer[:frame_len])
            del self._buffer[:frame_len]
            try:
                frames.append(decode_binary_frame(raw))
            except ProtocolError:
                continue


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
