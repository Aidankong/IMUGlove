# IMUGlove 五指无线数采手套产品说明与设计输入

版本：v0.1  
日期：2026-05-27  
定位：立项评审材料 + 硬件设计输入  
当前基线：16-IMU 直接扩展方案

## 1. 执行摘要

IMUGlove 是一款面向机器人遥操作、灵巧手数据采集和手部运动研究的五指无线数采手套。产品第一版基于当前已经跑通的单指四 IMU demo 扩展，不采用视觉相机或外部基站作为核心依赖，而是在手套本体上集成 16 颗 BNO085 九轴姿态融合 IMU，实现手指分节姿态采集、关节角估计、无线实时传输、上位机可视化、CSV 数据记录和 MuJoCo 仿真联动。

本阶段建议的正式产品 Alpha 架构为：

- 每只手套 16 个 IMU：1 个掌背/手腕参考 IMU，5 根手指各 3 个 IMU。
- ESP32-S3 掌背主控板：负责 SPI 采集、时间戳、关节角计算、USB CDC 调试和 WiFi UDP 实时传输。
- 五条可更换手指传感模块：每根手指一条 FPC/软排线组件，沿指背布置近节、中节、远节 IMU。
- 上位机：接收 USB 或 WiFi 数据，显示 IMU 状态、样本率、手指角度，记录 CSV，并向 MuJoCo/机器人侧转发手部姿态。
- 第一阶段不做力反馈、触觉反馈、绝对手部空间定位和量产外观结构，优先完成可靠数据采集闭环。

当前技术基础已经完成单指四 IMU 验证：ESP32-S3 N16R8、BNO085 多实例 SPI、USB CDC、WiFi UDP、上位机、CSV 采集和 MuJoCo 联动均已打通。下一阶段的核心任务是从 4 IMU 扩展到 16 IMU，并完成整手硬件设计、穿戴结构、供电安全和系统验收标准。

## 2. 产品定位

### 2.1 目标用户

- 机器人/灵巧手研发团队：采集人手动作并映射到机器人手或 MuJoCo 手模型。
- 学术/算法研究团队：采集多通道手部运动原始数据和关节角数据，用于模型训练、标定、姿态估计和遥操作研究。
- 内部实验室工程团队：需要可调试、可扩展、可复现实验数据的手部数采平台。

### 2.2 核心价值

- 相比纯视觉方案：不依赖相机视线，不受遮挡影响，适合机器人操作台、桌面遮挡、抓取道具等场景。
- 相比传统弯曲电阻方案：可以输出每个指段的三维姿态，便于构建相对旋转、关节角和手部运动学模型。
- 相比商业闭源手套：开放固件、协议、CSV、上位机和 MuJoCo 链路，便于内部算法和机器人系统集成。

### 2.3 非目标范围

Alpha 阶段暂不覆盖：

- 触觉/力反馈。
- 医疗诊断或康复评估认证。
- 防水、机洗、消费级外观 ID。
- 手掌在世界坐标中的高精度 6DoF 位置跟踪。
- 双手同步量产方案。
- BLE 低功耗协议优化。

## 3. 外部产品与技术对标

