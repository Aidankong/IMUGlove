# IMUGlove Project Handover

整理日期：2026-06-11

HTML 版交接首页：`IMUGlove_HANDOVER_OVERVIEW.html`

## 项目现状速览

IMUGlove 当前处在单指 FPC + 四个 BNO085 rigid island 的 V1 原型阶段。固件侧已经有四路 BNO085 事件驱动采集、USB CDC / WiFi UDP 双链路、二进制帧协议、采集日志工具和 PyQt 上位机。硬件侧主线是：

- `hardware/bno085_finger_flex/`：单指主 FPC，当前 PCB 为 rigid-island landing 草案，DRC 记录为 0 violations，但 schematic 仍需同步到 rigid-island 连接器方案。
- `hardware/bno085_rigid_island/`：可复用 BNO085 rigid sensor island 约束和 KiCad skeleton，下一步需要替换精确 BNO085 SIP footprint、放置 passives 并布线。
- `hardware/finger_interface_board/`：近端接口板，schematic 可读，PCB 仍是未布线机械骨架，不能直接投产。
- `firmware/current/finger_imu_multi_instance_firmware/`：当前四路 IMU 固件主线，包含本地 WiFi 配置。
- `host_tools/tools/`：采集、协议解析、PyQt 上位机和 MuJoCo 单指查看工具。

更详细状态见 `docs/project_docs/finger_flex_v1_execution_status.md` 和 `docs/project_docs/toolchain_status.md`。

## 目录内容

- `docs/`：顶层技术方案、硬件方案、验证设计，以及 `docs/` 下的项目文档、PRD、drawio 图。
- `firmware/current/`：当前固件主线。`wifi_config.h` 为本地台架配置，按交接需求保留。
- `firmware/legacy/`：单路、双路、四路早期固件和备份，供追溯。
- `host_tools/`：Python 依赖文件和上位机/采集工具源码。
- `hardware/`：清理后的 KiCad / EasyEDA 硬件源文件。已排除 `.mcp-backups`、KiCad 锁文件、pycache 和本地 UI 状态。
- `models/`：上位机默认使用的 DOGlove / Leap Hand MuJoCo 模型及来源说明。
- `validation_logs/`：现有 USB / WiFi / UDP 验证 CSV 和 summary CSV。
- `references/`：BNO080/BNO085 datasheet、schematic、弯曲传感器 datasheet 和产品参考 PDF。
- `FILE_MANIFEST.csv`：本交接目录内所有文件清单。

## 上位机快速运行

在项目根目录或本交接目录内准备 Python 环境：

```powershell
py -m pip install -r host_tools\requirements-host.txt
```

采集日志示例：

```powershell
py host_tools\tools\bno085_capture_log.py COM8 --duration-s 60 --csv validation_logs\new_capture.csv --summary-csv validation_logs\new_capture_summary.csv
```

打开 PyQt 上位机：

```powershell
py host_tools\tools\luxglove_host_app.py
```

MuJoCo 默认模型路径：

```text
models\doglove\hand_meshes\leap_hand\scene.xml
```

## 固件编译参考

STM32 BluePill：

```powershell
arduino-cli compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 firmware\current\finger_imu_multi_instance_firmware
```

ESP32-S3 N16R8：

```powershell
arduino-cli compile --fqbn esp32:esp32:esp32s3:FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi,USBMode=hwcdc,CDCOnBoot=default,UploadMode=default firmware\current\finger_imu_multi_instance_firmware
```

## 下一步优先级

1. 锁定精确 BNO085 SIP 料号和封装图。
2. 将 main FPC schematic 从直接 BNO085 方案同步为四个 rigid-island landing connector。
3. 完成 `bno085_rigid_island` 的精确 footprint、passives、straps 和布线。
4. 完成 `finger_interface_board` 的 footprint 放置和布线。
5. 使用 KiCad GUI 或安装 `kicad-cli` 后重新跑 ERC/DRC。
6. 按各硬件目录下的 `fabrication_release_manifest.csv` 生成投产文件。
7. 投 JLC/供应商前跑 DFM，确认 bend keepout、补强、coverlay 和 panel 要求。

## 未整体复制的原始参考目录

仓库根目录里还有较大的供应商/参考工程，例如 `IMU/`、`SZNO1/`、`BNO080 BNO085资料/` 的完整 Arduino 库、以及 `【冠拓电子】弯曲传感器模块资料-20K/` 的完整示例工程。这些没有整体放进交接包，原因是它们主要是第三方资料、示例工程或体积较大；交接包只复制了当前项目需要直接查阅的 datasheet 和核心源码/设计文件。
