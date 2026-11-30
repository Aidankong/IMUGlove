# IMUGlove

单指多 IMU 关节角采集验证项目（LuxGlove 数采手套前期研究）。

基于 DOGlove 开源链路的 bring-up 经验，验证一条新的数据手套技术路线：**在每个指节各贴一颗 BNO085 IMU，用相邻 IMU 的相对四元数直接解算 MCP / PIP / DIP 关节角**，替代弯曲传感器或外骨骼电位器方案。当前已完成 1 根手指 + 4 颗 IMU 的最小系统验证，并打通到 MuJoCo 虚拟手的实时映射链路。

## 原理

```text
        末节指骨
        ┌──────┐
        │ IMU3 │ ← DIP 关节
        └──────┘
        中节指骨
        ┌──────┐
        │ IMU2 │ ← PIP 关节
        └──────┘
        近节指骨
        ┌──────┐
        │ IMU1 │ ← MCP 关节
        └──────┘
        掌骨 / 手背
        ┌──────┐
        │ IMU0 │ ← 参考基准
        └──────┘

q_MCP = q0⁻¹ × q1
q_PIP = q1⁻¹ × q2
q_DIP = q2⁻¹ × q3
```

将相对四元数转换为欧拉角/轴角，提取弯曲分量即为关节角。

## 硬件

| 器件 | 说明 |
|---|---|
| STM32F103C8T6（Blue Pill） | 72 MHz Cortex-M3，主控 |
| BNO085 × 4 | 片上融合 IMU，SPI 总线 + 独立 CS/INT 挂载 |
| 自制载板 | KiCad 工程见 `hardware/bno085_carrier/`（16×9 mm，10-pin） |

接线要点：SPI1（PA5/PA6/PA7）并联 4 路；CS0–CS3 用 PA0–PA3；INT0–INT3 独立接 PB0/PB1/PB10/PB11，**不可并联**；BNO085 的 PS0/WAKE 与 PS1 必须都接 3.3V 才能进入 SPI 模式。完整接线表见 [验证设计文档](finger_imu_validation_design.md)。

## 固件

固件按验证阶段演进，当前主固件为 `finger_imu_multi_instance_firmware/`（多实例 SH2/SHTP，4 路 IMU 实时读取 + 关节角计算，串口 460800 输出 `I`/`F` 帧）。

| 目录 | 阶段 |
|---|---|
| `finger_imu_firmware/` | Phase 1：单 IMU 通信验证 |
| `finger_imu_dual_firmware/` | Phase 2a：双 IMU 轮询 |
| `finger_imu_quad_firmware/` | Phase 2b：四 IMU 轮询扫描 |
| `finger_imu_multi_instance_firmware/` | Phase 2c/3：多实例实时固件（当前主固件） |

使用 STM32duino + arduino-cli 编译烧录：

```bash
arduino-cli compile \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 \
  finger_imu_multi_instance_firmware

arduino-cli upload \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink \
  finger_imu_multi_instance_firmware
```

## 上位机

```bash
pip install -r requirements-host.txt   # pyserial / PyQt6 / mujoco
```

| 工具 | 用途 |
|---|---|
| `tools/bno085_serial_viewer.py` | 串口数据查看与 CSV 记录 |
| `tools/luxglove_host_app.py` | PyQt 上位机：串口读取、关节角显示、UDP 转发 |
| `tools/mujoco_single_finger_viewer.py` | 接收 UDP 帧，驱动 MuJoCo 手模型单指实时跟随 |
| `tools/luxglove_imu_protocol.py` | `I`/`F` 串口帧解析库 |

```bash
# 串口查看（可选 CSV 记录）
python tools/bno085_serial_viewer.py /dev/ttyUSB0 --csv log.csv

# MuJoCo 单指实时可视化（默认监听 UDP 5010）
python tools/mujoco_single_finger_viewer.py --model path/to/hand.xml
```

## 当前状态

- ✅ Phase 1–3：单 IMU 通信、4 IMU 同时读取、关节角计算全部完成
- 🔧 Phase 4：MuJoCo LeapHand 单指实时控制，PyQt 上位机已就绪
- 实测性能：50 Hz 手指映射，端到端延时典型 25–30 ms（瓶颈在串口文本带宽，不在 IMU 采集）
- 已知问题：IMU 偶发初始化失败（详见调试日志与风险表）

后续路线：升级 ESP32-S3 + Wi-Fi UDP 二进制协议，将映射率提升到 100 Hz；全手方案见 [V1 织物型数采手套硬件设计](data_glove_v1_hardware_design.md) 与 [技术方案整理](data_glove_technical_plan.md)。

## 目录结构

```text
├── finger_imu_*_firmware/        # 各阶段固件（见上表）
├── firmware_backups/             # 固件快照
├── hardware/bno085_carrier/      # BNO085 载板 KiCad 工程
├── tools/                        # 上位机与协议解析
├── docs/                         # 载板设计、bring-up 调试日志、KiCad MCP 指南
├── IMU/ SZNO1/ BNO080 BNO085资料/  # 器件与参考资料
└── *.md                          # 技术方案 / 硬件设计 / 验证设计文档
```

## 关键文档

- [单指多 IMU 验证设计开发文档](finger_imu_validation_design.md) — 接线、固件架构、阶段结论、延时评估
- [Bring-up 调试日志](docs/imu_bringup_debug_log.md) — 完整排障记录
- [BNO085 SiP 载板设计](docs/bno085_sip_carrier_board_design.md)
- [V1 织物型数采手套硬件设计](data_glove_v1_hardware_design.md)
- [数采手套技术方案整理](data_glove_technical_plan.md)

## 致谢

- DOGlove / LucidVR 开源社区提供的数据手套链路参考
- Adafruit BNO08x Arduino 库（SPI 模式支持）
- CEVA SH2/SHTP 传感器融合协议栈