| 产品/资料 | 关键指标 | 对 IMUGlove 的启发 |
|---|---|---|
| [StretchSense MoCap Pro Fidelity](https://stretchsense.com/mocap-pro-fidelity/) | 26 个 stretch sensors，20 m 无线，8 h 续航，偏影视动捕 | 高端产品强调每个自由度都有传感覆盖、快速标定、长续航和软件工具链。 |
| [Rokoko Smartgloves II](https://www.rokoko.com/products/smartgloves-ii) | 每只手套 7 个传感器，IMU + EMF 融合，实时无线动捕 | 少量传感器 + 融合也能形成产品，但算法闭源；IMUGlove 先选择更直接的 16 IMU 研究平台路线。 |
| [MANUS Metagloves 规格对比](https://www.manus-meta.com/products/compare-gloves) | 5 个 EMF 6DoF 指尖传感器，120 Hz，USB-C/无线，约 50 ms 无线延迟，约 3 h 续航 | 机器人/研究产品需要明确采样率、无线延迟、连接方式、电池状态和可更换结构。 |
| [SenseGlove Nova 2 spec sheet](https://www.senseglove.com/wp-content/uploads/2022/04/2021-03-17_SenseGlove_specsheet_Nova.pdf) | 6DoF finger tracking，60-90 Hz，约 3 h 续航，约 350 g/只，支持 Unity/Unreal/ROS1 | 交互产品更重视软件生态和佩戴完整性；IMUGlove Alpha 应优先建立 ROS/MuJoCo/CSV 数据接口。 |
| [Hand pose wearable sensor survey](https://www.mdpi.com/1424-8220/20/4/1074) | 数据手套常用 bend、stretch、IMU、magnetic sensors；常见手模型为 26/27 DoF | 五指产品需要明确手部运动学模型、标定流程和传感器覆盖边界。 |

结论：IMUGlove 不追求 Alpha 阶段直接对标影视级动捕手套，而是做一款开放、低延迟、可验证、可扩展的机器人遥操作与科研数采手套。16-IMU 直接扩展方案能最大化复用当前 demo，并保留足够原始姿态信息用于后续算法改进。

## 4. 产品级需求

### 4.1 功能需求

| ID | 需求 | Alpha 指标 |
|---|---|---|
| FR-1 | 采集五指运动 | 单手 5 指，每指 3 个指段 IMU，掌背 1 个参考 IMU。 |
| FR-2 | 输出原始姿态 | 每个 IMU 输出 quaternion、状态、序号、host timestamp、sensor timestamp。 |
| FR-3 | 输出关节角 | 输出 thumb/index/middle/ring/little 的 3 个主关节角；可附带置信度和标定状态。 |
| FR-4 | 无线实时传输 | ESP32-S3 通过 WiFi UDP 向上位机发送二进制帧。 |
| FR-5 | 有线调试兜底 | USB CDC 保留上传、调试、日志和有线采集能力。 |
| FR-6 | 上位机显示 | 显示 16 路在线状态、samples/s、gap、错误计数和五指角度。 |
| FR-7 | 数据记录 | 支持 CSV 原始 IMU 数据、summary CSV 和 hand pose CSV。 |
| FR-8 | 仿真联动 | 上位机向 MuJoCo/机器人侧转发关节角或标准 hand pose packet。 |
| FR-9 | 标定 | 支持零位标定、手指轴向标定、重置、状态查询。 |
| FR-10 | 可靠恢复 | 单个 IMU 初始化失败或掉线后自动重试，不影响其他 IMU 持续输出。 |

### 4.2 性能需求

| ID | 指标 | Alpha 验收目标 |
|---|---|---|
| PR-1 | IMU 原始输出频率 | 16 路每路目标 100 Hz，60 s 验收每路 sample_count >= 5700。 |
| PR-2 | 采样间隔稳定性 | 每路 p95 gap <= 15 ms，max gap <= 30 ms。 |
| PR-3 | Hand pose 输出频率 | 目标 50-100 Hz。 |
| PR-4 | 端到端延迟 | USB 目标 <= 30 ms；WiFi 典型 <= 30 ms，验收上限 <= 50 ms。 |
| PR-5 | 无线范围 | 同实验室路由器下稳定 10 m；目标可扩展到 20 m。 |
| PR-6 | 续航 | Alpha >= 2 h；Beta 目标 >= 3 h。 |
| PR-7 | 重量 | Alpha 整只手套含电池目标 < 150 g；掌背电子模块目标 < 60 g。 |
| PR-8 | 安全温升 | 皮肤接触区域表面温度 < 45 C。 |
| PR-9 | 数据完整性 | 60 s WiFi 采集有效帧丢失率 < 1%，USB 采集无解析错误。 |

## 5. 系统架构

```mermaid
flowchart LR
    subgraph Glove["五指无线数采手套"]
        Battery["1S LiPo 电池"]
        PMU["充电/保护/电量计/3.3V 电源"]
        MCU["ESP32-S3 掌背主控"]
        PalmIMU["IMU00 掌背参考"]
        F0["Thumb 3 IMU"]
        F1["Index 3 IMU"]
        F2["Middle 3 IMU"]
        F3["Ring 3 IMU"]
        F4["Little 3 IMU"]
    end

    Battery --> PMU
    PMU --> MCU
    PMU --> PalmIMU
    PMU --> F0
    PMU --> F1
    PMU --> F2
    PMU --> F3
    PMU --> F4

    MCU <-->|SPI + CS + INT + RST| PalmIMU
    MCU <-->|14P finger module| F0
    MCU <-->|14P finger module| F1
    MCU <-->|14P finger module| F2
    MCU <-->|14P finger module| F3
    MCU <-->|14P finger module| F4

    MCU -->|USB CDC binary frames| Host["PC 上位机"]
    MCU -->|WiFi UDP 5011/5012| Host
    Host -->|UDP 5010 hand pose| Mujoco["MuJoCo / robot bridge"]
    Host -->|CSV logs| Dataset["数据集/实验记录"]
```

### 5.1 数据流

1. 每个 BNO085 输出 rotation vector 或后续配置的传感报告。
2. ESP32-S3 按 `INT` 事件服务各 IMU，读取 SH2/SHTP 数据。
3. 固件为每路 IMU 打 host timestamp，生成二进制 IMU frame。
4. 固件基于掌背参考和各指段相对姿态计算手指关节角，生成 hand pose frame。
5. 同一帧同时写 USB CDC 和 WiFi UDP。
6. 上位机用同一 BinaryFrameStream 解码 USB 或 UDP 数据。
7. 上位机显示状态、记录 CSV，并向 MuJoCo/机器人侧转发关节角。

### 5.2 当前 demo 基础

当前仓库已经具备以下基础：

- `finger_imu_multi_instance_firmware/`：四 BNO085 多实例固件，支持 STM32F103 和 ESP32-S3。
- USB CDC 与 WiFi UDP 双链路。
- 二进制帧协议：`A5 5A version type seq len payload xor`。
- inactive/stale IMU 自动重试。
- `tools/bno085_capture_log.py`：采集 CSV 与 summary。
- `tools/luxglove_host_app.py`：上位机显示和 MuJoCo 转发。
- `models/doglove/`：DOGlove/MuJoCo 模型资源。
- ESP32-S3 USB CDC 60 s 四 IMU 验收已通过：四路 sample_count 约 5980-6004，p95 gap 约 10.5 ms，max gap 约 20.5 ms。

## 6. 16-IMU 传感器布局

### 6.1 IMU ID 分配

| IMU ID | 位置 | 用途 |
|---:|---|---|
| 0 | 掌背/手腕参考 | 全手参考坐标、手掌姿态、所有手指相对姿态基准。 |
| 1 | Thumb proximal/metacarpal segment | 拇指 CMC 相关姿态。 |
| 2 | Thumb middle/proximal segment | 拇指 MCP 相关姿态。 |
| 3 | Thumb distal segment | 拇指 IP 相关姿态。 |
| 4 | Index proximal segment | 食指 MCP。 |
| 5 | Index middle segment | 食指 PIP。 |
| 6 | Index distal segment | 食指 DIP。 |
| 7 | Middle proximal segment | 中指 MCP。 |
| 8 | Middle middle segment | 中指 PIP。 |
| 9 | Middle distal segment | 中指 DIP。 |
| 10 | Ring proximal segment | 无名指 MCP。 |
| 11 | Ring middle segment | 无名指 PIP。 |
| 12 | Ring distal segment | 无名指 DIP。 |
| 13 | Little proximal segment | 小指 MCP。 |
| 14 | Little middle segment | 小指 PIP。 |
| 15 | Little distal segment | 小指 DIP。 |

### 6.2 关节角计算基线

非拇指四指：

- MCP：proximal segment 相对掌背参考的主屈伸角。
- PIP：middle segment 相对 proximal segment 的主屈伸角。
- DIP：distal segment 相对 middle segment 的主屈伸角。

拇指：

- CMC：thumb proximal/metacarpal segment 相对掌背参考。
- MCP：thumb middle/proximal segment 相对 thumb proximal/metacarpal segment。
- IP：thumb distal segment 相对 thumb middle/proximal segment。

说明：IMU 可以提供三维相对旋转，但人体关节角必须依赖穿戴轴向标定。Alpha 阶段只承诺主屈伸角稳定输出；拇指外展/内收、四指 splay 和精确 anatomically-constrained angle decomposition 作为 Beta 算法任务。

## 7. 硬件设计输入

### 7.1 总体硬件分解

| 模块 | 功能 | Alpha 设计建议 |
|---|---|---|
| 掌背主控板 | ESP32-S3、USB-C、电源、电量计、连接五指模块、掌背 IMU | 一块刚性 PCB 固定在手背或腕背。 |
| 五指传感模块 | 每指 3 颗 BNO085、去耦、MISO 保护、局部补强 | 每根手指独立可更换，14P FPC/软排线接口。 |
| 电池与电源 | 1S LiPo、充电、保护、3.3 V 稳压、IMU 电源开关 | 3.3 V IMU rail >= 1 A 峰值能力，支持 USB-C 充电。 |
| 结构载体 | 手套本体、指背固定、掌背外壳、应力释放 | Alpha 可用可拆绑带/纺织手套；Beta 再优化尺码和外观。 |

### 7.2 主控与总线

推荐主控：ESP32-S3 N16R8 或同级 ESP32-S3 模组。

推荐总线：

- BNO085 使用 SPI 模式。
- 全手共享 `SPI_SCK`、`SPI_MOSI`、`SPI_MISO`、`RST`。
- 16 路 `INT` 建议直接进 ESP32-S3 GPIO，保留事件驱动能力。
- 16 路 `CS` 建议通过 4-bit 地址 + enable 的 16 路低有效译码器实现，减少主控 pin 消耗。
- CS 译码器切换时先 disable，再改地址，再 enable，避免片选毛刺。
- 每颗 BNO085 MISO 到共享 `SPI_MISO` 前保留 1 k series resistor。
- 所有 finger module 上保留局部 0.1 uF + 1 uF 去耦。

备选：若最终 ESP32-S3 模组 GPIO 充足，也可 Alpha 阶段先用 16 路直接 CS + 16 路直接 INT，降低译码器调试复杂度；量产板再改 CS 译码。

### 7.3 手指 14P 模块接口

每根手指一条 14P 0.5 mm FPC/FFC 接口，建议统一 pinout：

| Pin | Net | 说明 |
|---:|---|---|
| 1 | `3V3_IMU` | 指端 IMU 电源。 |
| 2 | `GND` | 地。 |
| 3 | `SPI_SCK` | 共享 SPI clock。 |
| 4 | `SPI_MOSI` | 共享 MOSI。 |
| 5 | `SPI_MISO` | 共享 MISO，指端各 IMU 通过 series resistor 汇入。 |
| 6 | `RST` | 共享 BNO085 reset。 |
| 7 | `CS_A` | 本指 proximal/metacarpal IMU CS。 |
| 8 | `CS_B` | 本指 middle/proximal IMU CS。 |
| 9 | `CS_C` | 本指 distal IMU CS。 |
| 10 | `RESERVED_CS/ID` | 预留第 4 IMU、指尖扩展或模块 ID。 |
| 11 | `INT_A` | 本指 proximal/metacarpal IMU INT。 |
| 12 | `INT_B` | 本指 middle/proximal IMU INT。 |
| 13 | `INT_C` | 本指 distal IMU INT。 |
| 14 | `GND/SHIELD` | 地/屏蔽/应力释放参考。 |

掌背 IMU 放在主控板本地，不占用任何手指 FPC。

### 7.4 BNO085 与 FPC 风险

当前 KiCad 研究发现：本地 BNO085 SIP footprint 为 0.50 mm pitch、0.30 mm pad，pad 间仅 0.20 mm。若采用标准 0.10/0.10 mm FPC 规则，从相邻 pad 中间穿线需要 0.30 mm corridor，因此直接在标准双层 FPC 上扇出内侧 pad 不可行或高风险。

硬件 Alpha 建议：

1. 优先选择小型刚性 sensor island 或 rigid-flex island 承载 BNO085，再通过软排线连接掌背板。
2. 若坚持 BNO085 SIP 直接上整条 FPC，必须先锁定官方/供应商 land pattern，并确认 FPC 厂可支持更细线距、微孔或 HDI 工艺。
3. Alpha 允许使用现成 BNO085 小模块或小刚性转接板完成 16-IMU 系统验证，再推进定制 FPC。

相关仓库文件：

- `hardware/bno085_finger_flex/fanout_feasibility.md`
- `hardware/bno085_finger_flex/bno085_finger_flex.kicad_pcb`
- `hardware/finger_interface_board/interface_pinout.csv`

### 7.5 电源与电池

Alpha 电源建议：

- 电池：1S LiPo，容量 1200-2000 mAh。
- 充电：USB-C 输入，单节锂电充电管理，带充电/满电状态指示。
- 保护：过充、过放、过流、短路保护。
- 电量计：建议使用 MAX17048 或同类 fuel gauge，上位机显示 battery percent/voltage。
- 主电源：3.3 V buck-boost 或高效率 buck/boost，持续电流 >= 800 mA，峰值 >= 1 A。
- IMU rail：建议可由 ESP32-S3 控制 load switch，支持整组 IMU power-cycle recovery。
- USB 供电：插入 USB 时可供电调试，并可选择是否同时充电。

初步电流预算：

| 项目 | 估算 |
|---|---:|
| 16 颗 BNO085 | 160-240 mA |
| ESP32-S3 + WiFi | 80-250 mA，峰值更高 |
| LED/电源/裕量 | 30-80 mA |
| 总计 | 270-570 mA |

以 1500 mAh 电池估算，Alpha 可达约 2-3 h。实际续航需以整机功耗测试为准。

### 7.6 结构与穿戴

Alpha 结构建议：

- 掌背主控板固定在手背或腕背，避免影响抓握。
- 五根手指模块沿指背布置，动态弯折区不得有元件、过孔、焊盘、刚性补强边缘。
- IMU 区域需要局部补强，保证传感器姿态与指段相对固定。
- 每根手指模块应可更换，便于尺寸迭代和单指维修。
- 指根和掌背连接处必须有应力释放，避免反复弯折拉断 FPC。
- 至少支持 M 号成人右手 Alpha；后续再扩展 S/M/L 和左手版本。

## 8. 固件设计输入

### 8.1 固件基线

当前固件已经支持：

- STM32F103 和 ESP32-S3 target detection。
- 多 BNO085 独立 SH2/SHTP session。
- INT 事件驱动读取。
- inactive route 自动重试。
- stale IMU 自动 reinit。
- 二进制帧输出。
- WiFi UDP + USB CDC 双链路。
- UDP 命令监听。

16-IMU 扩展任务：

- `IMU_COUNT` 从 4 扩展到 16。
- 重新定义 `ImuRoute`：ID、finger_id、segment_id、CS select、INT pin。
- 抽象 CS 选择：支持 direct GPIO 和 decoder 两种后端。
- 增大或优化 event queue/ring buffer。
- 增加 per-finger hand pose 计算。
- 增加手套级 stats frame。
- 增加 battery/power status frame。
- 完成 8-IMU、12-IMU、16-IMU 分阶段压力测试。

### 8.2 协议扩展

保持现有二进制帧头：

```text
A5 5A version type seq len payload xor
```

现有帧继续兼容：

- `0x01` IMU sample
- `0x02` finger sample
- stats / log / command response frames

建议新增：

| Type | 名称 | 内容 |
|---:|---|---|
| `0x04` | hand pose | `host_us, target_us, calibration_id, flags, 5 fingers x 3 joint angles, optional confidence` |
| `0x05` | glove stats | 16 路 sample_count/gap/active/retry，加 WiFi/USB/battery 状态。 |
| `0x06` | calibration state | 零位、轴向标定、磁校准状态、标定版本。 |
| `0x07` | power status | battery_mv、battery_percent、charge_state、imu_rail_state。 |

命令集建议：

| 命令 | 行为 |
|---|---|
| `c` | 零位/当前姿态校准。 |
| `p` | 打印状态。 |
| `r` | 软复位 IMU sessions。 |
| `b` | 输出 binary protocol 状态。 |
| `v` | 输出版本/构建信息。 |
| `i` | 输出 IMU route map。 |
| `?` | 帮助。 |
| `C` | 进入多姿态标定流程。 |
| `P` | 输出 power/battery 状态。 |

## 9. 上位机与数据平台

### 9.1 上位机功能

Alpha 上位机继续基于 Python/PyQt：

- 支持 USB Serial 和 WiFi UDP 数据源切换。
- 显示 16 路 IMU 状态矩阵：active、samples/s、p95 gap、max gap、retry count。
- 显示五指 15 个主关节角。
- 显示 WiFi 状态、板端 IP、RSSI、UDP send fail count。
- 显示电池状态。
- 支持命令发送：校准、重启、状态查询、日志开关。
- 支持 MuJoCo 转发端口配置，默认保留 UDP `5010`。
- 支持 raw CSV、summary CSV、hand pose CSV。

### 9.2 数据文件

建议 CSV 输出：

- `imu_raw.csv`：每个 IMU 每帧四元数与状态。
- `hand_pose.csv`：每个 hand pose timestamp 下的 15 个关节角。
- `summary.csv`：每个 IMU 的 sample_count、mean/p95/max gap、drop/parse/error。
- `events.log`：retry、reinit、WiFi reconnect、calibration、battery warning。

建议数据集目录：

```text
logs/
  YYYYMMDD_session_name/
    metadata.json
    imu_raw.csv
    hand_pose.csv
    summary.csv
    events.log
```

`metadata.json` 至少包含：操作者、手套版本、固件版本、上位机版本、传感器布局、标定 ID、电池状态、WiFi/USB 模式、场景说明。

## 10. 标定方案

Alpha 标定分三层：

1. 零位标定：用户伸直手掌，记录每个 IMU 相对掌背参考的初始四元数。
2. 指段轴向标定：通过伸直、握拳、单指屈伸等姿态估计每个指段主弯曲轴。
3. 手部模型标定：输入手长、掌宽、各指节长度，映射到 MuJoCo 或机器人手模型。

标定输出：

- `calibration_id`
- 每个 IMU 的 mounting rotation offset。
- 每根手指的 flexion axis。
- 每个关节的零位、方向、限幅。
- 质量指标：标定动作是否完整、姿态是否稳定、异常 IMU 列表。

## 11. 测试与验收计划

### 11.1 已完成验证

| 项目 | 状态 |
|---|---|
| STM32/ESP32-S3 工具链 | 已安装并可编译。 |
| ESP32-S3 USB CDC 上传 | 已通过。 |
| ESP32-S3 四 IMU USB CDC 60 s 采集 | 已通过，约 100 Hz/路。 |
| WiFi UDP 无线链路 | 已跑通到上位机和 MuJoCo。 |
| 上位机显示与 MuJoCo 联动 | 已跑通。 |
| 单指 FPC KiCad 原理图 | ERC 0。 |
| 单指 FPC PCB bus spine | 无 copper short/clearance/crossing，BNO085 fanout 作为下一阶段设计输入。 |

### 11.2 Alpha 硬件 bring-up 阶段

| 阶段 | 目标 | 验收 |
|---|---|---|
| A0 | 4 IMU demo 基线冻结 | 当前结果可复现。 |
| A1 | 8 IMU bench harness | USB/WiFi 各 60 s，每路 >= 95 Hz。 |
| A2 | 16 IMU bench harness | USB/WiFi 各 60 s，每路 >= 95 Hz，p95 gap <= 15 ms。 |
| A3 | 掌背主控板 EVT | 16 路接口、电源、USB、WiFi、电量计、IMU rail switch 正常。 |
| A4 | 五指传感模块 EVT | 每根手指 3 IMU，弯折不掉线，指根应力释放有效。 |
| A5 | 整手 Alpha | 佩戴采集 10 min，MuJoCo 联动，CSV 完整，温升和续航达标。 |

### 11.3 出厂/实验验收指标

- 16 路 IMU 全部 active。
- 连续 60 s：每路 sample_count >= 5700。
- p95 gap <= 15 ms，max gap <= 30 ms。
- WiFi 模式 10 min：有效帧丢失率 < 1%。
- 手套静止 60 s：关节角漂移在可接受范围内，具体阈值需首版实测后锁定。
- 电池低电量告警正常。
- USB 插拔、WiFi 断连重连、IMU rail power-cycle 不导致固件死机。

## 12. 风险清单

| 风险 | 严重度 | 当前判断 | 缓解措施 |
|---|---|---|---|
| BNO085 直接上 FPC 扇出困难 | 高 | 已发现标准 0.10/0.10 双层 FPC 不适合直接穿 pad | Alpha 采用刚性 sensor island/模块；锁定真实 land pattern 后再评估。 |
| 16 个 BNO085 多实例内存/时序压力 | 高 | 4 路已通过，16 路未验证 | 分 8/12/16 路压力测试；优化 event queue 和 UDP batch。 |
| WiFi 拥塞导致丢包/延迟 | 中 | 当前实验室可用 | 保留 USB CDC；支持固定目标 IP；记录 drop/fail；后续可加 SoftAP/ESP-NOW。 |
| 磁干扰/姿态漂移 | 高 | BNO085 使用融合算法，环境磁场会影响绝对航向 | 主要使用相对姿态；提供零位重校准；记录 calibration status。 |
| 穿戴滑移导致角度误差 | 高 | IMU 与指段相对固定是关键 | 指背补强、绑带、定位套、标定质量评估。 |
| 拇指和 splay 模型不足 | 中 | 16 IMU 可输出三维姿态，但解剖角分解复杂 | Alpha 先主屈伸；Beta 加拇指/splay 标定或混合传感。 |
| 电池安全与温升 | 高 | 产品化必须处理 | 使用带保护电池、合规充电 IC、保险/限流、温升测试。 |
| FPC 耐久性 | 中 | 弯折区可靠性未验证 | 弯折寿命测试、应力释放、可更换手指模块。 |

## 13. 项目里程碑与交付物

### 13.1 Alpha 里程碑

| 里程碑 | 交付物 |
|---|---|
| M1 方案冻结 | 本文档、系统框图、16 IMU ID map、接口定义、验收标准。 |
| M2 16 IMU bench harness | 临时线束、扩展固件、16 路 USB/WiFi 60 s 采集报告。 |
| M3 掌背主控板 EVT | 原理图、PCB、BOM、Gerber、装配图、bring-up report。 |
| M4 五指传感模块 EVT | 五指 FPC/rigid island 设计、DFM、样件、单指/五指测试报告。 |
| M5 整手 Alpha | 可穿戴样机、上位机、MuJoCo 联动、10 min 数据集、问题清单。 |

### 13.2 硬件部门需要输入/决策

1. 是否接受 Alpha 使用刚性 sensor island/现成小模块验证 16 IMU，而不是立即强行做 BNO085 直接上 FPC。
2. 选择 ESP32-S3 模组型号、天线方案和主控板尺寸约束。
3. 选择 CS 方案：直接 GPIO 或 16 路译码器。
4. 选择电池容量、安装位置、充电方案和安全规范。
5. 确认 FPC 厂能力：线宽/线距、补强、coverlay、弯折寿命、SMT 贴装 BNO085 可行性。
6. 确认首版手套尺码与结构载体。

## 14. 推荐立项范围

建议立项名称：IMUGlove 五指无线数采手套 Alpha。

建议立项目标：

- 在 8-10 周内完成一只右手 Alpha 样机。
- 达到 16 路 IMU 100 Hz 级采集、WiFi/USB 双链路、上位机显示、CSV 记录和 MuJoCo 联动。
- 输出可供下一阶段 Beta 产品化的硬件风险清单、结构改进清单和数据质量报告。

建议不在 Alpha 承诺：

- 商业外观。
- 多尺码量产。
- 力反馈/触觉反馈。
- 医疗/消费级认证。
- 高精度全局手部位置追踪。

## 15. 附录：当前仓库关键文件

| 文件 | 说明 |
|---|---|
| `docs/finger_flex_v1_execution_status.md` | 当前单指和工具链执行状态。 |
| `docs/esp32_s3_migration.md` | ESP32-S3 迁移、pinout、WiFi、供电记录。 |
| `docs/finger_flex_v1_bringup_protocol.md` | 单指 bring-up 和验收流程。 |
| `hardware/bno085_finger_flex/` | 单指 FPC KiCad 与 fanout feasibility。 |
| `hardware/finger_interface_board/` | 近端接口板 KiCad 与 pinout。 |
| `finger_imu_multi_instance_firmware/` | 多 BNO085 固件。 |
| `tools/luxglove_host_app.py` | 上位机。 |
| `tools/bno085_capture_log.py` | 采集和 summary 生成。 |
| `models/doglove/` | MuJoCo/DOGlove 模型资源。 |
