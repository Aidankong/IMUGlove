from __future__ import annotations

import struct
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from luxglove_imu_protocol import (
    BinaryFrameStream,
    FRAME_TYPE_FINGER,
    FRAME_TYPE_IMU,
    FRAME_TYPE_STATS,
    ProtocolError,
    decode_binary_frame,
    encode_binary_frame,
)


class BinaryProtocolTests(unittest.TestCase):
    def test_round_trips_imu_frame(self) -> None:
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

        self.assertEqual(frame.kind, "imu")
        self.assertEqual(frame.sequence, 42)
        self.assertEqual(frame.payload["imu_id"], 2)
        self.assertEqual(frame.payload["status"], 3)
        self.assertEqual(frame.payload["report_sequence"], 77)
        self.assertEqual(frame.payload["host_us"], 123456)
        self.assertEqual(frame.payload["sensor_us"], 987654321)
        self.assertAlmostEqual(frame.payload["qw"], 0.9, places=6)

    def test_round_trips_finger_frame(self) -> None:
        payload = struct.pack("<IIfffff", 20000, 15000, 1.0, 2.0, 3.0, 6.0, 1.5)
        frame = decode_binary_frame(encode_binary_frame(FRAME_TYPE_FINGER, payload, 7))

        self.assertEqual(frame.kind, "finger")
        self.assertEqual(frame.payload["target_us"], 15000)
        self.assertAlmostEqual(frame.payload["total_deg"], 6.0)
        self.assertAlmostEqual(frame.payload["skew_ms"], 1.5)

    def test_round_trips_stats_frame(self) -> None:
        payload = struct.pack("<I", 1000)
        for imu_id in range(4):
            payload += struct.pack("<HHHBB", 95 + imu_id, 12, imu_id, 1, 0)

        frame = decode_binary_frame(encode_binary_frame(FRAME_TYPE_STATS, payload, 9))

        self.assertEqual(frame.kind, "stats")
        self.assertEqual(frame.payload["timestamp_ms"], 1000)
        self.assertEqual(frame.payload["i0_samples"], 95)
        self.assertEqual(frame.payload["i3_samples"], 98)
        self.assertEqual(frame.payload["i2_tx_no_int"], 2)

    def test_stream_discards_noise_and_waits_for_complete_frame(self) -> None:
        payload = struct.pack("<IIfffff", 1, 2, 3.0, 4.0, 5.0, 12.0, 0.5)
        raw = encode_binary_frame(FRAME_TYPE_FINGER, payload, 11)
        stream = BinaryFrameStream()

        self.assertEqual(stream.feed(b"noise" + raw[:5]), [])
        frames = stream.feed(raw[5:])

        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0].sequence, 11)
        self.assertEqual(frames[0].kind, "finger")

    def test_checksum_mismatch_raises(self) -> None:
        payload = struct.pack("<IIfffff", 1, 2, 3.0, 4.0, 5.0, 12.0, 0.5)
        raw = bytearray(encode_binary_frame(FRAME_TYPE_FINGER, payload, 11))
        raw[-1] ^= 0xFF

        with self.assertRaises(ProtocolError):
            decode_binary_frame(bytes(raw))


if __name__ == "__main__":
    unittest.main()
