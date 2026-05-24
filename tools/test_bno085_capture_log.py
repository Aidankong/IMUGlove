from __future__ import annotations

import struct
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bno085_capture_log import CSV_FIELDS, CaptureStats, frame_to_csv_row
from luxglove_imu_protocol import (
    FRAME_TYPE_FINGER,
    FRAME_TYPE_IMU,
    FRAME_TYPE_STATS,
    decode_binary_frame,
    encode_binary_frame,
)


class CaptureLogTests(unittest.TestCase):
    def test_imu_frame_maps_to_fixed_csv_fields(self) -> None:
        payload = struct.pack(
            "<BBBBIQffff",
            2,
            3,
            77,
            0,
            123456,
            987654321,
            0.1,
            -0.2,
            0.3,
            0.9,
        )
        frame = decode_binary_frame(encode_binary_frame(FRAME_TYPE_IMU, payload, 42))

        row = frame_to_csv_row(frame)

        self.assertEqual(
            CSV_FIELDS,
            [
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
            ],
        )
        self.assertEqual(set(row), set(CSV_FIELDS))
        self.assertEqual(row["frame_type"], "imu")
        self.assertEqual(row["imu_id"], 2)
        self.assertEqual(row["host_us"], 123456)
        self.assertEqual(row["sensor_us"], 987654321)
        self.assertAlmostEqual(row["qw"], 0.9, places=6)
        self.assertEqual(row["status"], 3)

    def test_finger_frame_maps_skew_to_fixed_csv_fields(self) -> None:
        payload = struct.pack("<IIfffff", 20000, 15000, 1.0, 2.0, 3.0, 6.0, 1.5)
        frame = decode_binary_frame(encode_binary_frame(FRAME_TYPE_FINGER, payload, 7))

        row = frame_to_csv_row(frame)

        self.assertEqual(row["frame_type"], "finger")
        self.assertEqual(row["host_us"], 20000)
        self.assertEqual(row["skew_ms"], 1.5)
        self.assertEqual(row["imu_id"], "")
        self.assertEqual(row["qx"], "")

    def test_stats_frame_expands_one_row_per_imu(self) -> None:
        payload = struct.pack("<I", 1000)
        for imu_id in range(4):
            payload += struct.pack("<HHHBB", 95 + imu_id, 12 + imu_id, imu_id, 1, 0)
        frame = decode_binary_frame(encode_binary_frame(FRAME_TYPE_STATS, payload, 9))

        rows = frame_to_csv_row(frame)

        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["frame_type"], "stats")
        self.assertEqual(rows[0]["host_us"], 1000000)
        self.assertEqual(rows[2]["imu_id"], 2)
        self.assertEqual(rows[2]["samples_per_sec"], 97)
        self.assertEqual(rows[2]["max_gap_ms"], 14)

    def test_capture_stats_tracks_p95_and_max_gap(self) -> None:
        stats = CaptureStats()
        for host_us in [0, 10000, 20000, 35000, 45000]:
            payload = struct.pack(
                "<BBBBIQffff",
                1,
                3,
                1,
                0,
                host_us,
                host_us * 1000,
                0.0,
                0.0,
                0.0,
                1.0,
            )
            frame = decode_binary_frame(encode_binary_frame(FRAME_TYPE_IMU, payload))
            stats.record(frame)

        summary = stats.summary_rows()

        self.assertEqual(summary[1]["imu_id"], 1)
        self.assertEqual(summary[1]["sample_count"], 5)
        self.assertEqual(summary[1]["max_gap_ms"], 15.0)
        self.assertEqual(summary[1]["p95_gap_ms"], 15.0)
        self.assertEqual(summary[1]["last_host_us"], 45000)


if __name__ == "__main__":
    unittest.main()
