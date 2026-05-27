# IMUGlove 五指无线数采手套 PRD 与工程设计输入

版本：v0.2
日期：2026-05-27
阶段：Alpha 立项评审 / EVT 前设计输入冻结草案
当前基线：16-IMU 直接扩展方案
目标读者：产品、硬件、结构、固件、算法、上位机、测试、供应链、质量

## 0. 文档控制与工程结论

### 0.1 版本记录

| 版本 | 日期 | 主要变化 |
|---|---|---|
| v0.1 | 2026-05-27 | 建立五指无线数采手套产品说明、16-IMU 架构、硬件/固件/上位机设计输入。 |
| v0.2 | 2026-05-27 | 按消费电子和数采手套产品立项方式补齐 PRD、法规合规、可靠性、DFM/DFT、制造测试、EVT/DVT/PVT 门槛与交付物。 |

### 0.2 是否符合正式产品设计规范

结论：v0.1 已具备技术方案和样机路线，但还不完全符合消费电子或专业数采手套类产品的正式立项文档要求。它已经说明了传感器架构、无线链路、上位机、MuJoCo 和部分硬件风险，但缺少以下工程化设计输入：

- 明确的产品版本、SKU、用户流程和非目标范围。
- 可验证的需求矩阵，覆盖功能、性能、体验、安全、可靠性、制造和服务。
- 法规合规路径，包括无线认证、EMC/ESD、电池安全、材料环保、USB-C、标签和数据安全。
- 工业设计、结构、纺织材料、皮肤接触、尺码和维修更换约束。
- DFM/DFA/DFT、端到端制造测试、量产追溯、出厂校准和质量门槛。
- EVT、DVT、PVT、MP 的工程阶段定义和退出条件。

本 v0.2 将文档升级为“PRD + 系统规格 + 工程设计输入”的合并文档。它可以用于正式立项评审，也可以作为硬件部门开始原理图、PCB、FPC、结构、电源和测试夹具设计的输入。Alpha 样机仍定位为工程验证样机，不承诺直接达到消费级量产、医疗认证或商用外观等级。

### 0.3 设计原则

- 先保证数据链路和可验证性，再做外观产品化。
- 16 个 IMU 直接覆盖五指和掌背，保留足够原始姿态信息。
- USB CDC 和 WiFi UDP 双链路并存，USB 用于烧录、调试和兜底，WiFi 用于无线采集和演示。
- 数据协议保持开放、可记录、可回放、可接入 MuJoCo/机器人系统。
- 手指传感模块可更换，降低 FPC、焊接、弯折和尺码迭代风险。
- 合规、安全、可靠性和制造测试从 Alpha 阶段开始预留，不推迟到量产前补救。

## 1. 产品定义与立项边界

### 1.1 产品一句话定义

IMUGlove 是一款面向机器人遥操作、灵巧手数据采集和手部运动研究的五指无线数采手套。它在手套本体上集成 16 颗 BNO085 九轴姿态融合 IMU，实时输出每个指段姿态、五指主关节角、设备状态和时间戳，并通过 WiFi/USB 接入上位机、CSV 数据集和 MuJoCo/机器人系统。

### 1.2 Alpha 目标

在 8-10 周内完成一只右手 Alpha 样机，达到以下目标：

- 16 路 IMU 全部可用，单路目标 100 Hz，支持 USB CDC 和 WiFi UDP 采集。
- 上位机显示 16 路在线状态、采样率、gap、错误计数、电池状态和五指关节角。
- 支持零位标定、基础指段轴向标定、CSV 记录和 MuJoCo 联动。
- 完成佩戴状态 10 min 采集、无线 60 s 验收、温升、续航和弯折初测。
- 输出下一阶段 Beta 产品化所需的硬件风险清单、结构改进清单和数据质量报告。

### 1.3 非目标范围

Alpha 阶段不承诺：

- 力反馈、触觉反馈、振动反馈。
- 医疗诊断、康复评估、人体治疗或任何医疗器械声明。
- 消费级防水、机洗、量产外观 ID。
- 高精度全局手部 6DoF 位置追踪。
- 双手同步量产方案。
- BLE 低功耗优化、云服务、手机 App。
- 对外销售所需的完整认证证书。

### 1.4 产品类型判断

Alpha 按“专业实验室数据采集设备”设计，工程纪律参考消费电子可穿戴设备。若后续进入对外销售，应按目标市场重新冻结法规清单、标签、说明书、包装、售后和质量体系要求。

## 2. 外部产品与技术对标

