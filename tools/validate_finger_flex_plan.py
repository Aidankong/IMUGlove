#!/usr/bin/env python3
"""Static checks for the BNO085 finger-flex implementation artifacts."""

from __future__ import annotations

import csv
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]


def read_text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_firmware() -> None:
    ino = read_text("finger_imu_multi_instance_firmware/finger_imu_multi_instance_firmware.ino")
    header = read_text("finger_imu_multi_instance_firmware/LuxBNO08xMulti.h")
    cpp = read_text("finger_imu_multi_instance_firmware/LuxBNO08xMulti.cpp")

    for token in [
        "attachInterrupt",
        "intReadyMask",
        "SAMPLE_RING_SIZE = 8",
        "FRAME_MAGIC0 = 0xA5",
        "FRAME_TYPE_IMU = 0x01",
        "FRAME_TYPE_FINGER = 0x02",
        "nearestSampleAt",
        "recoverStaleImusIfNeeded",
    ]:
        require(token in ino, f"firmware missing {token}")

    require("void close();" in header, "LuxBNO08xMulti.h missing close()")
    require("void LuxBNO08xMulti::close()" in cpp, "LuxBNO08xMulti.cpp missing close()")
    require("sh2_close();" in cpp, "close() must release SH2/SHTP state")


def check_pinout() -> None:
    pinout_path = ROOT / "hardware/bno085_finger_flex/finger_flex_pinout.csv"
    rows = list(csv.DictReader(pinout_path.open(encoding="utf-8")))
    expected = [
        "3V3",
        "GND",
        "SPI_SCK",
        "SPI_MOSI",
        "SPI_MISO",
        "RST",
        "CS0",
        "CS1",
        "CS2",
        "CS3",
        "INT0",
        "INT1",
        "INT2",
        "INT3",
    ]
    require(len(rows) == 14, "finger flex pinout must have 14 pins")
    require([row["net"] for row in rows] == expected, "finger flex pinout order changed")


def check_net_constraints() -> None:
    constraints_path = ROOT / "hardware/bno085_finger_flex/finger_flex_net_constraints.csv"
    rows = list(csv.DictReader(constraints_path.open(encoding="utf-8")))
    boot_rows = [row for row in rows if row["bno085_pad"] == "BOOT"]
    require(len(boot_rows) == 4, "must define BOOT rule for all four IMUs")
    require(all(row["net"] == "3V3" for row in boot_rows), "BOOT must pull high to 3V3")

    for imu_id in range(4):
        island = f"U{imu_id}"
        nets = {
            row["bno085_pad"]: row["net"]
            for row in rows
            if row["island"] == island
        }
        require(nets.get("CS") == f"CS{imu_id}", f"{island} CS net mismatch")
        require(nets.get("HINT") == f"INT{imu_id}", f"{island} INT net mismatch")
        require(nets.get("VIN") == "3V3", f"{island} VIN must be 3V3")
        require(nets.get("MISO") == f"MISO_U{imu_id}", f"{island} MISO series net missing")


def check_protocol_module() -> None:
    protocol = read_text("tools/luxglove_imu_protocol.py")
    for token in [
        "BinaryFrameStream",
        "encode_binary_frame",
        "decode_binary_frame",
        "FRAME_TYPE_IMU",
        "FRAME_TYPE_FINGER",
        "FRAME_TYPE_STATS",
    ]:
        require(token in protocol, f"protocol module missing {token}")


def check_capture_logger() -> None:
    logger = read_text("tools/bno085_capture_log.py")
    for token in [
        "CSV_FIELDS",
        "CaptureStats",
        "frame_to_csv_row",
        "summary_rows",
        "host_us",
        "frame_type",
        "samples_per_sec",
        "max_gap_ms",
    ]:
        require(token in logger, f"capture logger missing {token}")


def check_hardware_release_files() -> None:
    required_files = [
        "hardware/bno085_finger_flex/mechanical_measurements_template.csv",
        "hardware/bno085_finger_flex/fpc_layout_requirements.csv",
        "hardware/bno085_finger_flex/fabrication_release_manifest.csv",
        "hardware/finger_interface_board/interface_test_points.csv",
        "hardware/finger_interface_board/fabrication_release_manifest.csv",
        "docs/finger_flex_v1_bringup_protocol.md",
        "docs/finger_flex_v1_execution_status.md",
        "docs/toolchain_status.md",
    ]
    for path in required_files:
        require((ROOT / path).exists(), f"missing required release file {path}")

    flex_requirements = read_text("hardware/bno085_finger_flex/fpc_layout_requirements.csv")
    for token in ["bend_zones", "CAP_Ux", "R_MISOx", "panelization"]:
        require(token in flex_requirements, f"FPC layout requirements missing {token}")

    test_points = read_text("hardware/finger_interface_board/interface_test_points.csv")
    for token in ["TP_CS0", "TP_INT3", "TP_MISO", "TP_RST"]:
        require(token in test_points, f"interface test point table missing {token}")

    bringup = read_text("docs/finger_flex_v1_bringup_protocol.md")
    for token in ["bno085_capture_log.py", ">= 95 samples/s", "p95 host receive gap"]:
        require(token in bringup, f"bring-up protocol missing {token}")


def main() -> int:
    checks = [
        check_firmware,
        check_pinout,
        check_net_constraints,
        check_protocol_module,
        check_capture_logger,
        check_hardware_release_files,
    ]
    for check in checks:
        check()
        print(f"ok {check.__name__}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
