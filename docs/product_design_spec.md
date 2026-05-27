# IMUGlove 五指无线数采手套 PRD 与工程设计输入

版本：v0.3
日期：2026-05-27
阶段：Alpha 样机开发 PRD + Beta 产品化设计输入
当前方案：16-IMU 直接扩展，ESP32-S3 主控，USB CDC + WiFi UDP 双链路
展示版：`docs/product_design_prd.html`
目标读者：产品、硬件、结构、固件、算法、上位机、测试、供应链、质量、项目管理

## 0. 文档控制与结论

### 0.1 版本记录

| 版本 | 日期 | 主要变化 |
|---|---|---|
| v0.1 | 2026-05-27 | 建立五指无线数采手套产品说明、16-IMU 架构、硬件/固件/上位机设计输入。 |
| v0.2 | 2026-05-27 | 补齐 PRD、法规合规、可靠性、DFM/DFT、制造测试、EVT/DVT/PVT 门槛与交付物。 |
| v0.3 | 2026-05-27 | 重构为模块级工程 PRD，明确每个模块的设计形态、接口、开发需求、交付物、测试验收和 Beta/量产演进，并增加 HTML 展示版。 |

### 0.2 评审结论

v0.2 具备正式立项骨架，但对工程落地仍偏粗：硬件工程师无法直接确认掌背板尺寸、接口数量、电源 rail、测试点；结构工程师无法直接确认手套形态、固定方式和应力释放；固件工程师无法直接确认 16-IMU route、任务边界和故障恢复；上位机工程师无法直接确认界面布局、采集文件和验收脚本。因此 v0.3 将 PRD 升级为“模块级产品设计输入”。

本 PRD 的使用方式：

- Alpha 层：工程团队拿到后可以拆任务开发一只右手 16-IMU 工程样机。
- Beta 层：每个模块都保留产品化演进约束，避免 Alpha 方案堵死量产路径。
- HTML 层：用于立项评审、跨部门沟通和视觉化讲解，Markdown 仍是正式文本源。

### 0.3 关键产品判断

- 产品类型：专业实验室手部数采设备，工程纪律参考消费电子可穿戴设备。
- Alpha 目标：证明 16 路 IMU、无线/有线传输、标定、CSV、MuJoCo 联动和可穿戴结构。
- Beta 目标：提升佩戴一致性、标定稳定性、可靠性、制造测试和小批量可重复装配。
- 量产目标：在确定销售市场后完成认证、包装、售后、供应链和质量体系。
- 当前推荐路线：16-IMU 直接扩展，不在 Alpha 引入力反馈、触觉反馈、视觉追踪或 BLE 低功耗协议。

## 1. 外部调研与产品标杆

### 1.1 商业产品对标

