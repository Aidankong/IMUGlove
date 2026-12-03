# BNO085 柔性手指 IMU 架构

## 结论

首版从“每个指节一块双 FPC 座小板”调整为“一整条手指 FPC + 近端接口板”：

- 指节处只保留 BNO085、去耦、MISO 串联保护和补强区。
- 14P 连接器、CS 上拉、测试点和主控转接放到近掌/手背侧。
- 保留 `CS0..CS3` 和 `INT0..INT3`，不再尝试无 INT 的 10P 轮询首版。

这个方案牺牲一部分线宽和 FPC 复杂度，换来更小的指节体积、更清晰的 SPI
时序和更接近 BNO085 官方推荐的 `H_INTN` 响应方式。

## 文件入口

- `hardware/bno085_finger_flex/`：单指 4 IMU 柔性条带源头约束。
- `hardware/finger_interface_board/`：近端接口/转接板源头约束。
- `finger_imu_multi_instance_firmware/`：事件驱动多实例固件。
- `tools/luxglove_imu_protocol.py`：文本与二进制协议解析。
- `tools/bno085_serial_viewer.py`：串口查看器，默认二进制帧，`--text` 兼容旧输出。

## 14P 信号

```text
1  3V3
2  GND
3  SPI_SCK
4  SPI_MOSI
5  SPI_MISO
6  RST
7  CS0
8  CS1
9  CS2
10 CS3
11 INT0
12 INT1
13 INT2
14 INT3
```

每颗 IMU 固定分配：

```text
U0 -> CS0 / INT0
U1 -> CS1 / INT1
U2 -> CS2 / INT2
U3 -> CS3 / INT3
```

## 固件数据路径

当前固件保留多实例 SH2/SHTP：

1. `attachInterrupt()` 只记录 `INTx` falling edge 到 ready bitmask。
2. 主循环独占 SPI，根据 ready bitmask 依次 `sh2_service()`。
3. 每路样本进入 8 深度 ring buffer，记录 BNO/SH2 timestamp 和主控
   `micros()`。
4. finger frame 以 100 Hz 输出，目标时间为当前时间减 5 ms，对四路样本做最近邻对齐。
5. 默认二进制帧输出；`v` 命令打开文本调试，`b` 命令切换二进制输出。

## 二进制帧

Frame:

```text
A5 5A version type seq_le len_le payload xor
```

`xor` 覆盖 `version` 到 payload 末尾，不覆盖 magic。

Frame types:

- `0x01` IMU sample：`imu_id,status,report_sequence,flags,host_us,sensor_us,qx,qy,qz,qw`
- `0x02` finger sample：`host_us,target_us,mcp_deg,pip_deg,dip_deg,total_deg,skew_ms`
- `0x03` stats：每秒样本数、最大 gap、`tx_no_int`、active、INT 状态

Python 端用 `BinaryFrameStream` 做增量解析，可以从混有文本日志的串口流中重新同步。

## 尚未完成的硬件动作

当前仓库没有可直接送厂的 FPC KiCad 版图。下一步必须在有 KiCad 的环境中：

1. 按 `hardware/bno085_finger_flex/*constraints.csv` 新建 FPC 原理图和 PCB。
2. 按 `hardware/finger_interface_board/*` 新建接口板原理图和 PCB。
3. 跑 ERC/DRC，确认 BNO085 所有 pad-net 正确。
4. 用 JLC DFM 检查 FPC 面板、补强、fiducial 和 SMT 可贴性。

