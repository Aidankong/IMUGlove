#!/usr/bin/env python3
"""YbImu 数据读取工具 - 实时显示 IMU 欧拉角、加速度、四元数"""

import sys
import time
import signal

sys.path.insert(0, "/tmp/YbImuLib/YbImuLib")
from YbImuLib.YbImuSerialLib import YbImuSerial

PORT = "/dev/ttyUSB1"
BAUD = 115200


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else PORT
    bot = YbImuSerial(port)
    bot.create_receive_threading()

    version = bot.get_version()
    print(f"YbImu {port} | Firmware: {version}")
    print("-" * 80)

    time.sleep(0.3)

    running = True

    def on_signal(sig, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, on_signal)

    while running:
        a = bot.get_accelerometer_data()
        g = bot.get_gyroscope_data()
        e = bot.get_imu_attitude_data()
        q = bot.get_imu_quaternion_data()

        print(
            f"Accel(g): X={a[0]:+7.3f} Y={a[1]:+7.3f} Z={a[2]:+7.3f} | "
            f"RPY(deg): R={e[0]:+7.1f} P={e[1]:+7.1f} Y={e[2]:+7.1f} | "
            f"Quat: W={q[0]:+.3f} X={q[1]:+.3f} Y={q[2]:+.3f} Z={q[3]:+.3f}"
        )
        time.sleep(0.1)

    print("\nStopped.")


if __name__ == "__main__":
    main()