| 产品/资料 | 关键指标 | 对 IMUGlove 的启发 |
|---|---|---|
| [StretchSense MoCap Pro Fidelity](https://stretchsense.com/mocap-pro-fidelity/) | 26 个 stretch sensors，20 m 无线，8 h 续航，偏影视动捕 | 高端产品强调每个自由度都有传感覆盖、快速标定、长续航和软件工具链。 |
| [Rokoko Smartgloves II](https://www.rokoko.com/products/smartgloves-ii) | 每只手套 7 个传感器，IMU + EMF 融合，实时无线动捕 | 少量传感器 + 融合也能形成产品，但算法闭源；IMUGlove 先选择更直接的 16-IMU 研究平台路线。 |
| [MANUS Metagloves 规格对比](https://www.manus-meta.com/products/compare-gloves) | 5 个 EMF 6DoF 指尖传感器，120 Hz，USB-C/无线，约 50 ms 无线延迟，约 3 h 续航 | 机器人/研究产品需要明确采样率、无线延迟、连接方式、电池状态和可更换结构。 |
| [SenseGlove Nova 2 spec sheet](https://www.senseglove.com/wp-content/uploads/2022/04/2021-03-17_SenseGlove_specsheet_Nova.pdf) | 6DoF finger tracking，60-90 Hz，约 3 h 续航，约 350 g/只，支持 Unity/Unreal/ROS1 | 交互产品更重视软件生态和佩戴完整性；IMUGlove Alpha 应优先建立 ROS/MuJoCo/CSV 数据接口。 |
| [Hand pose wearable sensor survey](https://www.mdpi.com/1424-8220/20/4/1074) | 数据手套常用 bend、stretch、IMU、magnetic sensors；常见手模型为 26/27 DoF | 五指产品需要明确手部运动学模型、标定流程和传感器覆盖边界。 |

结论：IMUGlove Alpha 不直接对标影视级闭源动捕手套，而是做开放、低延迟、可复现实验数据的机器人遥操作与科研数采平台。16-IMU 直接扩展方案能最大化复用当前 demo，并保留后续算法优化空间。

## 3. 目标用户、场景与用户流程

### 3.1 目标用户

| 用户 | 主要诉求 | 成功标准 |
|---|---|---|
| 机器人/灵巧手研发团队 | 人手动作映射到机器人手或 MuJoCo 手模型 | 稳定输出五指关节角，可调试，可与现有控制栈连接。 |
| 算法/学术研究团队 | 采集多通道手部运动原始数据和关节角数据 | CSV 完整、时间戳清晰、标定可复现、异常可追溯。 |
| 内部实验室工程团队 | 快速搭建可改造的数采平台 | 开放固件和协议，硬件模块可更换，问题可定位。 |

### 3.2 核心场景

- 桌面灵巧手遥操作：用户戴手套抓取、捏合、旋钮、按键，上位机把手部姿态转发到 MuJoCo 或机器人控制器。
- 手部动作数据采集：记录多次示教动作，用于模仿学习、策略训练、手势识别或姿态估计算法。
- 传感器与结构验证：评估不同手指固定方式、FPC 走线、电池位置、无线链路和标定算法。

### 3.3 标准用户流程

1. 充电或接入电池，长按电源键启动。
2. 手套通过 WiFi 连接实验室路由器，USB CDC 可作为调试链路。
3. 上位机选择 USB 或 WiFi 数据源，确认 16 路 IMU 全部 active。
4. 用户佩戴手套，执行伸直手掌零位标定。
5. 执行握拳、单指屈伸等轴向标定动作。
6. 进入采集或遥操作模式，上位机显示关节角并记录 CSV。
7. 会话结束后保存 metadata、summary、events 和原始数据。
8. 若某路 IMU 异常，上位机显示具体 IMU ID、手指位置、retry/reinit 事件和排查建议。

## 4. 产品配置与版本规划

### 4.1 Alpha 配置

| 项目 | Alpha 配置 |
|---|---|
| 手别 | 右手一只。 |
| 尺码 | 成人 M 号工程样机，使用可调节绑带覆盖相邻手型。 |
| 传感器 | 16 x BNO085，掌背 1 个，五指各 3 个。 |
| 主控 | ESP32-S3 N16R8 或同级 ESP32-S3 模组。 |
| 连接 | USB CDC、WiFi UDP STA 模式。 |
| 供电 | 1S LiPo 电池 + USB-C 充电/调试。 |
| 上位机 | Windows Python/PyQt，CSV + MuJoCo UDP。 |
| 样机数量 | 建议 3-5 套，用于硬件 bring-up、算法、结构和可靠性并行。 |

### 4.2 尺码工程取值

Alpha 以成人 M 号右手为设计中心，采用可调固定方式，避免首版为多尺码开模。用于结构设计的初始覆盖范围如下，EVT 结束前需通过真实佩戴样本修正：

| 尺寸项 | Alpha 覆盖范围 |
|---|---|
| 手长，腕横纹到中指尖 | 175-195 mm |
| 掌宽，第二到第五掌骨区域 | 80-95 mm |
| 掌围 | 185-220 mm |
| 食指长度 | 65-80 mm |
| 中指长度 | 75-90 mm |
| 无名指长度 | 70-85 mm |
| 小指长度 | 55-70 mm |
| 拇指可调固定长度 | 55-75 mm |

### 4.3 后续版本

| 版本 | 目标 |
|---|---|
| Alpha | 单右手工程样机，证明 16-IMU 数据链路、佩戴采集和 MuJoCo 联动。 |
| Beta | 优化结构、尺码、电池、可靠性、标定算法和制造测试，形成可重复装配的小批量样机。 |
| Pilot | 小批量试产，冻结硬件、结构、测试夹具、包装、说明书和合规路径。 |
| MP | 若需要对外销售，完成目标市场认证、供应链和售后体系。 |

## 5. 需求矩阵

优先级定义：P0 为 Alpha 必须满足，P1 为 Alpha 强目标，P2 为 Beta 或后续增强。

| ID | 类别 | 需求 | Alpha 验收标准 | 验证方式 | 优先级 |
|---|---|---|---|---|---|
| FR-01 | 功能 | 采集五指运动 | 单手 5 指，每指 3 个指段 IMU，掌背 1 个参考 IMU。 | 16 路 bring-up 和 route map 检查。 | P0 |
| FR-02 | 功能 | 输出原始姿态 | 每路输出 quaternion、状态、序号、host timestamp、sensor timestamp。 | CSV 和协议解析测试。 | P0 |
| FR-03 | 功能 | 输出关节角 | 输出 thumb/index/middle/ring/little 的 3 个主关节角。 | 上位机和 MuJoCo 联动测试。 | P0 |
| FR-04 | 功能 | 无线实时传输 | ESP32-S3 通过 WiFi UDP 向上位机发送二进制帧。 | 60 s WiFi 采集。 | P0 |
| FR-05 | 功能 | 有线调试兜底 | USB CDC 保留烧录、日志、命令和采集能力。 | USB 8 s/60 s 采集。 | P0 |
| FR-06 | 功能 | 命令控制 | 支持校准、状态、重启、版本、route map、帮助命令。 | USB/WiFi 命令回环测试。 | P0 |
| FR-07 | 功能 | 数据记录 | 输出 raw CSV、summary CSV、hand pose CSV、events.log。 | 采集脚本与文件完整性检查。 | P0 |
| FR-08 | 功能 | 仿真联动 | 上位机向 MuJoCo/机器人侧转发关节角或 hand pose packet。 | MuJoCo 运动联动测试。 | P0 |
| FR-09 | 功能 | 单路故障隔离 | 单个 IMU 初始化失败或掉线不影响其他 IMU 持续输出。 | 拔断/断电单路故障注入。 | P1 |
| PR-01 | 性能 | IMU 输出频率 | 16 路每路目标 100 Hz，60 s 每路 sample_count >= 5700。 | USB/WiFi 60 s summary。 | P0 |
| PR-02 | 性能 | 采样稳定性 | 每路 p95 gap <= 15 ms，max gap <= 30 ms。 | summary CSV。 | P0 |
| PR-03 | 性能 | Hand pose 输出频率 | 目标 50-100 Hz。 | 上位机统计。 | P0 |
| PR-04 | 性能 | 端到端延迟 | USB 目标 <= 30 ms；WiFi 验收上限 <= 50 ms。 | 时间戳打点或高速视频对比。 | P1 |
| PR-05 | 性能 | 无线范围 | 同实验室路由器下稳定 10 m，无遮挡目标 20 m。 | 距离场景采集。 | P1 |
| PR-06 | 性能 | 续航 | Alpha >= 2 h，Beta 目标 >= 3 h。 | 满电到低电量告警测试。 | P1 |
| PR-07 | 性能 | 重量 | Alpha 整只手套含电池目标 < 150 g，掌背电子模块目标 < 60 g。 | 称重。 | P1 |
| PR-08 | 性能 | 温升 | 皮肤接触区域表面温度 < 45 C。 | 热像仪或热电偶。 | P0 |
| UX-01 | 体验 | 启动到可采集 | 从上电到 16 路 active 并开始输出 <= 10 s。 | 多次上电统计。 | P1 |
| UX-02 | 体验 | 标定时间 | 基础标定流程 <= 2 min。 | 3 名用户试用。 | P1 |
| UX-03 | 体验 | 佩戴舒适性 | 10 min 佩戴不明显压痛，不影响抓握常见物体。 | 试戴记录。 | P1 |
| HW-01 | 硬件 | 手指模块可更换 | 单指模块可独立更换，连接器有方向和防呆标识。 | 装配验证。 | P0 |
| HW-02 | 硬件 | 电源安全 | 电池具备过充、过放、过流、短路保护，IMU rail 可控。 | 电源测试。 | P0 |
| HW-03 | 硬件 | 测试点 | 关键电源、SPI、RST、CS/INT、USB、battery nets 有可触达测试点。 | DFT review。 | P0 |
| REL-01 | 可靠性 | 动态弯折 | 手指模块弯折 10,000 次后仍能通过 60 s 采集。 | 弯折夹具。 | P1 |
| REL-02 | 可靠性 | 连接器插拔 | 手指连接器插拔 30 次后接触稳定。 | 插拔寿命测试。 | P1 |
| REL-03 | 可靠性 | 湿热/汗液 | 40 C、90% RH、24 h 后功能正常；汗液污染后擦拭恢复。 | 环境箱/模拟汗液初测。 | P2 |
| MFG-01 | 制造 | 出厂测试 | 单套 EOL 测试 <= 5 min，输出序列号、测试结果和校准文件。 | 工装演练。 | P1 |
| MFG-02 | 制造 | 可追溯 | PCBA、手指模块、电池和整机有 SN/QR 绑定。 | 追溯表检查。 | P1 |

## 6. 整机系统架构

```mermaid
flowchart LR
    subgraph Glove["IMUGlove 手套本体"]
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

    MCU <-->|"SPI + CS + INT + RST"| PalmIMU
    MCU <-->|"14P finger module"| F0
    MCU <-->|"14P finger module"| F1
    MCU <-->|"14P finger module"| F2
    MCU <-->|"14P finger module"| F3
    MCU <-->|"14P finger module"| F4

    MCU -->|"USB CDC binary frames"| Host["PC 上位机"]
    MCU -->|"WiFi UDP 5011/5012"| Host
    Host -->|"UDP 5010 hand pose"| Mujoco["MuJoCo / robot bridge"]
    Host -->|"CSV logs"| Dataset["数据集/实验记录"]
```

### 6.1 数据流

1. 每个 BNO085 输出 rotation vector 或后续配置的传感报告。
2. ESP32-S3 按 `INT` 事件服务各 IMU，读取 SH2/SHTP 数据。
3. 固件为每路 IMU 打 host timestamp，生成二进制 IMU frame。
4. 固件基于掌背参考和各指段相对姿态计算手指关节角，生成 hand pose frame。
5. 同一帧同时写 USB CDC 和 WiFi UDP。
6. 上位机用同一 BinaryFrameStream 解码 USB 或 UDP 数据。
7. 上位机显示状态、记录 CSV，并向 MuJoCo/机器人侧转发关节角。

### 6.2 当前 demo 基础

当前仓库已经具备以下基础：

- `finger_imu_multi_instance_firmware/`：四 BNO085 多实例固件，支持 STM32F103 和 ESP32-S3。
- USB CDC 与 WiFi UDP 双链路。
- 二进制帧协议：`A5 5A version type seq len payload xor`。
- inactive/stale IMU 自动重试。
- `tools/bno085_capture_log.py`：采集 CSV 与 summary。
- `tools/luxglove_host_app.py`：上位机显示和 MuJoCo 转发。
- `models/doglove/`：DOGlove/MuJoCo 模型资源。
- ESP32-S3 USB CDC 60 s 四 IMU 验收已通过：四路 sample_count 约 5980-6004，p95 gap 约 10.5 ms，max gap 约 20.5 ms。
- ESP32-S3 WiFi UDP 已可连接上位机和 MuJoCo。

## 7. 16-IMU 传感器与手部模型

### 7.1 IMU ID 分配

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

### 7.2 关节角计算基线

非拇指四指：

- MCP：proximal segment 相对掌背参考的主屈伸角。
- PIP：middle segment 相对 proximal segment 的主屈伸角。
- DIP：distal segment 相对 middle segment 的主屈伸角。

拇指：

- CMC：thumb proximal/metacarpal segment 相对掌背参考。
- MCP：thumb middle/proximal segment 相对 thumb proximal/metacarpal segment。
- IP：thumb distal segment 相对 thumb middle/proximal segment。

说明：IMU 可以提供三维相对旋转，但人体关节角必须依赖穿戴轴向标定。Alpha 阶段只承诺主屈伸角稳定输出；拇指外展/内收、四指 splay 和 anatomically-constrained angle decomposition 作为 Beta 算法任务。

## 8. 硬件设计输入

### 8.1 总体硬件分解

| 模块 | 功能 | Alpha 设计建议 |
|---|---|---|
| 掌背主控板 | ESP32-S3、USB-C、电源、电量计、连接五指模块、掌背 IMU | 一块刚性 PCB 固定在手背或腕背。 |
| 五指传感模块 | 每指 3 颗 BNO085、去耦、MISO 保护、局部补强 | 每根手指独立可更换，14P FPC/软排线接口。 |
| 电池与电源 | 1S LiPo、充电、保护、3.3 V 稳压、IMU 电源开关 | 3.3 V IMU rail >= 1 A 峰值能力，支持 USB-C 充电。 |
| 结构载体 | 手套本体、指背固定、掌背外壳、应力释放 | Alpha 使用可拆绑带/纺织手套，Beta 优化尺码和外观。 |

### 8.2 主控与总线

推荐主控：ESP32-S3 N16R8 或同级 ESP32-S3 模组。

推荐总线：

- BNO085 使用 SPI 模式。
- 全手共享 `SPI_SCK`、`SPI_MOSI`、`SPI_MISO`、`RST`。
- 16 路 `INT` 建议直接进 ESP32-S3 GPIO，保留事件驱动能力。
- 16 路 `CS` 可直接 GPIO，也可通过 4-bit 地址 + enable 的 16 路低有效译码器减少 pin 消耗。
- CS 译码器切换时先 disable，再改地址，再 enable，避免片选毛刺。
- 每颗 BNO085 MISO 到共享 `SPI_MISO` 前保留 1 k series resistor。
- 所有 finger module 上保留局部 0.1 uF + 1 uF 去耦。
- 掌背主控板预留 SWD/JTAG 或 ESP32 调试接口、UART 日志口和 boot/reset 入口。

### 8.3 手指 14P 模块接口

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

### 8.4 BNO085 与 FPC 风险

当前 KiCad 研究发现：本地 BNO085 SIP footprint 为 0.50 mm pitch、0.30 mm pad，pad 间仅 0.20 mm。若采用标准 0.10/0.10 mm FPC 规则，从相邻 pad 中间穿线需要 0.30 mm corridor，因此直接在标准双层 FPC 上扇出内侧 pad 不可行或高风险。

硬件 Alpha 建议：

1. 优先选择小型刚性 sensor island 或 rigid-flex island 承载 BNO085，再通过软排线连接掌背板。
2. 若坚持 BNO085 SIP 直接上整条 FPC，必须先锁定官方/供应商 land pattern，并确认 FPC 厂可支持更细线距、微孔或 HDI 工艺。
3. Alpha 允许使用现成 BNO085 小模块或小刚性转接板完成 16-IMU 系统验证，再推进定制 FPC。

相关仓库文件：

- `hardware/bno085_finger_flex/fanout_feasibility.md`
- `hardware/bno085_finger_flex/bno085_finger_flex.kicad_pcb`
- `hardware/finger_interface_board/interface_pinout.csv`

### 8.5 电源与电池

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

以 1500 mAh 电池估算，Alpha 可达约 2-3 h。实际续航以整机功耗测试为准。

### 8.6 结构、ID 与材料设计输入

Alpha 结构建议：

- 掌背主控板固定在手背或腕背，避免影响抓握。
- 五根手指模块沿指背布置，动态弯折区不得有元件、过孔、焊盘、刚性补强边缘。
- IMU 区域需要局部补强，保证传感器姿态与指段相对固定。
- 每根手指模块应可更换，便于尺寸迭代和单指维修。
- 指根和掌背连接处必须有应力释放，避免反复弯折拉断 FPC。
- 外壳边缘倒角，避免刮手、刮线、划伤桌面或机器人夹具。
- 皮肤接触材料优先选择低刺激、可擦拭、耐汗液的织物或包胶。
- 电子模块与皮肤之间设置隔热层或空气间隙，避免热集中。
- 电池固定位置不应压迫掌心，不应影响手腕弯曲。

## 9. 固件、协议与无线链路

### 9.1 固件基线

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

### 9.2 协议扩展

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

### 9.3 WiFi 设计输入

- v1 使用同一路由器 STA 模式，不做 SoftAP 配网。
- 默认 UDP 数据端口 `5011`，命令端口 `5012`。
- 默认广播到局域网，也支持配置固定电脑 IP。
- USB CDC 与 WiFi 发送同一套二进制帧，不改变协议。
- 串口启动日志打印 WiFi SSID、板端 IP、目标 IP/端口、send fail count、RSSI。
- 上位机 WiFi 模式保留 MuJoCo UDP `5010`，避免端口冲突。
- WiFi 配置文件 `wifi_config.h` 不入仓，仓库只保留 `wifi_config.h.example`。

## 10. 上位机与数据平台

### 10.1 上位机功能

Alpha 上位机继续基于 Python/PyQt：

- 支持 USB Serial 和 WiFi UDP 数据源切换。
- 显示 16 路 IMU 状态矩阵：active、samples/s、p95 gap、max gap、retry count。
- 显示五指 15 个主关节角。
- 显示 WiFi 状态、板端 IP、RSSI、UDP send fail count。
- 显示电池状态。
- 支持命令发送：校准、重启、状态查询、日志开关。
- 支持 MuJoCo 转发端口配置，默认保留 UDP `5010`。
- 支持 raw CSV、summary CSV、hand pose CSV。

### 10.2 数据文件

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

### 10.3 数据安全与隐私

- Alpha 默认局域网内 UDP 明文传输，只用于受控实验室网络。
- 实验数据目录不得默认包含姓名、联系方式、视频人脸或其他个人敏感信息。
- 若后续对外试用，需增加参与者编号、授权记录、数据删除流程和访问权限控制。
- WiFi SSID/密码、实验室 IP 和人员信息不得提交到 GitHub。

## 11. 标定与数据质量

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

数据质量指标：

- 静止 60 s 关节角漂移记录到 summary。
- 单指屈伸动作中相邻指段相对角变化方向一致。
- 相同动作三次重复的峰值角度误差记录到 calibration report。
- 所有异常数据段必须能通过 events.log 追溯到 retry、reinit、WiFi drop 或电量事件。

## 12. 法规、合规与安全设计输入

本节是工程设计输入，不替代第三方认证实验室判断。目标市场冻结后，需要由认证机构确认适用标准和测试计划。

### 12.1 法规合规路径

| 领域 | 适用原因 | Alpha 设计输入 |
|---|---|---|
| 无线认证 | ESP32-S3 WiFi 发射 | 若使用模组，优先选带 FCC/CE/SRRC 认证资料的模组；若自定义天线或改射频路径，重新评估整机认证。参考 [FCC EAS equipment authorization data](https://catalog.data.gov/dataset/eas-equipment-authorization-grantee-registrations)、[EU Radio Equipment Directive](https://single-market-economy.ec.europa.eu/sectors/electrical-and-electronic-engineering-industries-eei/radio-equipment-directive-red_en)。 |
| 中国无线 | 在中国销售或试用带无线发射设备 | 评估无线电发射设备型号核准要求，产品标签和说明书需保留型号、频段、功率信息。 |
| EMC/ESD | USB、WiFi、电池和长线 FPC 易受干扰 | 预留 ESD 防护、外壳接地/屏蔽、测试点；DVT 做静电、辐射和抗扰度预测试。 |
| 电池与运输 | 使用锂电池 | 使用带保护电芯，确认供应商提供 UN38.3 运输资料；参考 [IATA lithium battery guidance](https://www.iata.org/en/programs/cargo/dgr/lithium-batteries/)。 |
| 材料环保 | 电子产品和皮肤接触材料 | BOM 需收集 RoHS/REACH 声明；参考 [EU RoHS](https://environment.ec.europa.eu/topics/waste-and-recycling/rohs-directive_en) 和 [EU REACH](https://environment.ec.europa.eu/topics/chemicals/reach-regulation_en)。 |
| USB-C | 充电、调试和供电 | CC 电阻、ESD、过流保护、插拔寿命和线缆兼容性纳入设计 review。 |
| 皮肤接触 | 手套长时间佩戴 | 织物、胶、包胶、绑带材料需记录供应商和材质；避免乳胶过敏风险，支持酒精棉片擦拭初步清洁。 |
| 标签/说明书 | 产品识别、警示和售后 | 整机 SN/QR、输入电压、电池警示、无线信息、非医疗用途声明纳入 Pilot 阶段文件。 |

### 12.2 安全需求

- 电池不得直接靠近裸露焊点或尖锐结构，必须有固定和绝缘。
- 充电路径具备过流、过压、热保护或等效保护策略。
- 皮肤接触区域表面温度 < 45 C。
- 电池低电量、电源异常、IMU rail 异常时，上位机显示警告并停止把异常数据标为有效。
- USB 接入电脑时，外部电池和 USB 供电路径不得反灌。
- 手指 FPC 断裂、短路或单指模块拔出时，不应造成主控板烧毁。
- 外壳和连接器边缘倒角，避免刮伤皮肤或割断线缆。

## 13. 可靠性与验证计划

### 13.1 已完成验证

| 项目 | 状态 |
|---|---|
| STM32/ESP32-S3 工具链 | 已安装并可编译。 |
| ESP32-S3 USB CDC 上传 | 已通过。 |
| ESP32-S3 四 IMU USB CDC 60 s 采集 | 已通过，约 100 Hz/路。 |
| WiFi UDP 无线链路 | 已跑通到上位机和 MuJoCo。 |
| 上位机显示与 MuJoCo 联动 | 已跑通。 |
| 单指 FPC KiCad 原理图 | ERC 0。 |
| 单指 FPC PCB bus spine | 无 copper short/clearance/crossing，BNO085 fanout 作为下一阶段设计输入。 |

### 13.2 Alpha bring-up 阶段

| 阶段 | 目标 | 验收 |
|---|---|---|
| A0 | 4 IMU demo 基线冻结 | 当前结果可复现。 |
| A1 | 8 IMU bench harness | USB/WiFi 各 60 s，每路 >= 95 Hz。 |
| A2 | 16 IMU bench harness | USB/WiFi 各 60 s，每路 >= 95 Hz，p95 gap <= 15 ms。 |
| A3 | 掌背主控板 EVT | 16 路接口、电源、USB、WiFi、电量计、IMU rail switch 正常。 |
| A4 | 五指传感模块 EVT | 每根手指 3 IMU，弯折不掉线，指根应力释放有效。 |
| A5 | 整手 Alpha | 佩戴采集 10 min，MuJoCo 联动，CSV 完整，温升和续航达标。 |

### 13.3 可靠性测试清单

| 测试 | Alpha 目标 | 失败判定 |
|---|---|---|
| 16 路 60 s USB 采集 | 每路 sample_count >= 5700，p95 gap <= 15 ms，max gap <= 30 ms | 任一路掉线、解析错误持续出现或 gap 超限。 |
| 16 路 60 s WiFi 采集 | 同 USB 指标，有效帧丢失率 < 1% | 丢包超限、上位机断流、命令无响应。 |
| 佩戴 10 min 采集 | MuJoCo 联动正常，CSV 完整，retry 不持续超过 5 s | 温升、断线、滑移导致明显异常。 |
| 上电/复位循环 | 20 次上电/复位后 16 路 active | 任一路多次无法初始化。 |
| 单指模块插拔 | 30 次插拔后功能正常 | 接触不良或锁扣损伤。 |
| 手指动态弯折 | 10,000 次弯折后通过 60 s 采集 | FPC 断裂、阻抗异常、焊点脱落。 |
| 跌落初测 | 掌背模块 1 m 木桌高度跌落后功能正常 | 外壳破裂、电池松脱、USB/连接器损伤。 |
| 湿热初测 | 40 C、90% RH、24 h 后功能正常 | 腐蚀、短路、采集异常。 |
| ESD 预测试 | USB、外壳、连接器接触点不导致永久损坏 | 死机不可恢复或硬件损坏。 |
| 温升 | 最高皮肤接触温度 < 45 C | 超温或局部热集中。 |
| 续航 | 满电连续 WiFi 采集 >= 2 h | 低于目标或电压跌落导致重启。 |

## 14. DFM、DFA 与 DFT

### 14.1 DFM 设计输入

- 掌背主控板采用常规刚性 PCB，尽量避免 Alpha 直接上复杂刚挠结合大板。
- BNO085 sensor island 与 FPC 的连接处需要明确补强、过渡区和最小弯折半径。
- FPC 动态弯折区不得放置元件、过孔、焊盘、锐角铜皮和厚铜堆叠。
- FPC 厂能力需提前锁定线宽/线距、coverlay、补强、阻焊开窗、SMT 贴片能力和弯折建议。
- 所有连接器、按键、USB-C 和电池座需要留出装配工具空间。
- 掌背外壳需要留出 reset/boot、LED、充电口和标签区域。

### 14.2 DFT 设计输入

| 测试项 | 设计要求 |
|---|---|
| 电源 | `VBAT`、`5V_USB`、`3V3_SYS`、`3V3_IMU`、charger status、fuel gauge I2C 测试点。 |
| 主控 | USB 下载、UART log、boot/reset 触点、固件版本读取。 |
| SPI | `SCK`、`MOSI`、`MISO`、`RST` 和每指 CS/INT 分组测试点。 |
| IMU | 固件自检输出 16 路 who/status/report rate。 |
| WiFi | 工装网络下自动连接并发送固定测试帧。 |
| 电池 | 读取电压、电量、充电状态和低电量告警。 |
| 标定 | EOL 生成 calibration seed 和 SN 绑定文件。 |

### 14.3 出厂测试流程

1. 扫描 PCBA SN 和五根手指模块 SN。
2. 烧录固件，读取版本和构建哈希。
3. 电源测试：USB、电池、3.3 V rails、电量计。
4. IMU scan：确认 16 路 route map、active 状态和 report rate。
5. USB 8 s 采集：检查解析、sample_count、gap。
6. WiFi 8 s 采集：检查连接、RSSI、send fail、UDP 接收。
7. 基础零位姿态检查：手套平放，姿态范围在初始阈值内。
8. 写入或生成出厂校准文件。
9. 输出 EOL report，绑定整机 SN、PCBA SN、模块 SN、固件版本和测试结果。

目标：Alpha EOL <= 10 min，Beta EOL <= 5 min。

## 15. 工程阶段与退出条件

| 阶段 | 主要目标 | 退出条件 |
|---|---|---|
| TR0 立项 | 冻结 PRD、16-IMU 架构、Alpha 边界和验收指标 | 本文档评审通过，硬件关键决策有 owner 和日期。 |
| TR1 16-IMU bench | 线束或模块方式完成 16 路数据链路 | USB/WiFi 60 s 通过，问题清单闭环到 EVT 输入。 |
| EVT | 验证电子设计、FPC/模块、供电、结构可装配 | 3 套样机通过 A3/A4/A5，主要硬件问题有修订方案。 |
| DVT | 验证可靠性、合规预测试、用户流程和数据质量 | 可靠性测试达成，合规风险可控，标定流程稳定。 |
| PVT | 验证制造流程、治具、EOL、追溯和包装 | 小批量良率、测试时间、返修流程达到 Pilot 要求。 |
| MP | 量产 | 目标市场认证、供应链、售后、说明书和质量体系完成。 |

## 16. 风险清单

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
| 量产装配一致性 | 中 | 手套、FPC、绑带和 IMU 方向会影响数据 | 治具定位、SN 绑定、出厂校准和装配 SOP。 |
| 合规返工 | 中 | Alpha 还不是认证设计 | 早期选择认证模组、保留 ESD/EMC 设计、Pilot 前做预测试。 |

## 17. 硬件部门评审输入

需要硬件部门在 TR0/TR1 期间给出工程决策：

1. Alpha 是否接受刚性 sensor island/现成小模块验证 16 IMU，再推进定制 FPC。
2. ESP32-S3 模组型号、天线方案、认证资料和掌背主控板尺寸约束。
3. CS 方案：16 路直接 GPIO 或 16 路译码器。
4. 3.3 V IMU rail 电源拓扑、load switch、保险/限流和电量计方案。
5. 电池容量、安装位置、连接器、保护板和充电安全方案。
6. FPC 厂能力：线宽/线距、补强、coverlay、弯折寿命、SMT 贴装 BNO085 可行性。
7. 首版手套载体、尺码、绑带、外壳固定方式和材料。
8. EVT 样机数量、BOM 采购周期、SMT 和 FPC 打样周期。
9. EOL 测试夹具接口、测试点排布和追溯字段。

## 18. 项目里程碑与交付物

| 里程碑 | 交付物 |
|---|---|
| M1 方案冻结 | 本文档、系统框图、16 IMU ID map、接口定义、验收标准、风险清单。 |
| M2 16 IMU bench harness | 临时线束、扩展固件、16 路 USB/WiFi 60 s 采集报告。 |
| M3 掌背主控板 EVT | 原理图、PCB、BOM、Gerber、装配图、bring-up report、DFT review。 |
| M4 五指传感模块 EVT | 五指 FPC/rigid island 设计、DFM、样件、单指/五指测试报告。 |
| M5 整手 Alpha | 可穿戴样机、上位机、MuJoCo 联动、10 min 数据集、温升/续航/弯折初测。 |
| M6 Beta 输入包 | 修订 PRD、硬件 ECO、结构改进、可靠性报告、制造测试方案和成本评估。 |

## 19. 成本与供应链初始约束

Alpha 不以 BOM 成本最低为第一目标，但需要记录成本驱动项：

- 16 颗 BNO085 是最大单项成本和供货风险。
- ESP32-S3 模组优先选择认证资料齐全、供应稳定的型号。
- 手指模块可更换会增加连接器和装配成本，但能显著降低维修和迭代成本。
- 电池、充电 IC、保护方案和外壳材料不能通过牺牲安全来降本。
- 每套样机必须记录实际 BOM、替代料和采购链接，Beta 阶段再做成本优化。

Beta 前建议输出目标成本结构：

| 成本项 | 需要跟踪 |
|---|---|
| 传感器 | BNO085 单价、替代 IMU、采购周期。 |
| 主控与无线 | ESP32-S3 模组、天线、晶振、Flash/PSRAM。 |
| PCB/FPC | 掌背板、手指模块、补强、SMT、良率。 |
| 电源/电池 | 电池、充电、电量计、保护、电源转换。 |
| 结构/纺织 | 手套、绑带、外壳、固定件、胶粘材料。 |
| 制造测试 | 治具、测试时间、校准时间、返修成本。 |

## 20. 附录：当前仓库关键文件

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