| 产品/资料 | 公开指标/特征 | 对 IMUGlove 的工程启发 |
|---|---|---|
| [Rokoko Smartgloves II](https://www.rokoko.com/products/smartgloves-ii) | 面向动捕内容生产，强调无线实时、手指捕捉、软件生态和低设置成本。 | 数据手套产品不能只给原始数据，必须给用户可理解的连接状态、校准流程、可视化和动作输出。 |
| [MANUS Metagloves 规格对比](https://www.manus-meta.com/products/compare-gloves) | 强调低延迟、无线/USB、可换电池、专业动捕和机器人集成。 | 专业用户会关心延迟、采样率、续航、可维护性、SDK/数据接口，而不只是传感器数量。 |
| [StretchSense MoCap Pro Fidelity](https://stretchsense.com/mocap-pro-fidelity/) | 强调高自由度、20 m 无线、8 h 续航和影视级工作流。 | 如果要产品化，续航、无线范围、软件工作流和快速校准会成为产品竞争指标。 |
| [SenseGlove Nova 2 spec sheet](https://www.senseglove.com/wp-content/uploads/2022/04/2021-03-17_SenseGlove_specsheet_Nova.pdf) | 面向交互和训练，强调手指追踪、无线、SDK、Unity/Unreal/ROS 支持和续航。 | 机器人/仿真场景需要明确 MuJoCo/ROS/Unity 等输出接口，不能只停留在 CSV。 |
| [Hand pose wearable sensor survey](https://www.mdpi.com/1424-8220/20/4/1074) | 数据手套常见 bend、stretch、IMU、magnetic sensors，手部模型常见 26/27 DoF。 | IMU 方案必须写清楚手部运动学模型、标定、漂移、穿戴滑移和传感覆盖边界。 |

### 1.2 标杆指标转化

| 维度 | 标杆启发 | IMUGlove Alpha 指标 | IMUGlove Beta 指标 |
|---|---|---|---|
| 传感覆盖 | 商业产品用少量融合或高密度传感覆盖手指自由度。 | 16 个 IMU，掌背 1 个，五指各 3 个。 | 评估 splay、拇指外展和混合传感补充。 |
| 采样与延迟 | 专业产品通常明确实时性和链路延迟。 | 每路 IMU 约 100 Hz，WiFi 端到端 <= 50 ms。 | 端到端 <= 30 ms，输出 hand pose 100 Hz。 |
| 续航 | 专业无线设备普遍要求 3 h 以上，动捕场景可到 8 h。 | >= 2 h。 | >= 3 h，可换电池或快速充电。 |
| 软件工作流 | 商业产品强调校准、录制、实时预览、SDK。 | Python 上位机、CSV、MuJoCo UDP。 | ROS2/SDK、回放、会话管理、标定向导。 |
| 可靠性 | 可穿戴产品必须处理汗液、弯折、跌落、ESD。 | 工程预测试和 10,000 次弯折初测。 | DVT 可靠性矩阵和小批量良率。 |
| 维护性 | 专业设备重视可换电池、模块维修、追溯。 | 五指模块可更换，SN 绑定。 | 可更换标准件、EOL 测试和返修 SOP。 |

### 1.3 法规与合规参考

| 领域 | 参考 | 对设计的要求 |
|---|---|---|
| 无线设备 | [FCC EAS equipment authorization data](https://catalog.data.gov/dataset/eas-equipment-authorization-grantee-registrations)、[EU Radio Equipment Directive](https://single-market-economy.ec.europa.eu/sectors/electrical-and-electronic-engineering-industries-eei/radio-equipment-directive-red_en) | 优先选择已有认证资料的 ESP32-S3 模组；不得随意改天线和射频匹配。 |
| 材料环保 | [EU RoHS](https://environment.ec.europa.eu/topics/waste-and-recycling/rohs-directive_en)、[EU REACH](https://environment.ec.europa.eu/topics/chemicals/reach-regulation_en) | BOM 要记录器件、FPC、织物、胶粘剂和包胶材料声明。 |
| 锂电运输 | [IATA lithium battery guidance](https://www.iata.org/en/programs/cargo/dgr/lithium-batteries/) | 电芯和电池包供应商需提供 UN38.3 资料，包装和运输方式要在 Pilot 前冻结。 |
| USB-C | [USB-IF specifications](https://www.usb.org/documents) | USB-C CC、电源路径、ESD、插拔寿命和线缆兼容性要进入硬件 review。 |

## 2. 产品定义

### 2.1 一句话定义

IMUGlove 是一款五指无线数采手套，通过 16 个 BNO085 IMU 采集手掌和手指指段姿态，实时输出原始四元数、关节角、设备状态和时间戳，并通过 USB CDC/WiFi UDP 接入上位机、CSV 数据集、MuJoCo 和机器人控制系统。

### 2.2 Alpha 交付物

| 交付物 | 具体形态 | 验收标准 |
|---|---|---|
| 右手 Alpha 手套 | 成人 M 号右手，可调固定，掌背主控盒，五根可更换手指传感条，1S 电池 | 佩戴 10 min 不明显压痛，五指弯曲不被硬件明显阻碍。 |
| 掌背主控板 | ESP32-S3、USB-C、电源、五指连接器、掌背 IMU、按键、LED、测试点 | 16 路 IMU 可连接，USB/WiFi/电源/电量读取正常。 |
| 五指传感模块 | 每指 3 个 BNO085 sensor island + 软连接 + 14P 接口 | 每根手指独立通过 60 s 采集，弯折初测不掉线。 |
| 固件 | 16-IMU route、采集、重试、二进制帧、WiFi/USB、命令、电源状态 | 16 路 USB/WiFi 60 s 采集达标。 |
| 上位机 | USB/WiFi 数据源、状态面板、关节角、CSV、MuJoCo UDP | 可显示 16 路状态，生成 raw/pose/summary/events 文件。 |
| 测试记录 | bring-up log、60 s/10 min summary、温升、续航、弯折、问题清单 | TR1/EVT 评审可复现。 |

### 2.3 非目标范围

Alpha 不承诺力反馈、触觉反馈、医疗用途、消费级防水、机洗、云服务、手机 App、双手同步、全球定位、完整认证证书和量产外观。

## 3. 整机设计形态

### 3.1 物理组成

| 部件 | Alpha 设计形态 | Beta/量产演进 |
|---|---|---|
| 手套本体 | 轻薄弹性织物手套或半指固定载体，右手 M 号，指背有传感条固定通道。 | S/M/L 尺码，左/右手，材料可擦拭、低刺激、可替换内衬。 |
| 掌背主控盒 | 固定在手背靠腕侧，目标外形 55 x 38 x 12 mm 以内，重量 < 60 g。 | 注塑或 3D 打印外壳转量产结构，隐藏螺丝，保留标签区。 |
| 五指传感条 | 每根手指一条，可拆卸，三个刚性 sensor island 分别绑定近节/中节/远节。 | 形成标准尺码 FPC/rigid-flex，连接器防呆，支持单指替换。 |
| 电池 | 1S 1200-2000 mAh LiPo，放在手腕背侧或掌背盒下方独立袋，JST keyed 连接。 | 定制保护电池包，固定结构防挤压，可换电池或快速充电策略。 |
| 用户交互 | 1 个电源键或滑动开关，1 个 reset 孔，2 个 LED：power/status、charge/WiFi。 | 多色状态灯、蜂鸣/振动提示、隐藏维护按键。 |
| 外部接口 | USB-C 位于掌背盒侧面，五个手指 FPC 连接器位于盒体指根侧。 | USB-C 加防尘设计，连接器加锁扣和可视化编号。 |

### 3.2 手指传感器布置

| 手指 | IMU ID | 固定位置 | 结构要求 |
|---|---|---|---|
| Thumb | 1/2/3 | 拇指掌指基段、近节、远节指背 | 拇指角度变化大，需要可旋转初始定位和独立标定。 |
| Index | 4/5/6 | 食指近节、中节、远节指背中线 | 传感条宽度不超过指宽 60%，避免侧边翘起。 |
| Middle | 7/8/9 | 中指近节、中节、远节指背中线 | 作为 M 号尺码基准手指，优先做长度模板。 |
| Ring | 10/11/12 | 无名指近节、中节、远节指背中线 | 与中指相邻线束不能互相拉扯。 |
| Little | 13/14/15 | 小指近节、中节、远节指背中线 | 小指宽度小，sensor island 需更窄或斜向布局。 |
| Palm | 0 | 掌背盒内部或盒体底板中心 | 定义全手参考坐标，安装方向必须丝印和结构防呆。 |

### 3.3 尺码基线

Alpha 以成人 M 号右手为中心，结构覆盖范围：

| 尺寸项 | 覆盖范围 | 设计动作 |
|---|---:|---|
| 手长，腕横纹到中指尖 | 175-195 mm | 中指传感条做 3 个固定点，允许末端微调。 |
| 掌宽，第二到第五掌骨区域 | 80-95 mm | 掌背盒和绑带不得压迫掌骨。 |
| 掌围 | 185-220 mm | 腕背绑带长度可调。 |
| 食指长度 | 65-80 mm | FPC 近节到中节 island 间距可通过粘贴位微调。 |
| 中指长度 | 75-90 mm | 作为标准模板。 |
| 无名指长度 | 70-85 mm | 传感条长度略短于中指模板。 |
| 小指长度 | 55-70 mm | 小指模块单独缩短。 |
| 拇指有效长度 | 55-75 mm | 拇指模块允许更大旋转和横向偏移。 |

## 4. 系统架构与数据流

```mermaid
flowchart LR
    subgraph Glove["IMUGlove 手套"]
        PWR["PWR 电池/充电/3V3"]
        MCU["MCU ESP32-S3 掌背主控"]
        PALM["IMU00 掌背参考"]
        FINGERS["5 x Finger Modules\n15 x BNO085"]
        UI["按键/LED/测试点"]
    end
    subgraph Host["PC 上位机"]
        RX["USB/WiFi Receiver"]
        Parser["BinaryFrameStream"]
        Viz["状态/关节角 UI"]
        Log["CSV + metadata + events"]
        Bridge["MuJoCo/Robot UDP 5010"]
    end
    PWR --> MCU
    MCU <-->|SPI shared bus + CS/INT/RST| PALM
    MCU <-->|5 x 14P FPC| FINGERS
    UI --> MCU
    MCU -->|USB CDC binary frames| RX
    MCU -->|WiFi UDP 5011 data / 5012 cmd| RX
    RX --> Parser --> Viz
    Parser --> Log
    Parser --> Bridge
```

数据闭环：

1. BNO085 在每个指段输出 rotation vector。
2. ESP32-S3 读取 16 路 IMU，给每帧添加 route、sequence、host timestamp、status。
3. 固件输出 IMU sample frame，同时计算 hand pose frame 和 glove stats frame。
4. 同一帧写 USB CDC 和 WiFi UDP。
5. 上位机解析、显示、记录，并将 hand pose 转发到 MuJoCo/机器人。
6. 上位机命令经 USB 或 UDP `5012` 回传到固件，用于校准、重置、状态查询。

## 5. 模块级开发需求

### 5.1 GLV-MCU 掌背主控板

**设计形态**

- 单块刚性 PCB，放在手背靠腕侧，Alpha 目标尺寸 55 x 38 mm，板厚 1.0-1.6 mm。
- 电子件朝外壳内侧，底面尽量平整，避免直接压手。
- 五个手指连接器沿指根方向排列，连接器编号从拇指到小指：J1-J5。
- USB-C 朝手腕或手背外侧，插线时不影响手指动作。
- 掌背 IMU 放在板中心或靠手背中心位置，丝印标注 X/Y/Z 安装方向。

**主要器件**

| 器件 | Alpha 建议 | 设计要求 |
|---|---|---|
| 主控 | ESP32-S3 N16R8 或认证资料齐全的 ESP32-S3 模组 | 预留 USB、WiFi、16 INT、CS 控制、I2C 电量计、LED、按键。 |
| 掌背 IMU | BNO085 | 与手背参考方向固定，局部去耦，MISO 串阻。 |
| CS 控制 | 直接 GPIO 或 4-bit decoder + enable | Alpha 可直接 GPIO；若 GPIO 紧张，采用译码器并保留 disable 控制。 |
| USB-C | USB 2.0 FS，带 ESD 和 CC 电阻 | 支持烧录、CDC、供电/充电输入。 |
| 电源 | 3V3_SYS、3V3_IMU、load switch、电量计接口 | IMU rail 可单独断电恢复。 |
| 调试 | boot/reset、UART log、测试点 | 工程样机必须可不开壳调试或通过测试夹具接入。 |

**接口**

- 输入：`VBAT`、`5V_USB`、`BOOT`、`RESET`、USB D+/D-、五指 FPC。
- 输出：`3V3_SYS`、`3V3_IMU`、SPI、CS/INT/RST、LED、USB CDC、WiFi UDP。
- 关键测试点：`VBAT`、`5V_USB`、`3V3_SYS`、`3V3_IMU`、`SCK`、`MOSI`、`MISO`、`RST`、UART TX/RX、GND。

**Alpha 开发需求**

- 支持 16 路 IMU 全连接，至少 5 个手指接口 + 1 个板载掌背 IMU。
- 支持 USB CDC 串口稳定输出二进制帧。
- 支持 WiFi STA 模式发送 UDP 数据和接收 UDP 命令。
- 支持 IMU rail power-cycle，固件可用命令触发。
- 所有连接器、测试点、LED、按键必须在原理图和 PCB 丝印中有编号。
- PCBA bring-up 时提供电源 rail 测试表、GPIO route 表、IMU route map。

**Beta/量产演进**

- 使用具备目标市场认证资料的 ESP32-S3 模组，冻结天线 keep-out。
- 优化 PCB 到可量产装配，减少飞线和手工改板。
- 外壳、标签、SN/QR、电池连接器和 USB-C 固定方式进入结构联动设计。

**交付物与验收**

| 交付物 | 验收 |
|---|---|
| 原理图、PCB、BOM、Gerber、装配图 | ERC/DRC 通过，接口与本 PRD 一致。 |
| GPIO/route map | 固件可按 map 枚举 16 路 IMU。 |
| Bring-up report | USB、WiFi、电源、电量计、16 路 IMU 通过基础测试。 |
| 60 s 采集报告 | USB/WiFi 每路 sample_count >= 5700，p95 gap <= 15 ms。 |

### 5.2 GLV-FGR 五指 IMU 传感模块

**设计形态**

- 每根手指独立模块，包含 3 个 BNO085 sensor island 和一条柔性连接段。
- Alpha 推荐“小刚性 sensor island + 软排线/柔性连接”方案，避免 BNO085 直接上标准双层 FPC 的高风险扇出。
- 每个 sensor island 固定在对应指段背侧中线，弯折区只放柔性导线，不放器件、焊盘和过孔。
- 每根手指一个 14P 连接器，连接到掌背主控板。

**每指模块结构**

| 区域 | Alpha 形态 | 工程要求 |
|---|---|---|
| Proximal island | BNO085 + 去耦 + MISO 串阻 + 补强 | 固定近节指背，方向丝印朝指尖。 |
| Middle island | BNO085 + 去耦 + MISO 串阻 + 补强 | 固定中节指背，弯折时不跨关节硬区。 |
| Distal island | BNO085 + 去耦 + MISO 串阻 + 补强 | 固定远节指背，厚度低，避免影响抓握。 |
| Flex section | 软排线/FPC/细线束 | 关节动态弯折区，无硬物，最小弯折半径按供应商建议。 |
| Connector tail | 14P FPC/FFC 或等效锁扣接口 | 指根应力释放，防反插编号。 |

**14P 接口**

| Pin | Net | 方向 | 要求 |
|---:|---|---|---|
| 1 | `3V3_IMU` | 主控到手指 | 每指入口加局部电容。 |
| 2 | `GND` | 双向 | 低阻抗回流。 |
| 3 | `SPI_SCK` | 主控到手指 | 共享 SPI。 |
| 4 | `SPI_MOSI` | 主控到手指 | 共享 SPI。 |
| 5 | `SPI_MISO` | 手指到主控 | 每颗 BNO085 MISO 串 1 k 后汇入。 |
| 6 | `RST` | 主控到手指 | 共享 BNO085 reset。 |
| 7 | `CS_A` | 主控到手指 | proximal/metacarpal IMU。 |
| 8 | `CS_B` | 主控到手指 | middle/proximal IMU。 |
| 9 | `CS_C` | 主控到手指 | distal IMU。 |
| 10 | `RESERVED_CS/ID` | 双向或主控到手指 | 预留模块 ID、第四 IMU 或工装识别。 |
| 11 | `INT_A` | 手指到主控 | proximal/metacarpal IMU。 |
| 12 | `INT_B` | 手指到主控 | middle/proximal IMU。 |
| 13 | `INT_C` | 手指到主控 | distal IMU。 |
| 14 | `GND/SHIELD` | 双向 | 屏蔽/应力释放参考。 |

**Alpha 开发需求**

- 每根手指模块单独可测，接上掌背板后自动识别 route。
- 每个 BNO085 有清晰 ID、手指名、segment 名和安装方向。
- 每指模块通过 60 s USB 采集，3 路 sample_count 均 >= 5700。
- 每指模块弯折 1,000 次工程初测后不掉线；整手 Alpha 做 10,000 次目标验证。
- 所有 island 的厚度、边缘和补强不得造成明显压痛。

**Beta/量产演进**

- 形成标准 rigid-flex 或 FPC + SMT 工艺路线。
- 增加模块 EEPROM/电阻 ID，支持上位机识别手指类型、版本和序列号。
- 引入模具或织物口袋定位，减少手工粘贴误差。

**交付物与验收**

| 交付物 | 验收 |
|---|---|
| 单指模块原理图/PCB/FPC/装配图 | 接口、方向、补强和弯折区清晰。 |
| 单指 BOM | BNO085、连接器、补强、柔性材料可采购。 |
| 单指 60 s 采集报告 | 3 路 IMU 全部达标。 |
| 弯折和佩戴记录 | 无持续 retry，无连接器松脱。 |

### 5.3 GLV-PWR 电源与电池模块

**设计形态**

- Alpha 使用 1S LiPo 1200-2000 mAh，手腕背侧或掌背盒下方固定。
- USB-C 可供电、调试和充电，电池与 USB 供电路径防反灌。
- 主板提供 `3V3_SYS` 和 `3V3_IMU`，IMU rail 可由 load switch 单独控制。

**电源 rail**

| Rail | 典型电压 | 负载 | 设计要求 |
|---|---:|---|---|
| `VBAT` | 3.0-4.2 V | 电池输入 | 带保护，支持电压采样。 |
| `5V_USB` | 5 V | USB 输入/充电 | ESD、过流、插拔保护。 |
| `3V3_SYS` | 3.3 V | ESP32-S3、逻辑、LED、电量计 | WiFi 峰值不掉压。 |
| `3V3_IMU` | 3.3 V | 16 x BNO085 | 峰值 >= 1 A，load switch 可控。 |

**电流预算**

| 负载 | Alpha 估算 |
|---|---:|
| 16 x BNO085 | 160-240 mA |
| ESP32-S3 + WiFi | 80-250 mA |
| 电源损耗、LED、裕量 | 30-80 mA |
| 总计 | 270-570 mA |

**Alpha 开发需求**

- 满电 WiFi 连续采集 >= 2 h。
- USB 插入、拔出、电池供电切换不导致固件异常重启。
- 上位机显示 battery_mv、battery_percent、charge_state。
- 低电量阈值：`battery_percent <= 15%` 或 `VBAT <= 3.5 V` 时上位机告警；`VBAT <= 3.3 V` 时停止采集并提示关机。
- 皮肤接触表面温度 < 45 C。

**Beta/量产演进**

- 选择具备 UN38.3 资料的保护电池包。
- 形成充电状态、低电量、故障灯语。
- 若产品面向外部用户，电池不可裸露，连接器不可易误插。

### 5.4 GLV-MEC 手套结构与固定系统

**设计形态**

- Alpha 使用可拆式手套载体：手背主控盒 + 五条指背传感条 + 腕背电池固定。
- 指背传感条通过织物口袋、魔术贴、弹性环或医用低敏胶固定。
- 掌背盒通过腕背绑带和掌背贴合片固定，避免滑动。

**结构开发需求**

| 区域 | Alpha 要求 | 验收 |
|---|---|---|
| 掌背盒 | 不影响握拳和手腕基本弯曲，边缘倒角。 | 10 min 佩戴无明显压痛。 |
| 指背 island | 与指段一起运动，不跨关节硬区。 | 单指弯曲时 island 不翘起。 |
| 指根走线 | 有应力释放，不被拉扯。 | 连续握拳 100 次不掉线。 |
| 电池固定 | 不压掌心，不晃动，不接触尖锐焊点。 | 摇手和抓握时电池不位移。 |
| 连接器 | 有编号、防反插、可维修。 | 插拔 30 次后稳定。 |

**Beta/量产演进**

- 根据 10 名以上试戴数据修订 S/M/L 尺码。
- 转换为可清洁材料，记录皮肤接触材料供应商。
- 外壳进入 ID/MD 设计，考虑跌落、螺丝、卡扣、标签和维修拆装。

### 5.5 GLV-FW-ACQ 固件采集模块

**设计形态**

- 基于现有 `finger_imu_multi_instance_firmware/` 扩展。
- 固件内部将 IMU 抽象为 `ImuRoute`：`imu_id`、`finger_id`、`segment_id`、`cs_select`、`int_pin`、`active`、`retry_count`。
- 采集任务负责 SH2/SHTP session、INT 事件、帧读取、重试和状态统计。

**Alpha 开发需求**

- `IMU_COUNT = 16`，route 与本 PRD ID 表一致。
- 支持 direct CS 和 decoder CS 两种编译配置。
- 保持 inactive IMU 自动重试日志：`# retry_inactive,I,<id>,attempt,<n>`。
- 单路 stale 时只 reinit 单路，不影响其他路。
- 采集队列不得因 WiFi 阻塞导致 IMU 读取长期延迟。
- 输出 glove stats，包含每路 active、sample_count、p95/max gap、retry_count、reinit_count。

**验收**

- 8/12/16 IMU 分阶段编译和台架测试。
- 16 路 USB/WiFi 各 60 s：每路 sample_count >= 5700，p95 gap <= 15 ms，max gap <= 30 ms。
- 故障注入：断开任意单路 CS/INT 后，其他路继续输出，异常路进入 retry。

### 5.6 GLV-FW-COM 通信与协议模块

**设计形态**

- USB CDC 和 WiFi UDP 发送同一套二进制帧。
- WiFi v1 使用 STA 模式连接同一路由器，默认数据端口 `5011`，命令端口 `5012`。
- MuJoCo/机器人输出由上位机转发，默认端口 `5010`。

**二进制帧**

```text
A5 5A version type seq len payload xor
```

| Type | 名称 | Alpha payload |
|---:|---|---|
| `0x01` | IMU sample | `imu_id, host_us, sensor_us, quat_wxyz, accuracy, status` |
| `0x02` | finger sample | 兼容当前单指角度帧。 |
| `0x04` | hand pose | `host_us, calibration_id, flags, 5 fingers x 3 joint angles, confidence` |
| `0x05` | glove stats | 16 路统计、WiFi/USB、电源、错误计数。 |
| `0x06` | calibration state | 标定阶段、质量、版本、异常 IMU。 |
| `0x07` | power status | `battery_mv, battery_percent, charge_state, imu_rail_state` |

**命令**

| 命令 | 来源 | 行为 |
|---|---|---|
| `c` | USB/UDP | 当前姿态零位标定。 |
| `C` | USB/UDP | 多姿态标定流程。 |
| `p` | USB/UDP | 打印状态。 |
| `r` | USB/UDP | 重启 IMU sessions。 |
| `R` | USB/UDP | IMU rail power-cycle。 |
| `b` | USB/UDP | 输出 binary protocol 状态。 |
| `v` | USB/UDP | 版本/构建信息。 |
| `i` | USB/UDP | IMU route map。 |
| `P` | USB/UDP | 电源状态。 |
| `?` | USB/UDP | 帮助。 |

**验收**

- USB 与 WiFi 同时开启时，USB 采集不因 WiFi 失败而中断。
- WiFi 断连后 5 s 内尝试重连，上位机 events.log 记录。
- UDP 广播和固定 IP 两种模式都可配置。

### 5.7 GLV-HOST 上位机与数据平台

**设计形态**

- 基于现有 `tools/luxglove_host_app.py`，面向 Windows 实验室电脑。
- 主界面分为连接区、16 路 IMU 状态矩阵、五指角度、事件日志、采集控制、MuJoCo 转发状态。
- 支持 USB Serial 和 WiFi UDP 数据源切换。

**界面需求**

| 区域 | 显示/控制 |
|---|---|
| 连接区 | 数据源、COM 口、UDP port、板端 IP、RSSI、连接状态、开始/停止。 |
| IMU 矩阵 | 4 x 4 或手指分组显示 active、Hz、p95 gap、max gap、retry。 |
| 手指角度 | Thumb/Index/Middle/Ring/Little，每指 3 个角度和标定状态。 |
| 电源状态 | 电池电压、电量、充电状态、IMU rail。 |
| 命令区 | `c/C/p/r/R/b/v/i/P/?` 按钮，显示返回结果。 |
| 采集区 | session name、metadata、raw/pose/summary/events 文件路径。 |
| MuJoCo | 目标 IP/port、发送频率、最近 packet 时间。 |

**数据文件**

```text
logs/
  YYYYMMDD_HHMM_session/
    metadata.json
    imu_raw.csv
    hand_pose.csv
    summary.csv
    events.log
```

`metadata.json` 字段：

| 字段 | 内容 |
|---|---|
| `session_id` | 时间戳 + 用户输入名称。 |
| `glove_sn` | 整机序列号。 |
| `hardware_rev` | 主板、手指模块、电池版本。 |
| `firmware_rev` | 固件版本和构建哈希。 |
| `host_app_rev` | 上位机版本。 |
| `calibration_id` | 标定文件 ID。 |
| `transport` | USB 或 WiFi。 |
| `operator_id` | 实验编号，不写真实姓名。 |
| `notes` | 场景描述。 |

**验收**

- WiFi/USB 都能采集 60 s 并生成四个文件。
- UI 中任一路 IMU 异常能定位到手指和指段。
- MuJoCo 联动不占用 IMU 输入端口，默认继续用 UDP `5010`。

### 5.8 GLV-CAL 标定与数据质量模块

**设计形态**

- 上位机提供标定向导，固件保存当前 session 的临时标定状态。
- Alpha 标定分三步：佩戴检查、零位、单指屈伸轴向估计。

**标定动作**

| 步骤 | 用户动作 | 计算输出 | 失败提示 |
|---|---|---|---|
| 佩戴检查 | 手掌自然伸直 3 s | 16 路稳定性、IMU active、噪声 | 某路掉线、抖动过大、方向异常。 |
| 零位 | 伸直手掌 2 s | 每路 mounting offset | 手套滑动或手指未伸直。 |
| 握拳 | 缓慢握拳再伸直 3 次 | flexion axis、角度方向 | 角度方向不一致、幅度不足。 |
| 单指屈伸 | 每根手指依次屈伸 | 手指独立性和串扰 | 相邻手指串扰过大。 |

**输出**

- `calibration_id`
- `imu_mount_offsets[16]`
- `finger_axes[5][3]`
- `joint_zero[5][3]`
- `joint_limits[5][3]`
- `quality_score`
- `invalid_imu_ids`

**验收**

- 基础标定流程 <= 2 min。
- 同一用户三次标定后，标准动作峰值角度差异记录在 report 中。
- 静止 60 s 关节角漂移进入 summary，超过阈值时上位机提示重标定。

### 5.9 GLV-MFG 出厂测试与追溯模块

**设计形态**

- Alpha 先用 Python 脚本 + 手工扫码表；Beta 形成半自动 EOL 工装。
- 每个整机、主控板、手指模块、电池都需要可追溯 SN。

**EOL 流程**

1. 扫描 `glove_sn`、`pcba_sn`、五个 `finger_sn`、`battery_sn`。
2. 烧录固件，读取版本和构建哈希。
3. 检查电源 rail：`VBAT`、`5V_USB`、`3V3_SYS`、`3V3_IMU`。
4. 检查 16 路 IMU route map 和 active 状态。
5. USB 8 s 采集。
6. WiFi 8 s 采集。
7. 平放零位 sanity check。
8. 写入或生成初始校准文件。
9. 生成 EOL report：JSON + PDF 或 HTML。

**验收**

- Alpha EOL <= 10 min。
- Beta EOL <= 5 min。
- 任何失败都输出具体模块、接口和建议排查项。

### 5.10 GLV-COMP 合规、安全与包装输入

**Alpha 开发需求**

- 明确非医疗用途，不做康复/诊断声明。
- 使用带保护电池，电池远离裸露焊点和尖锐结构。
- 皮肤接触区域温度 < 45 C。
- WiFi SSID/密码、人员信息和实验室 IP 不提交到 GitHub。
- 受控实验室网络使用 UDP 明文；对外试用前再评估加密和权限。

**Beta/量产演进**

- 目标市场冻结后确定 FCC/CE/SRRC、EMC/ESD、电池、RoHS/REACH、标签说明书清单。
- 包装中包含非医疗用途声明、电池警示、输入电压、清洁方式、保修和 SN。
- 建立材料声明、供应商资料、变更控制和维修策略。

## 6. 接口控制文件

### 6.1 IMU ID 与逻辑命名

| ID | Finger | Segment | Joint output |
|---:|---|---|---|
| 0 | Palm | Dorsal reference | Hand reference |
| 1 | Thumb | Metacarpal/proximal | CMC |
| 2 | Thumb | Middle/proximal | MCP |
| 3 | Thumb | Distal | IP |
| 4 | Index | Proximal | MCP |
| 5 | Index | Middle | PIP |
| 6 | Index | Distal | DIP |
| 7 | Middle | Proximal | MCP |
| 8 | Middle | Middle | PIP |
| 9 | Middle | Distal | DIP |
| 10 | Ring | Proximal | MCP |
| 11 | Ring | Middle | PIP |
| 12 | Ring | Distal | DIP |
| 13 | Little | Proximal | MCP |
| 14 | Little | Middle | PIP |
| 15 | Little | Distal | DIP |

### 6.2 UDP 与文件接口

| 接口 | 端口/文件 | 方向 | 说明 |
|---|---|---|---|
| IMU data UDP | `5011` | ESP32 -> PC | 二进制帧输入。 |
| Command UDP | `5012` | PC -> ESP32 | 单字符命令和后续命令帧。 |
| MuJoCo UDP | `5010` | PC -> MuJoCo | hand pose 输出。 |
| USB CDC | COMx | ESP32 <-> PC | 二进制帧、命令、日志。 |
| Raw CSV | `imu_raw.csv` | PC file | 每路 IMU 原始样本。 |
| Pose CSV | `hand_pose.csv` | PC file | 五指关节角。 |
| Summary CSV | `summary.csv` | PC file | 每路统计。 |
| Events log | `events.log` | PC file | retry/reinit/WiFi/校准/电源事件。 |

### 6.3 机械基准

| 基准 | 定义 |
|---|---|
| Palm origin | 掌背 IMU 中心，安装方向为全手参考坐标。 |
| Finger longitudinal axis | 指背中线，从掌指关节指向指尖。 |
| Sensor island orientation | 丝印箭头指向指尖，另一轴指向手指外侧，实际方向进入 calibration。 |
| Dynamic bend zone | 每个关节上方 8-12 mm 区域，禁止刚性器件和补强边缘。 |

## 7. 验收矩阵

| ID | 模块 | 测试 | Alpha 通过标准 | 负责人 |
|---|---|---|---|---|
| V-01 | GLV-MCU | 主控板 bring-up | USB、WiFi、电源、电量计、LED、按键、16 route map 正常 | 硬件/固件 |
| V-02 | GLV-FGR | 单指 60 s 采集 | 每指 3 路 IMU sample_count >= 5700，p95 gap <= 15 ms | 硬件/测试 |
| V-03 | GLV-FW-ACQ | 16 路 USB 60 s | 每路 sample_count >= 5700，max gap <= 30 ms | 固件 |
| V-04 | GLV-FW-COM | 16 路 WiFi 60 s | 有效帧丢失率 < 1%，命令可用 | 固件/上位机 |
| V-05 | GLV-HOST | 会话采集 | 生成 metadata、raw、pose、summary、events | 上位机 |
| V-06 | GLV-CAL | 基础标定 | 标定 <= 2 min，输出 calibration_id 和 quality_score | 算法/上位机 |
| V-07 | GLV-MEC | 佩戴 10 min | 不明显压痛，不掉线，抓握常见物体 | 结构/测试 |
| V-08 | GLV-PWR | 续航 | 满电 WiFi 采集 >= 2 h | 硬件 |
| V-09 | GLV-PWR | 温升 | 皮肤接触区域 < 45 C | 硬件/结构 |
| V-10 | GLV-FGR | 弯折 | 10,000 次后通过 60 s 采集 | 硬件/测试 |
| V-11 | GLV-MFG | EOL | Alpha <= 10 min，失败项可定位模块 | 测试/制造 |
| V-12 | GLV-COMP | 合规 review | 无明显认证返工风险，资料清单完整 | 质量/硬件 |

## 8. 工程任务拆分

### 8.1 硬件工程

| 任务 | 输出 | 验收 |
|---|---|---|
| 掌背主控板原理图 | ESP32-S3、电源、USB-C、五指接口、掌背 IMU、测试点 | 原理图 review 通过，接口与 PRD 一致。 |
| 掌背主控板 PCB | PCB、Gerber、装配图 | DRC 通过，天线 keep-out、USB、电源和连接器布局合理。 |
| 单指模块方案 | sensor island/FPC/连接器/补强方案 | BNO085 fanout 可制造，弯折区无硬件。 |
| 电源验证 | 电源 rail、load switch、电量计测试 | WiFi 峰值不掉压，IMU rail 可 power-cycle。 |

### 8.2 结构工程

| 任务 | 输出 | 验收 |
|---|---|---|
| 手套载体方案 | 佩戴结构、掌背盒、电池固定、手指固定 | 10 min 佩戴和握拳测试通过。 |
| 外壳 Alpha 设计 | 3D 打印或 CNC 外壳，USB/LED/按键开口 | 主控板固定可靠，边缘不刮手。 |
| 应力释放设计 | 指根、连接器、电池线、USB 线保护 | 连续握拳 100 次不拉扯连接器。 |

### 8.3 固件工程

| 任务 | 输出 | 验收 |
|---|---|---|
| 16 route 扩展 | route table、CS backend、INT map | `i` 命令输出与 PRD ID 表一致。 |
| 采集调度 | event queue、retry、stale reinit、stats | 16 路 60 s 达标。 |
| 协议扩展 | hand pose、glove stats、power status、cal state | 上位机可解析并显示。 |
| WiFi 稳定性 | STA、广播/固定 IP、重连、send fail | 断网重连记录 events。 |

### 8.4 上位机/算法工程

| 任务 | 输出 | 验收 |
|---|---|---|
| UI 重构 | 连接区、IMU 矩阵、角度、电源、事件、采集 | 用户能定位异常 IMU。 |
| 采集文件 | metadata/raw/pose/summary/events | 60 s 和 10 min 文件完整。 |
| 标定向导 | 佩戴检查、零位、握拳、单指屈伸 | 标定 <= 2 min，输出质量指标。 |
| MuJoCo 桥接 | UDP 5010 hand pose packet | MuJoCo 五指联动。 |

### 8.5 测试/质量/供应链

| 任务 | 输出 | 验收 |
|---|---|---|
| 测试计划 | V-01 到 V-12 测试用例和记录模板 | 每个指标有命令、步骤、通过标准。 |
| EOL 脚本 | 扫码、烧录、采集、报告 | Alpha <= 10 min。 |
| 供应链表 | 关键器件、替代料、认证资料、采购周期 | Beta 前无单点断供盲区。 |
| 合规清单 | 无线、电池、RoHS/REACH、USB、标签 | Pilot 前可交认证机构 review。 |

## 9. 阶段计划

| 阶段 | 周期 | 目标 | 退出条件 |
|---|---|---|---|
| TR0 PRD 冻结 | Week 0 | 冻结 v0.3、模块 owner、Alpha 边界 | 本文档评审通过。 |
| TR1 16-IMU 台架 | Week 1-2 | 线束或模块完成 16 路采集 | USB/WiFi 60 s 达标。 |
| EVT-A 主控板 | Week 2-5 | 掌背主控板和电源样机 | V-01、V-03、V-04、V-08 初测。 |
| EVT-B 五指模块 | Week 3-6 | 五指传感模块和佩戴结构 | V-02、V-07、V-10 初测。 |
| Alpha 整手 | Week 6-8 | 整手 10 min 采集和 MuJoCo | V-01 到 V-09 通过。 |
| Beta 输入 | Week 8-10 | 形成 ECO、成本、可靠性和制造测试建议 | M6 Beta 输入包完成。 |

## 10. 风险与决策

| 风险 | 严重度 | 触发信号 | 预案 |
|---|---|---|---|
| BNO085 直接上 FPC 不可制造 | 高 | FPC 厂无法支持 pitch/fanout 或良率差 | Alpha 使用刚性 sensor island；Beta 评估 rigid-flex 或替代封装。 |
| 16 路 SPI 时序不稳定 | 高 | p95/max gap 超限、MISO 冲突 | 加 MISO 串阻、降低 SPI 频率、优化 CS、拆分总线。 |
| 佩戴滑移导致角度不准 | 高 | 重复动作角度差异大 | 加定位结构、标定质量评分、改传感条固定方式。 |
| WiFi 丢包影响演示 | 中 | 丢包 > 1%、延迟抖动 | 固定 IP、改善路由器、保留 USB、后续评估 ESP-NOW/SoftAP。 |
| 电池温升或压迫 | 高 | 表面温度高、用户不适 | 电池移到腕背，隔热，降功耗，优化外壳。 |
| 小指/拇指空间不足 | 中 | sensor island 翘起或压痛 | 小型 island，斜向布置，单独模块尺寸。 |
| 合规返工 | 中 | 模组资料不完整或天线改动 | 早选认证模组，记录射频路径和天线 keep-out。 |

TR0 必须决策：

1. Alpha 是否确认采用刚性 sensor island 或现成小模块，而不是直接把 BNO085 放到整条 FPC。
2. ESP32-S3 采用开发板验证继续推进，还是立即设计掌背主控板 EVT。
3. CS 使用 direct GPIO 还是 decoder 方案。
4. 电池放掌背还是腕背。
5. Alpha 样机数量：建议至少 3 套。

## 11. 当前仓库输入

| 文件 | 用途 |
|---|---|
| `finger_imu_multi_instance_firmware/` | 现有四 IMU 固件和 ESP32-S3 WiFi/USB 基线。 |
| `tools/luxglove_host_app.py` | 上位机基线。 |
| `tools/bno085_capture_log.py` | 采集和 summary 生成。 |
| `tools/luxglove_imu_protocol.py` | 二进制协议解析。 |
| `models/doglove/` | MuJoCo/DOGlove 模型资源。 |
| `docs/esp32_s3_migration.md` | ESP32-S3 pinout、WiFi、供电记录。 |
| `docs/finger_flex_v1_bringup_protocol.md` | 单指 bring-up 和验收流程。 |
| `hardware/bno085_finger_flex/` | 单指 FPC KiCad、fanout feasibility、布局风险。 |
| `hardware/finger_interface_board/` | 近端接口板 KiCad 与 pinout。 |
